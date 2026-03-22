"""
Appointment Agent for Pillora

Handles doctor appointment booking flow.
"""

import logging
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

logger = logging.getLogger(__name__)


class AppointmentAgent:
    """
    Appointment Agent for Pillora Pharmacy.
    
    Handles doctor appointment booking via WhatsApp.
    """

    def __init__(self, db, whatsapp):
        """Initialize AppointmentAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "AppointmentAgent"
        self.description = "Handles doctor appointment booking"
        logger.info("AppointmentAgent initialized")

    def start_booking_flow(self, whatsapp_number: str) -> str:
        """
        Start appointment booking flow.
        
        Called when patient types "appointment" or "doctor" in message.
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            
        Returns:
            Booking start message with available doctors
        """
        try:
            # Get patient
            patient = self.db.get_patient_by_whatsapp(whatsapp_number)
            if not patient:
                return "Please register first before booking an appointment."
            
            # Get active doctors
            doctors = self.db.get_all_doctors(active_only=True)
            
            if not doctors:
                return "Sorry, no doctors are available at the moment."
            
            # Set conversation state
            doctor_list = [
                {"id": d.get("id"), "name": d.get("name"), "specialization": d.get("specialization")}
                for d in doctors
            ]
            
            self.db.set_conversation_state(
                whatsapp_number,
                "appointment_booking",
                "choose_doctor",
                {"available_doctors": doctor_list}
            )
            
            # Build message
            language = patient.get("preferred_language", "nepali")
            
            if language == "nepali":
                message = f"""🏥 Namaste {patient.get('annotation', '')} {patient.get('name', '')}!

Pillora ma appointment book garnuhos!

Available doctors:
"""
            else:
                message = f"""🏥 Hello {patient.get('annotation', '')} {patient.get('name', '')}!

Book your appointment at Pillora!

Available doctors:
"""
            
            for i, doctor in enumerate(doctors, 1):
                message += f"\n{i}. Dr. {doctor.get('name', '')} - {doctor.get('specialization', '')}"
            
            if language == "nepali":
                message += "\n\nReply with the number of your choice."
            else:
                message += "\n\nReply with the number of your choice."
            
            return message
            
        except Exception as e:
            logger.error(f"Error starting booking flow: {e}")
            return "Sorry, an error occurred. Please try again."

    def process_booking_response(
        self,
        whatsapp_number: str,
        message: str
    ) -> str:
        """
        Process patient's booking response.
        
        Handles multi-step conversation:
        - Step 1: choose_doctor → choose_slot
        - Step 2: choose_slot → confirm
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            message: Patient's response
            
        Returns:
            Next step message or confirmation
        """
        try:
            # Get conversation state
            conv_state = self.db.get_conversation_state(whatsapp_number)
            
            if not conv_state:
                return "Please start with 'appointment' or 'doctor' to book."
            
            flow = conv_state.get("current_flow")
            step = conv_state.get("current_step")
            context = conv_state.get("context_data", {})
            
            if flow != "appointment_booking":
                return "Please start with 'appointment' or 'doctor' to book."
            
            # Handle based on step
            if step == "choose_doctor":
                return self._handle_choose_doctor(whatsapp_number, message, context)
            elif step == "choose_slot":
                return self._handle_choose_slot(whatsapp_number, message, context)
            else:
                return "Something went wrong. Please start again with 'appointment'."
                
        except Exception as e:
            logger.error(f"Error processing booking response: {e}")
            return "Sorry, an error occurred. Please try again."

    def _handle_choose_doctor(
        self,
        whatsapp_number: str,
        message: str,
        context: Dict
    ) -> str:
        """Handle doctor selection."""
        try:
            # Parse number from message
            # Handle both English and Nepali numerals
            message_converted = self._convert_nepali_numerals(message)
            number_match = re.search(r'\d+', message_converted)
            
            if not number_match:
                return "Please reply with a number (1, 2, 3, etc.)"
            
            choice = int(number_match.group())
            doctors = context.get("available_doctors", [])
            
            if choice < 1 or choice > len(doctors):
                return f"Please choose a number between 1 and {len(doctors)}"
            
            # Get selected doctor
            selected_doctor = doctors[choice - 1]
            doctor_id = selected_doctor.get("id")
            
            # Get available slots for next 7 days
            slots = self.get_available_slots(doctor_id, days_ahead=7)
            
            if not slots:
                return "No available slots for this doctor. Please try another doctor."
            
            # Update conversation state
            self.db.set_conversation_state(
                whatsapp_number,
                "appointment_booking",
                "choose_slot",
                {
                    "doctor_id": doctor_id,
                    "doctor_name": f"Dr. {selected_doctor.get('name', '')}",
                    "available_slots": slots
                }
            )
            
            # Get patient for language
            patient = self.db.get_patient_by_whatsapp(whatsapp_number)
            language = patient.get("preferred_language", "nepali") if patient else "nepali"
            
            # Build slots message
            if language == "nepali":
                message = f"✅ Dr. {selected_doctor.get('name', '')} select bhayo!\n\nAvailable slots:"
            else:
                message = f"✅ You selected Dr. {selected_doctor.get('name', '')}!\n\nAvailable slots:"
            
            for i, slot in enumerate(slots[:10], 1):  # Show max 10 slots
                display = slot.get("display", "")
                message += f"\n{i}. {display}"
            
            if language == "nepali":
                message += "\n\nReply with slot number."
            else:
                message += "\n\nReply with slot number."
            
            return message
            
        except Exception as e:
            logger.error(f"Error handling choose doctor: {e}")
            return "Error processing your selection. Please try again."

    def _handle_choose_slot(
        self,
        whatsapp_number: str,
        message: str,
        context: Dict
    ) -> str:
        """Handle slot selection and create appointment."""
        try:
            # Parse number from message
            message_converted = self._convert_nepali_numerals(message)
            number_match = re.search(r'\d+', message_converted)
            
            if not number_match:
                return "Please reply with a slot number"
            
            choice = int(number_match.group())
            slots = context.get("available_slots", [])
            
            if choice < 1 or choice > len(slots):
                return f"Please choose a number between 1 and {len(slots)}"
            
            # Get selected slot
            selected_slot = slots[choice - 1]
            slot_datetime = selected_slot.get("datetime")
            
            # Get patient
            patient = self.db.get_patient_by_whatsapp(whatsapp_number)
            if not patient:
                return "Patient not found. Please register first."
            
            # Create appointment
            doctor_id = context.get("doctor_id")
            
            appointment_data = {
                "patient_id": patient.get("id"),
                "doctor_id": doctor_id,
                "scheduled_at": slot_datetime,
                "status": "scheduled",
                "reason": "General consultation"
            }
            
            appointment = self.db.create_appointment(appointment_data)
            
            if not appointment:
                return "Error creating appointment. Please try again."
            
            # Clear conversation state
            self.db.clear_conversation_state(whatsapp_number)
            
            # Send confirmation
            doctor_name = context.get("doctor_name", "Doctor")
            display_time = selected_slot.get("display", "")
            
            self.whatsapp.send_appointment_confirmation(
                patient=patient,
                appointment=appointment,
                doctor_name=doctor_name
            )
            
            # Notify doctor if they have WhatsApp
            doctor = self.db.get_doctor_by_id(doctor_id)
            if doctor and doctor.get("whatsapp"):
                doctor_msg = f"""📅 NEW APPOINTMENT

