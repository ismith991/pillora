"""
Adherence Agent for Pillora

Handles medication adherence tracking and patient responses.
This is the heart of Pillora - keeping patients on their medication schedule.
"""

import logging
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

logger = logging.getLogger(__name__)


class AdherenceAgent:
    """
    Adherence Agent for Pillora Pharmacy.
    
    Keeps patients on their medication schedule through reminders and tracking.
    """

    # Nepali numerals mapping
    NEPALI_NUMERALS = {
        '०': '0', '१': '1', '२': '2', '३': '3', '४': '4',
        '५': '5', '६': '6', '७': '7', '८': '8', '९': '9'
    }

    def __init__(self, db, whatsapp):
        """Initialize AdherenceAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "AdherenceAgent"
        self.description = "Handles medication adherence tracking and reminders"
        logger.info("AdherenceAgent initialized")

    def send_due_reminders(self) -> Dict[str, Any]:
        """
        Send reminders for medicines due in the next 15 minutes.
        
        Called by scheduler every 15 minutes.
        
        Finds adherence_logs where:
        - scheduled_date = today
        - scheduled_time is within next 15 minutes OR up to 30 minutes past
        - reminder_sent_at IS NULL
        
        Returns:
            Count of reminders sent and any errors
        """
        try:
            now = datetime.now()
            current_time = now.time()
            today = date.today()
            
            # Get all today's adherence logs without reminders sent
            all_logs = self.db.select(
                "adherence_logs",
                {"scheduled_date": today.isoformat()}
            )
            
            # Filter for logs due now (within 15 min window or up to 30 min late)
            due_logs = []
            for log in all_logs:
                if log.get("reminder_sent_at"):
                    continue
                
                scheduled_str = log.get("scheduled_time", "")
                try:
                    scheduled_time = datetime.strptime(scheduled_str, "%H:%M").time()
                except:
                    continue
                
                # Calculate time difference
                current_minutes = current_time.hour * 60 + current_time.minute
                scheduled_minutes = scheduled_time.hour * 60 + scheduled_time.minute
                diff = current_minutes - scheduled_minutes
                
                # Due within 15 min or up to 30 min late
                if -15 <= diff <= 30:
                    due_logs.append(log)
            
            reminders_sent = 0
            errors = []
            
            for log in due_logs:
                try:
                    # Get patient
                    patient = self.db.get_patient_by_id(log.get("patient_id"))
                    if not patient:
                        errors.append(f"Patient not found for log {log.get('id')}")
                        continue
                    
                    # Get order item
                    order_item = self._get_order_item(log.get("order_item_id"))
                    if not order_item:
                        errors.append(f"Order item not found for log {log.get('id')}")
                        continue
                    
                    # Get medicine
                    medicine = self.db.get_medicine_by_id(order_item.get("medicine_id"))
                    if not medicine:
                        errors.append(f"Medicine not found for log {log.get('id')}")
                        continue
                    
                    # Calculate remaining count
                    remaining = self.calculate_remaining(order_item.get("id"))
                    
                    # Determine time of day
                    time_of_day = self._get_time_of_day(scheduled_str)
                    
                    # Send reminder
                    result = self.whatsapp.send_adherence_reminder(
                        patient=patient,
                        medicine_name=medicine.get("name", ""),
                        dosage=order_item.get("dosage_instructions", ""),
                        remaining_count=remaining,
                        time_of_day=time_of_day
                    )
                    
                    if result.get("success"):
                        # Update log
                        self.db.update_adherence_log(
                            log.get("id"),
                            {"reminder_sent_at": datetime.now().isoformat()}
                        )
                        
                        # Set conversation state for this patient
                        self.db.set_conversation_state(
                            patient.get("whatsapp"),
                            "adherence_check",
                            "waiting_response",
                            {
                                "adherence_log_id": log.get("id"),
                                "medicine_name": medicine.get("name"),
                                "remaining": remaining
                            }
                        )
                        
                        reminders_sent += 1
                    else:
                        errors.append(f"Failed to send to {patient.get('name')}: {result.get('error')}")
                
                except Exception as e:
                    logger.error(f"Error sending reminder for log {log.get('id')}: {e}")
                    errors.append(str(e))
            
            logger.info(f"Sent {reminders_sent} adherence reminders")
            
            return {
                "reminders_sent": reminders_sent,
                "errors": errors,
                "total_due": len(due_logs)
            }
            
        except Exception as e:
            logger.error(f"Error in send_due_reminders: {e}")
            return {
                "reminders_sent": 0,
                "errors": [str(e)]
            }

    def process_patient_response(
        self,
        whatsapp_number: str,
        message: str
    ) -> Dict[str, Any]:
        """
        Process patient's response to adherence reminder.
        
        Handles:
        - Numbers (remaining count)
        - R/reorder/yes - wants reorder
        - N/no/hoina - declined
        - Forgot messages
        - Unknown responses
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            message: Patient's response message
            
        Returns:
            Action taken and response
        """
        try:
            # Step 1: Get patient
            patient = self.db.get_patient_by_whatsapp(whatsapp_number)
            if not patient:
                return {
                    "success": False,
                    "error": "Patient not found"
                }
            
            # Step 2: Get conversation state
            conv_state = self.db.get_conversation_state(whatsapp_number)
            
            if not conv_state or conv_state.get("current_flow") != "adherence_check":
                # Not in adherence check mode - might be a new order
                return {
                    "success": False,
                    "message": "No active reminder to respond to"
                }
            
            context = conv_state.get("context_data", {})
            adherence_log_id = context.get("adherence_log_id")
            
            if not adherence_log_id:
                return {
                    "success": False,
                    "error": "No adherence log in context"
                }
            
            message_lower = message.lower().strip()
            
            # Step 3: Parse response
            
            # Check for NUMBER (remaining count)
            # Handle both English and Nepali numerals
            message_converted = self._convert_nepali_numerals(message)
            number_match = re.search(r'\d+', message_converted)
            
            if number_match:
                remaining_count = int(number_match.group())
                return self._handle_remaining_count(
                    patient, adherence_log_id, remaining_count
                )
            
            # Check for reorder request
            reorder_keywords = ['r', 'reorder', 'yes', 'ho', 'hoo', 'cha', 'order', 'lin', 'lina']
            if any(kw in message_lower for kw in reorder_keywords):
                return self._handle_reorder_request(patient, context)
            
            # Check for decline
            decline_keywords = ['n', 'no', 'hoina', 'haina', 'chhaina', 'rahekoo', 'raheko']
            if any(kw in message_lower for kw in decline_keywords):
                return self._handle_decline(patient, adherence_log_id)
            
            # Check for forgot
            forgot_keywords = ['bhul', 'forget', 'forgot', 'bhulye', 'bhole', 'miss']
            if any(kw in message_lower for kw in forgot_keywords):
                return self._handle_forgot(patient, adherence_log_id)
            
            # Unknown response - ask for number
            language = patient.get("preferred_language", "nepali")
            if language == "nepali":
                response = "Kripya number pathaunu hola! Kati g特许ta aushadhi baki cha?"
            else:
                response = "Please reply with a number! How many tablets are remaining?"
            
            return {
                "success": True,
                "action": "ask_number",
                "message": response
            }
            
        except Exception as e:
            logger.error(f"Error processing patient response: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _handle_remaining_count(
        self,
        patient: Dict,
        adherence_log_id: str,
        remaining_count: int
    ) -> Dict[str, Any]:
        """Handle patient reporting remaining count."""
        
        # Update adherence log
        self.db.update_adherence_log(adherence_log_id, {
            "taken": True,
            "remaining_count": remaining_count,
            "patient_responded_at": datetime.now().isoformat(),
            "patient_response_raw": str(remaining_count)
        })
        
        # Clear conversation state
        self.db.clear_conversation_state(patient.get("whatsapp"))
        
        # Check if reorder needed
        if remaining_count <= 5:
            # Prompt for reorder
            medicine_name = ""
            context = self.db.get_conversation_state(patient.get("whatsapp"))
            if context:
                medicine_name = context.get("context_data", {}).get("medicine_name", "")
            
            self.db.set_conversation_state(
                patient.get("whatsapp"),
                "reorder_confirm",
                "awaiting_response",
                {"medicine_name": medicine_name}
            )
            
            result = self.whatsapp.send_reorder_prompt(
                patient=patient,
                medicine_name=medicine_name,
                remaining=remaining_count
            )
            
            return {
                "success": True,
                "action": "reorder_prompt",
                "remaining_count": remaining_count
            }
        else:
            # Thank patient
            language = patient.get("preferred_language", "nepali")
            if language == "nepali":
                response = f"""Dhanyabad! {patient.get('annotation', '')} {patient.get('name', '')}, ramro garnu bhayo! 💊

