"""
WhatsApp Service for Pillora

Handles WhatsApp messaging via Twilio for the pharmacy management system.
"""

import logging
from typing import Optional, Dict, Any, List
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from config import config

logger = logging.getLogger(__name__)


class WhatsAppService:
    """WhatsApp messaging service using Twilio."""

    def __init__(self):
        """Initialize Twilio client with credentials from config."""
        try:
            self.client = Client(config.twilio_account_sid, config.twilio_auth_token)
            self.from_number = config.twilio_whatsapp_number
            self.pharmacist_number = config.pharmacist_whatsapp
            logger.info(f"WhatsApp service initialized with number: {self.from_number}")
        except Exception as e:
            logger.error(f"Failed to initialize WhatsApp service: {e}")
            raise

    def send_message(self, to: str, body: str) -> Dict[str, Any]:
        """
        Send a plain WhatsApp message.
        
        Args:
            to: Recipient WhatsApp number (format: whatsapp:+977XXXXXXXXXX)
            body: Message body text
            
        Returns:
            Dictionary with success status, message sid, or error
        """
        try:
            # Ensure 'whatsapp:' prefix
            if not to.startswith("whatsapp:"):
                to = f"whatsapp:{to}"
            
            message = self.client.messages.create(
                from_=self.from_number,
                to=to,
                body=body
            )
            
            logger.info(f"Message sent successfully to {to}: {message.sid}")
            
            return {
                "success": True,
                "sid": message.sid,
                "status": message.status,
                "to": to
            }
            
        except TwilioRestException as e:
            logger.error(f"Twilio error sending message to {to}: {e}")
            return {
                "success": False,
                "error": str(e),
                "error_code": e.code,
                "to": to
            }
        except Exception as e:
            logger.error(f"Error sending WhatsApp message to {to}: {e}")
            return {
                "success": False,
                "error": str(e),
                "to": to
            }

    def send_order_confirmation(
        self, 
        patient: Dict, 
        order: Dict, 
        items: List[Dict]
    ) -> Dict[str, Any]:
        """Send order received confirmation to patient."""
        from utils.message_templates import MessageTemplates
        
        # Get order short ID (last 6 characters)
        order_id = order.get("id", "")[-6:]
        
        # Build items text
        items_text = ""
        for item in items:
            items_text += f"\n• {item.get('quantity')}x {item.get('medicine_name', 'Medicine')} - {item.get('dosage_instructions', '')}"
        
        # Get message in patient's language
        language = patient.get("preferred_language", "nepali")
        message = MessageTemplates.order_received(
            patient_name=patient.get("name", ""),
            annotation=patient.get("annotation", ""),
            order_id=order_id,
            items=items,
            language=language
        )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_pharmacist_verification_request(
        self,
        order: Dict,
        patient: Dict,
        items: List[Dict]
    ) -> Dict[str, Any]:
        """Send order details to pharmacist for verification/approval."""
        from utils.message_templates import MessageTemplates
        
        order_id = order.get("id", "")[-6:]
        
        # Build items list for pharmacist
        items_list = []
        for item in items:
            items_list.append({
                "medicine": item.get("medicine_name", "Unknown"),
                "quantity": item.get("quantity", 0),
                "dosage": item.get("dosage_instructions", ""),
                "total": item.get("total_price", 0)
            })
        
        message = MessageTemplates.pharmacist_verification(
            patient_name=patient.get("name", ""),
            phone=patient.get("phone", ""),
            order_id=order_id,
            items=items_list,
            total=order.get("total_amount", 0)
        )
        
        return self.send_message(self.pharmacist_number, message)

    def send_verification_result_to_patient(
        self,
        patient: Dict,
        order: Dict,
        approved: bool,
        reason: str = None
    ) -> Dict[str, Any]:
        """Send order verification result to patient."""
        from utils.message_templates import MessageTemplates
        
        order_id = order.get("id", "")[-6:]
        language = patient.get("preferred_language", "nepali")
        
        if approved:
            message = MessageTemplates.order_approved(
                patient_name=patient.get("name", ""),
                annotation=patient.get("annotation", ""),
                order_id=order_id,
                language=language,
                phone=config.pharmacy_phone
            )
        else:
            message = MessageTemplates.order_rejected(
                patient_name=patient.get("name", ""),
                annotation=patient.get("annotation", ""),
                reason=reason or "Order could not be processed",
                language=language,
                phone=config.pharmacy_phone
            )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_delivery_update(
        self,
        patient: Dict,
        order: Dict,
        status: str
    ) -> Dict[str, Any]:
        """Send delivery status update to patient."""
        from utils.message_templates import MessageTemplates
        
        language = patient.get("preferred_language", "nepali")
        
        if status == "out_for_delivery":
            message = MessageTemplates.out_for_delivery(
                patient_name=patient.get("name", ""),
                annotation=patient.get("annotation", ""),
                order_id=order.get("id", "")[-6:],
                language=language
            )
        elif status == "delivered":
            message = MessageTemplates.delivered(
                patient_name=patient.get("name", ""),
                annotation=patient.get("annotation", ""),
                order_id=order.get("id", "")[-6:],
                language=language
            )
        else:
            logger.warning(f"Unknown delivery status: {status}")
            return {"success": False, "error": "Unknown status"}
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_adherence_reminder(
        self,
        patient: Dict,
        medicine_name: str,
        dosage: str,
        remaining_count: int = None,
        time_of_day: str = "morning"
    ) -> Dict[str, Any]:
        """Send daily medication reminder to patient."""
        from utils.message_templates import MessageTemplates
        
        language = patient.get("preferred_language", "nepali")
        
        message = MessageTemplates.adherence_reminder(
            patient_name=patient.get("name", ""),
            annotation=patient.get("annotation", ""),
            medicine_name=medicine_name,
            dosage=dosage,
            time_of_day=time_of_day,
            remaining_count=remaining_count,
            language=language
        )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_reorder_prompt(
        self,
        patient: Dict,
        medicine_name: str,
        remaining: int
    ) -> Dict[str, Any]:
        """Ask patient if they want to reorder medicine."""
        from utils.message_templates import MessageTemplates
        
        language = patient.get("preferred_language", "nepali")
        
        message = MessageTemplates.reorder_prompt(
            patient_name=patient.get("name", ""),
            annotation=patient.get("annotation", ""),
            medicine_name=medicine_name,
            remaining=remaining,
            language=language
        )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_appointment_confirmation(
        self,
        patient: Dict,
        appointment: Dict,
        doctor_name: str
    ) -> Dict[str, Any]:
        """Send appointment confirmation to patient."""
        from utils.message_templates import MessageTemplates
        
        language = patient.get("preferred_language", "nepali")
        
        # Format datetime
        scheduled_at = appointment.get("scheduled_at", "")
        if scheduled_at:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
                datetime_str = dt.strftime("%d %B %Y at %I:%M %p")
            except:
                datetime_str = scheduled_at
        else:
            datetime_str = "scheduled time"
        
        message = MessageTemplates.appointment_confirmed(
            patient_name=patient.get("name", ""),
            annotation=patient.get("annotation", ""),
            doctor_name=doctor_name,
            datetime_str=datetime_str,
            language=language
        )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_appointment_reminder(
        self,
        patient: Dict,
        appointment: Dict,
        doctor_name: str
    ) -> Dict[str, Any]:
        """Send appointment reminder to patient (1 hour before)."""
        from utils.message_templates import MessageTemplates
        
        language = patient.get("preferred_language", "nepali")
        
        # Format datetime
        scheduled_at = appointment.get("scheduled_at", "")
        if scheduled_at:
            try:
                from datetime import datetime
                dt = datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
                datetime_str = dt.strftime("%I:%M %p")
            except:
                datetime_str = scheduled_at
        else:
            datetime_str = "scheduled time"
        
        message = MessageTemplates.appointment_reminder(
            patient_name=patient.get("name", ""),
            annotation=patient.get("annotation", ""),
            doctor_name=doctor_name,
            datetime_str=datetime_str,
            language=language
        )
        
        return self.send_message(patient.get("whatsapp", ""), message)

    def send_low_stock_alert_to_pharmacist(
        self,
        medicines: List[Dict]
    ) -> Dict[str, Any]:
        """Send low stock inventory alert to pharmacist."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.low_stock_alert(medicines)
        
        return self.send_message(self.pharmacist_number, message)

    def get_message_status(self, message_sid: str) -> Optional[str]:
        """Get message delivery status."""
        try:
            message = self.client.messages(message_sid).fetch()
            return message.status
        except Exception as e:
            logger.error(f"Error getting message status: {e}")
            return None


# Singleton instance
whatsapp_service = WhatsAppService()
