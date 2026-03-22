"""
Voice Service

Handles voice calls via Bland.ai for Pillora pharmacy system.
"""

import logging
from typing import Optional, Dict, Any
import httpx
from config import config

logger = logging.getLogger(__name__)


class VoiceService:
    """Voice calling service using Bland.ai."""
    
    def __init__(self):
        """Initialize Bland.ai client."""
        self.api_key = config.blandai_api_key
        self.base_url = "https://api.bland.ai"
        self.headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json"
        }
        logger.info("Voice service initialized with Bland.ai")
    
    async def make_call(
        self,
        to: str,
        message: str,
        task: Optional[str] = None,
        voice: str = "21 ada",
        language: str = "en",
        max_duration: int = 5,
        transfer_phone: Optional[str] = None,
        webhook_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Make an outbound voice call.
        
        Args:
            to: Recipient phone number
            message: Message to say during call
            task: Optional task for AI to perform
            voice: Voice ID to use
            language: Language code
            max_duration: Maximum call duration in minutes
            transfer_phone: Phone to transfer to
            webhook_url: Webhook for call events
            
        Returns:
            Dictionary with call ID and status
        """
        try:
            payload = {
                "phone_number": to,
                "task": task or message,
                "voice": voice,
                "language": language,
                "max_duration": max_duration,
                "remove_background_noise": True,
                "answer_callback_url": webhook_url
            }
            
            if transfer_phone:
                payload["transfer_phone_number"] = transfer_phone
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/v1/calls",
                    headers=self.headers,
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    logger.info(f"Call initiated to {to}: {result.get('call_id')}")
                    return {
                        "success": True,
                        "call_id": result.get("call_id"),
                        "status": "initiated"
                    }
                else:
                    logger.error(f"Bland.ai API error: {response.text}")
                    return {
                        "success": False,
                        "error": response.text
                    }
                    
        except Exception as e:
            logger.error(f"Error making call: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def call_medication_reminder(
        self,
        to: str,
        patient_name: str,
        medicine_name: str,
        dosage: str,
        time: str
    ) -> Dict[str, Any]:
        """Make a medication reminder call."""
        message = (
            f"Hello {patient_name}, this is a reminder from {config.pharmacy_name}. "
            f"Please take your medication {medicine_name}, dosage {dosage}, "
            f"at {time}. "
            f"Thank you, stay healthy!"
        )
        
        return await self.make_call(
            to=to,
            message=message,
            task="deliver medication reminder"
        )
    
    async def call_appointment_reminder(
        self,
        to: str,
        patient_name: str,
        doctor_name: str,
        appointment_date: str,
        appointment_time: str,
        hospital: str
    ) -> Dict[str, Any]:
        """Make an appointment reminder call."""
        message = (
            f"Hello {patient_name}, this is a reminder from {config.pharmacy_name}. "
            f"You have an appointment with Doctor {doctor_name} "
            f"on {appointment_date} at {appointment_time} "
            f"at {hospital}. "
            f"Thank you."
        )
        
        return await self.make_call(
            to=to,
            message=message,
            task="deliver appointment reminder"
        )
    
    async def call_order_update(
        self,
        to: str,
        patient_name: str,
        order_number: str,
        status: str
    ) -> Dict[str, Any]:
        """Make an order status update call."""
        message = (
            f"Hello {patient_name}, this is an update from {config.pharmacy_name}. "
            f"Your order number {order_number} is now {status}. "
            f"Thank you for choosing {config.pharmacy_name}."
        )
        
        return await self.make_call(
            to=to,
            message=message,
            task="deliver order update"
        )
    
    async def call_adherence_check(
        self,
        to: str,
        patient_name: str,
        medicine_name: str
    ) -> Dict[str, Any]:
        """Make an adherence check call."""
        task = (
            f"Call {patient_name} and ask if they took their medication {medicine_name} today. "
            f"Ask them to confirm if they took it or missed it. "
            f"Thank them and end the call."
        )
        
        return await self.make_call(
            to=to,
            message=task,
            task=task,
            max_duration=3
        )
    
    async def get_call_status(self, call_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a call."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    f"{self.base_url}/v1/calls/{call_id}",
                    headers=self.headers,
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    return response.json()
                return None
                
        except Exception as e:
            logger.error(f"Error getting call status: {e}")
            return None


# Singleton instance
voice_service = VoiceService()