Aushadhi nirwach ma raakhnu hola!
- Pillora Pharmacy"""
            else:
                response = f"""Thank you! {patient.get('annotation', '')} {patient.get('name', '')}, ramro garnu bhayo! 💊

Please keep taking your medicine regularly!
- Pillora Pharmacy"""
            
            self.whatsapp.send_message(patient.get("whatsapp"), response)
            
            return {
                "success": True,
                "action": "recorded",
                "remaining_count": remaining_count
            }

    def _handle_reorder_request(
        self,
        patient: Dict,
        context: Dict
    ) -> Dict[str, Any]:
        """Handle patient requesting reorder."""
        
        # Clear conversation state
        self.db.clear_conversation_state(patient.get("whatsapp"))
        
        # Get medicine name from context
        medicine_name = context.get("medicine_name", "")
        
        # TODO: Create reorder order via OrderAgent
        # For now, notify pharmacist
        message = f"""🔄 REORDER REQUEST

Patient: {patient.get('annotation', '')} {patient.get('name', '')}
Medicine: {medicine_name}

Please create an order for this patient.

- Pillora System"""
        
        self.whatsapp.send_message(
            self.whatsapp.pharmacist_number,
            message
        )
        
        language = patient.get("preferred_language", "nepali")
        if language == "nepali":
            response = f"""Dhanyabad! {patient.get('annotation', '')} {patient.get('name', '')}!

