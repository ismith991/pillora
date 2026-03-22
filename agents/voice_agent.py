"""
Voice Agent for Pillora

Handles voice calls via Bland.ai API for medication reminders and inbound calls.
"""

import logging
import requests
from typing import Dict, Any, Optional
from datetime import datetime

from config import config

logger = logging.getLogger(__name__)


class VoiceAgent:
    """
    Voice Agent for Pillora Pharmacy.
    
    Uses Bland.ai for outbound calls and inbound call handling.
    """

    BLAND_API_BASE = "https://api.bland.ai/v1"

    def __init__(self, db, whatsapp):
        """Initialize VoiceAgent with services."""
        self.db = db
        self.whatsapp = whatsapp
        self.api_key = config.blandai_api_key
        self.name = "VoiceAgent"
        logger.info("VoiceAgent initialized")

    def _get_headers(self) -> Dict[str, str]:
        """Get headers for Bland.ai API calls."""
        return {
            "authorization": self.api_key,
            "Content-Type": "application/json"
        }

    def make_adherence_call(
        self,
        patient: Dict,
        medicine_name: str,
        remaining_count: int
    ) -> Dict[str, Any]:
        """
        Make outbound call for medication adherence reminder.
        
        Called when patient hasn't responded to WhatsApp for 2 hours.
        
        Args:
            patient: Patient dictionary
            medicine_name: Name of medicine to remind about
            remaining_count: Estimated remaining doses
            
        Returns:
            Call result with call_id or error
        """
        try:
            # Build call script
            annotation = patient.get("annotation", "")
            patient_name = patient.get("name", "")
            
            # Customize greeting based on annotation
            if annotation in ["aama", "buwa"]:
                greeting = f"Namaste {annotation} {patient_name}!"
            else:
                greeting = f"Hello {patient_name}!"
            
            script = f"""{greeting} This is Pillora Pharmacy calling.

This is a reminder to take your {medicine_name}.
You have approximately {remaining_count} doses remaining.

If you need a refill, please reply to our WhatsApp message or visit our pharmacy.
Thank you and take care. Goodbye!"""
            
            phone = patient.get("phone", "")
            if not phone:
                return {"success": False, "error": "No phone number"}
            
            # Make API call
            payload = {
                "phone_number": phone,
                "task": script,
                "voice": "maya",
                "language": "en",
                "max_duration": 2,
                "record": True,
                "metadata": {
                    "patient_id": patient.get("id"),
                    "type": "adherence_reminder",
                    "medicine": medicine_name
                }
            }
            
            response = requests.post(
                f"{self.BLAND_API_BASE}/calls",
                headers=self._get_headers(),
                json=payload,
                timeout=30
            )
            
            if response.status_code == 200 or response.status_code == 201:
                data = response.json()
                call_id = data.get("call_id")
                
                logger.info(f"Adherence call initiated for patient {patient.get('id')}: {call_id}")
                
                return {
                    "success": True,
                    "call_id": call_id,
                    "patient_id": patient.get("id")
                }
            else:
                error_msg = f"Bland.ai API error: {response.status_code}"
                logger.error(f"{error_msg}: {response.text}")
                
                # Fall back to WhatsApp
                self._fallback_to_whatsapp(patient, medicine_name, remaining_count)
                
                return {
                    "success": False,
                    "error": error_msg,
                    "fallback": "whatsapp"
                }
                
        except requests.exceptions.RequestException as e:
            logger.error(f"Error making adherence call: {e}")
            
            # Fall back to WhatsApp
            try:
                self._fallback_to_whatsapp(patient, medicine_name, remaining_count)
            except:
                pass
            
            return {
                "success": False,
                "error": str(e),
                "fallback": "whatsapp"
            }
        except Exception as e:
            logger.error(f"Unexpected error in adherence call: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def _fallback_to_whatsapp(
        self,
        patient: Dict,
        medicine_name: str,
        remaining_count: int
    ):
        """Fallback to WhatsApp if voice call fails."""
        try:
            self.whatsapp.send_adherence_reminder(
                patient=patient,
                medicine_name=medicine_name,
                dosage="",
                remaining_count=remaining_count
            )
            logger.info(f"Fallback WhatsApp sent to patient {patient.get('id')}")
        except Exception as e:
            logger.error(f"Fallback WhatsApp failed: {e}")

    def handle_inbound_call(self, caller_id: str) -> str:
        """
        Generate call script for inbound call handling.
        
        Args:
            caller_id: Phone number of caller
            
        Returns:
            Call script for Bland.ai to use
        """
        # Try to find patient by phone
        patient = None
        if caller_id:
            # Format phone
            phone = caller_id.replace("whatsapp:+", "").replace("+", "")
            patient = self.db.get_patient_by_phone(phone)
        
        if patient:
            # Known patient
            annotation = patient.get("annotation", "")
            name = patient.get("name", "")
            
            return f"""Namaste {annotation} {name}! Welcome to Pillora Pharmacy.

To check your order status, press 1.
To book a doctor appointment, press 2.
To speak with our pharmacist, press 3.
To repeat this menu, press 4."""
        
        else:
            # Unknown caller
            return """Namaste! Welcome to Pillora Pharmacy.

To check your order status, press 1.
To book a doctor appointment, press 2.
To speak with our pharmacist, press 3.
To repeat this menu, press 4."""

    def process_inbound_choice(
        self,
        caller_id: str,
        choice: str
    ) -> str:
        """
        Process caller's menu choice.
        
        Args:
            caller_id: Phone number of caller
            choice: DTMF choice (1, 2, 3, 4)
            
        Returns:
            Response script
        """
        phone = caller_id.replace("whatsapp:+", "").replace("+", "")
        
        # Choice 1: Order status
        if choice == "1":
            patient = self.db.get_patient_by_phone(phone)
            if patient:
                orders = self.db.get_orders_by_patient(patient.get("id"))
                if orders:
                    latest = orders[0]
                    status = latest.get("status", "unknown")
                    order_id = latest.get("id", "")[-6:]
                    return f"Your latest order, number {order_id}, is currently {status}. Thank you for calling Pillora Pharmacy. Goodbye!"
                else:
                    return "You have no orders with us. Thank you for calling Pillora Pharmacy. Goodbye!"
            return "We couldn't find your account. Please visit our pharmacy or contact us on WhatsApp. Thank you!"
        
        # Choice 2: Book appointment
        elif choice == "2":
            return """To book a doctor appointment, please send a WhatsApp message to our pharmacy number saying 'appointment'. Our team will help you schedule. Thank you for calling Pillora Pharmacy. Goodbye!"""
        
        # Choice 3: Speak with pharmacist
        elif choice == "3":
            return """Please hold while we connect you to our pharmacist."""
        
        # Choice 4: Repeat menu
        elif choice == "4":
            return self.handle_inbound_call(caller_id)
        
        else:
            return "Invalid option. Please try again. Goodbye!"

    def make_appointment_reminder_call(
        self,
        patient: Dict,
        appointment: Dict,
        doctor_name: str
    ) -> Dict[str, Any]:
        """
        Make outbound call for appointment reminder.
        
        Args:
            patient: Patient dictionary
            appointment: Appointment dictionary
            doctor_name: Doctor's name
            
        Returns:
            Call result
        """
        try:
            annotation = patient.get("annotation", "")
            patient_name = patient.get("name", "")
            
            # Format appointment time
            scheduled = appointment.get("scheduled_at", "")
            try:
                dt = datetime.fromisoformat(scheduled.replace("Z", "+00:00"))
                time_str = dt.strftime("%I:%M %p")
            except:
                time_str = "your scheduled time"
            
            script = f"""Namaste {annotation} {patient_name}! This is Pillora Pharmacy calling.

This is a reminder that you have an appointment with {doctor_name} today at {time_str}.

Please arrive on time.
Thank you!
"""
            
            phone = patient.get("phone", "")
            if not phone:
                return {"success": False, "error": "No phone number"}
            
            payload = {
                "phone_number": phone,
                "task": script,
                "voice": "maya",
                "language": "en",
                "max_duration": 1,
                "record": True,
                "metadata": {
                    "patient_id": patient.get("id"),
                    "type": "appointment_reminder",
                    "appointment_id": appointment.get("id")
                }
            }
            
            response = requests.post(
                f"{self.BLAND_API_BASE}/calls",
                headers=self._get_headers(),
                json=payload,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                data = response.json()
                return {
                    "success": True,
                    "call_id": data.get("call_id"),
                    "patient_id": patient.get("id")
                }
            else:
                return {
                    "success": False,
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Error making appointment reminder call: {e}")
            return {"success": False, "error": str(e)}

    def get_call_status(self, call_id: str) -> Dict[str, Any]:
        """
        Poll Bland.ai for call status.
        
        Args:
            call_id: Bland.ai call ID
            
        Returns:
            Call status details
        """
        try:
            response = requests.get(
                f"{self.BLAND_API_BASE}/calls/{call_id}",
                headers=self._get_headers(),
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "completed": data.get("status") == "completed",
                    "duration": data.get("duration"),
                    "outcome": data.get("outcome", "unknown"),
                    "recording_url": data.get("recording_url")
                }
            else:
                return {
                    "error": f"API error: {response.status_code}"
                }
                
        except Exception as e:
            logger.error(f"Error getting call status: {e}")
            return {"error": str(e)}

    def handle_voicemail_fallback(
        self,
        patient: Dict,
        medicine_name: str
    ) -> Dict[str, Any]:
        """
        Handle case where call goes to voicemail.
        
        Args:
            patient: Patient dictionary
            medicine_name: Medicine name
            
        Returns:
            Result of voicemail handling
        """
        # Log the voicemail attempt
        logger.info(f"Call went to voicemail for patient {patient.get('id')}")
        
        # Send WhatsApp instead
        return self._fallback_to_whatsapp(
            patient,
            medicine_name,
            None
        )

    def escalate_to_phone_call(
        self,
        patient_id: str,
        reason: str
    ) -> Dict[str, Any]:
        """
        Escalate a patient to phone call (for urgent matters).
        
        Args:
            patient_id: Patient ID
            reason: Reason for escalation
            
        Returns:
            Call result
        """
        try:
            patient = self.db.get_patient_by_id(patient_id)
            if not patient:
                return {"success": False, "error": "Patient not found"}
            
            script = f"""This is Pillora Pharmacy calling regarding {reason}.

Please contact us as soon as possible.
Thank you."""
            
            phone = patient.get("phone", "")
            payload = {
                "phone_number": phone,
                "task": script,
                "voice": "maya",
                "language": "en",
                "max_duration": 1,
                "metadata": {
                    "patient_id": patient_id,
                    "type": "escalation",
                    "reason": reason
                }
            }
            
            response = requests.post(
                f"{self.BLAND_API_BASE}/calls",
                headers=self._get_headers(),
                json=payload,
                timeout=30
            )
            
            if response.status_code in [200, 201]:
                return {
                    "success": True,
                    "call_id": response.json().get("call_id")
                }
            return {"success": False, "error": "API error"}
            
        except Exception as e:
            logger.error(f"Error in escalation call: {e}")
            return {"success": False, "error": str(e)}