Patient: {patient.get('annotation', '')} {patient.get('name', '')}
Time: {display_time}

- Pillora System"""
                self.whatsapp.send_message(doctor.get("whatsapp"), doctor_msg)
            
            # Build confirmation message
            language = patient.get("preferred_language", "nepali")
            
            if language == "nepali":
                confirmation = f"""✅ Appointment Confirm Bhayo!

Doctor: {doctor_name}
Samay: {display_time}

Dhanyabad! 🙏
- Pillora Pharmacy"""
            else:
                confirmation = f"""✅ Appointment Confirmed!

Doctor: {doctor_name}
Time: {display_time}

Thank you! 🙏
- Pillora Pharmacy"""
            
            return confirmation
            
        except Exception as e:
            logger.error(f"Error handling choose slot: {e}")
            return "Error booking appointment. Please try again."

    def get_available_slots(
        self,
        doctor_id: str,
        days_ahead: int = 7
    ) -> List[Dict]:
        """
        Get available appointment slots for a doctor.
        
        Args:
            doctor_id: Doctor ID
            days_ahead: Number of days to look ahead
            
        Returns:
            List of available slots with datetime and display
        """
        try:
            # Get doctor
            doctor = self.db.get_doctor_by_id(doctor_id)
            if not doctor:
                return []
            
            available_days = doctor.get("available_days", [])
            start_time = doctor.get("start_time", "09:00")
            end_time = doctor.get("end_time", "17:00")
            slot_duration = doctor.get("slot_duration_minutes", 30)
            
            slots = []
            today = date.today()
            
            # Check next N days
            for day_offset in range(1, days_ahead + 1):
                check_date = today + timedelta(days=day_offset)
                day_name = check_date.strftime("%A").lower()
                
                # Check if doctor is available on this day
                if day_name not in available_days:
                    continue
                
                # Generate time slots
                start_dt = datetime.strptime(start_time, "%H:%M")
                end_dt = datetime.strptime(end_time, "%H:%M")
                
                while start_dt < end_dt:
                    slot_datetime = datetime.combine(check_date, start_dt.time())
                    
                    # Check if slot is already booked
                    is_booked = self._is_slot_booked(doctor_id, slot_datetime)
                    
                    if not is_booked:
                        # Format display
                        display = self._format_slot_display(slot_datetime)
                        
                        slots.append({
                            "datetime": slot_datetime.isoformat(),
                            "display": display
                        })
                    
                    start_dt += timedelta(minutes=slot_duration)
            
            return slots
            
        except Exception as e:
            logger.error(f"Error getting available slots: {e}")
            return []

    def _is_slot_booked(self, doctor_id: str, slot_datetime: datetime) -> bool:
        """Check if a time slot is already booked."""
        try:
            # Get appointments for this doctor on this date
            date_str = slot_datetime.date().isoformat()
            
            appointments = self.db.select(
                "appointments",
                {"doctor_id": doctor_id}
            )
            
            for apt in appointments:
                if apt.get("status") in ["scheduled", "confirmed"]:
                    scheduled = apt.get("scheduled_at", "")
                    if date_str in str(scheduled):
                        # Check time
                        try:
                            scheduled_dt = datetime.fromisoformat(scheduled.replace("Z", "+00:00"))
                            if scheduled_dt.time() == slot_datetime.time():
                                return True
                        except:
                            pass
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking slot booked: {e}")
            return False

    def _format_slot_display(self, dt: datetime) -> str:
        """Format datetime for display."""
        # Check if today/tomorrow
        today = date.today()
        tomorrow = today + timedelta(days=1)
        
        if dt.date() == today:
            day_str = "Today"
        elif dt.date() == tomorrow:
            day_str = "Tomorrow"
        else:
            day_str = dt.strftime("%d %b")
        
        time_str = dt.strftime("%I:%M %p")
        
        return f"{day_str} {time_str}"

    def _convert_nepali_numerals(self, text: str) -> str:
        """Convert Nepali (Devanagari) numerals to English."""
        nepali_numerals = {
            '०': '0', '१': '1', '२': '2', '३': '3', '४': '4',
            '५': '5', '६': '6', '७': '7', '८': '8', '९': '9'
        }
        
        result = text
        for nepali, english in nepali_numerals.items():
            result = result.replace(nepali, english)
        
        return result

    def send_appointment_reminders(self) -> Dict[str, Any]:
        """
        Send reminders for upcoming appointments.
        
        Called by scheduler every hour.
        
        Returns:
            Count of reminders sent
        """
        try:
            appointments = self.db.get_appointments_needing_reminder()
            
            if not appointments:
                return {"reminders_sent": 0}
            
            sent_count = 0
            
            for apt in appointments:
                patient = self.db.get_patient_by_id(apt.get("patient_id"))
                doctor = self.db.get_doctor_by_id(apt.get("doctor_id"))
                
                if patient and doctor:
                    doctor_name = f"Dr. {doctor.get('name', '')}"
                    
                    self.whatsapp.send_appointment_reminder(
                        patient=patient,
                        appointment=apt,
                        doctor_name=doctor_name
                    )
                    
                    # Mark reminder as sent
                    self.db.update_appointment(apt.get("id"), {"reminder_sent": True})
                    
                    sent_count += 1
            
            logger.info(f"Sent {sent_count} appointment reminders")
            
            return {"reminders_sent": sent_count}
            
        except Exception as e:
            logger.error(f"Error sending appointment reminders: {e}")
            return {"reminders_sent": 0, "error": str(e)}

    def cancel_appointment(
        self,
        appointment_id: str,
        reason: str = None
    ) -> Dict[str, Any]:
        """
        Cancel an appointment.
        
        Args:
            appointment_id: Appointment ID
            reason: Cancellation reason
            
        Returns:
            Success status
        """
        try:
            appointment = self.db.get_appointment_by_id(appointment_id)
            if not appointment:
                return {"success": False, "error": "Appointment not found"}
            
            # Update status
            self.db.update_appointment(appointment_id, {
                "status": "cancelled",
                "cancelled_reason": reason or "Cancelled by patient"
            })
            
            # Notify patient
            patient = self.db.get_patient_by_id(appointment.get("patient_id"))
            if patient:
                language = patient.get("preferred_language", "nepali")
                
                if language == "nepali":
                    message = "Tapai ko appointment cancel bhayo. Re-book garnu bhaye feri bhannu hola!"
                else:
                    message = "Your appointment has been cancelled. Please re-book if needed."
                
                self.whatsapp.send_message(patient.get("whatsapp"), message)
            
            return {"success": True}
            
        except Exception as e:
            logger.error(f"Error cancelling appointment: {e}")
            return {"success": False, "error": str(e)}

    def get_todays_appointments(self) -> List[Dict]:
        """Get today's appointments."""
        try:
            return self.db.get_todays_appointments()
        except Exception as e:
            logger.error(f"Error getting today's appointments: {e}")
            return []