Hamro pharmacist le jaldai contact garnu hunchha!
🙏
- Pillora Pharmacy"""
        else:
            response = f"""Thank you! {patient.get('annotation', '')} {patient.get('name', '')}!

Our pharmacist will contact you soon!
🙏
- Pillora Pharmacy"""
        
        self.whatsapp.send_message(patient.get("whatsapp"), response)
        
        return {
            "success": True,
            "action": "reorder_initiated",
            "medicine_name": medicine_name
        }

    def _handle_decline(
        self,
        patient: Dict,
        adherence_log_id: str
    ) -> Dict[str, Any]:
        """Handle patient declining reorder."""
        
        # Clear conversation state
        self.db.clear_conversation_state(patient.get("whatsapp"))
        
        # Update log
        self.db.update_adherence_log(adherence_log_id, {
            "reorder_requested": False
        })
        
        language = patient.get("preferred_language", "nepali")
        if language == "nepali":
            response = f"""Thik cha! {patient.get('annotation', '')} {patient.get('name', '')}

Stock sidhiyo bhane feri bhannu hola!
Dhanyabad! 🙏
- Pillora Pharmacy"""
        else:
            response = f"""No problem! {patient.get('annotation', '')} {patient.get('name', '')}

Let us know when you need more!
Thank you! 🙏
- Pillora Pharmacy"""
        
        self.whatsapp.send_message(patient.get("whatsapp"), response)
        
        return {
            "success": True,
            "action": "declined"
        }

    def _handle_forgot(
        self,
        patient: Dict,
        adherence_log_id: str
    ) -> Dict[str, Any]:
        """Handle patient saying they forgot to take medicine."""
        
        # Update log
        self.db.update_adherence_log(adherence_log_id, {
            "taken": False,
            "patient_responded_at": datetime.now().isoformat(),
            "patient_response_raw": "forgot"
        })
        
        # Clear conversation state
        self.db.clear_conversation_state(patient.get("whatsapp"))
        
        language = patient.get("preferred_language", "nepali")
        if language == "nepali":
            response = f"""Thik cha! {patient.get('annotation', '')} {patient.get('name', '')}

Aushadhi bahekna bhaye kripya taadhari garnuhos!
Regular khai effect ramro hunchha! 💊
- Pillora Pharmacy"""
        else:
            response = f"""No problem! {patient.get('annotation', '')} {patient.get('name', '')}

Please try to take your medicine regularly!
Consistency is key for effectiveness! 💊
- Pillora Pharmacy"""
        
        self.whatsapp.send_message(patient.get("whatsapp"), response)
        
        return {
            "success": True,
            "action": "forgot_recorded"
        }

    def calculate_remaining(self, order_item_id: str) -> int:
        """
        Calculate estimated remaining medicine count.
        
        Based on:
        - Original quantity ordered
        - Number of doses taken (from adherence_logs)
        
        Args:
            order_item_id: Order item ID
            
        Returns:
            Estimated remaining count
        """
        try:
            # Get order item
            order_items = self.db.select("order_items", {"id": order_item_id})
            if not order_items:
                return 0
            
            item = order_items[0]
            original_quantity = item.get("quantity", 0)
            
            # Get adherence logs for this item
            logs = self.db.select("adherence_logs", {"order_item_id": order_item_id})
            
            # Count doses taken
            doses_taken = sum(1 for log in logs if log.get("taken") == True)
            
            # Calculate remaining
            remaining = original_quantity - doses_taken
            
            return max(0, remaining)
            
        except Exception as e:
            logger.error(f"Error calculating remaining for {order_item_id}: {e}")
            return 0

    def get_adherence_report(
        self,
        patient_id: str,
        days: int = 30
    ) -> Dict[str, Any]:
        """
        Get adherence statistics for a patient.
        
        Args:
            patient_id: Patient ID
            days: Number of days to analyze
            
        Returns:
            Adherence statistics
        """
        try:
            # Get adherence logs for patient
            logs = self.db.select("adherence_logs", {"patient_id": patient_id})
            
            if not logs:
                return {
                    "total_doses_scheduled": 0,
                    "total_doses_taken": 0,
                    "total_doses_missed": 0,
                    "adherence_percentage": 0,
                    "streak_days": 0
                }
            
            # Filter for last N days
            start_date = date.today() - timedelta(days=days)
            recent_logs = [
                log for log in logs
                if log.get("scheduled_date", "") >= start_date.isoformat()
            ]
            
            total_scheduled = len(recent_logs)
            total_taken = sum(1 for log in recent_logs if log.get("taken") == True)
            total_missed = sum(1 for log in recent_logs if log.get("taken") == False)
            
            adherence_pct = (total_taken / total_scheduled * 100) if total_scheduled > 0 else 0
            
            # Calculate streak
            streak = self._calculate_streak(recent_logs)
            
            return {
                "total_doses_scheduled": total_scheduled,
                "total_doses_taken": total_taken,
                "total_doses_missed": total_missed,
                "adherence_percentage": round(adherence_pct, 1),
                "streak_days": streak
            }
            
        except Exception as e:
            logger.error(f"Error generating adherence report: {e}")
            return {
                "error": str(e)
            }

    def handle_non_responders(self) -> None:
        """
        Handle patients who received reminders but didn't respond.
        
        Called by scheduler once daily at 21:00.
        Flags non-responders in logs.
        Alerts pharmacist after 3 consecutive days.
        """
        try:
            today = date.today()
            
            # Get today's logs that had reminders sent but no response
            logs = self.db.select(
                "adherence_logs",
                {"scheduled_date": today.isoformat()}
            )
            
            non_responders = []
            
            for log in logs:
                if log.get("reminder_sent_at") and not log.get("patient_responded_at"):
                    non_responders.append(log)
            
            if non_responders:
                # Log non-response
                for log in non_responders:
                    self.db.update_adherence_log(log.get("id"), {
                        "notes": "No response to reminder"
                    })
                
                logger.info(f"Found {len(non_responders)} non-responders today")
            
            # Check for 3+ consecutive days of non-response
            patients_to_alert = self._check_consecutive_non_responders()
            
            if patients_to_alert:
                # Alert pharmacist
                message = f"""⚠️ ADHERENCE ALERT

{len(patients_to_alert)} patient(s) have not responded to reminders for 3+ days:

"""
                
                for patient_id in patients_to_alert:
                    patient = self.db.get_patient_by_id(patient_id)
                    if patient:
                        message += f"• {patient.get('annotation', '')} {patient.get('name', '')}\n"
                
                message += """
Please check on these patients.

- Pillora System"""
                
                self.whatsapp.send_message(
                    self.whatsapp.pharmacist_number,
                    message
                )
                
                logger.info(f"Alerted pharmacist about {len(patients_to_alert)} non-responding patients")
            
        except Exception as e:
            logger.error(f"Error handling non-responders: {e}")

    def _get_order_item(self, order_item_id: str) -> Optional[Dict]:
        """Get order item by ID."""
        try:
            items = self.db.select("order_items", {"id": order_item_id})
            return items[0] if items else None
        except:
            return None

    def _get_time_of_day(self, time_str: str) -> str:
        """Determine time of day from time string."""
        try:
            hour = int(time_str.split(":")[0])
            if 5 <= hour < 12:
                return "morning"
            elif 12 <= hour < 17:
                return "afternoon"
            elif 17 <= hour < 21:
                return "evening"
            else:
                return "night"
        except:
            return "morning"

    def _convert_nepali_numerals(self, text: str) -> str:
        """Convert Nepali (Devanagari) numerals to English."""
        result = text
        for nepali, english in self.NEPALI_NUMERALS.items():
            result = result.replace(nepali, english)
        return result

    def _calculate_streak(self, logs: List[Dict]) -> int:
        """Calculate consecutive days with doses taken."""
        if not logs:
            return 0
        
        # Group by date
        by_date = {}
        for log in logs:
            log_date = log.get("scheduled_date")
            if log_date:
                if log_date not in by_date:
                    by_date[log_date] = []
                by_date[log_date].append(log.get("taken", False))
        
        # Check consecutive days backwards from today
        streak = 0
        current = date.today()
        
        for _ in range(365):  # Max 1 year
            date_str = current.isoformat()
            if date_str in by_date:
                # Check if all doses taken that day
                if all(by_date[date_str]):
                    streak += 1
                    current -= timedelta(days=1)
                else:
                    break
            else:
                break
        
        return streak

    def _check_consecutive_non_responders(self) -> List[str]:
        """Find patients with 3+ days of non-response."""
        # This would need to query logs for consecutive days
        # Simplified implementation - return empty for now
        return []
