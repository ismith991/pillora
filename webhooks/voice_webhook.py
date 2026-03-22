"""
Voice Webhook for Pillora

FastAPI router for handling inbound voice calls and status updates from Bland.ai.
"""

import logging
from typing import Dict, Any
from fastapi import APIRouter, Request, HTTPException
from pydantic import BaseModel

from config import config
from services.supabase_client import supabase_service
from services.whatsapp import whatsapp_service
from agents.voice_agent import VoiceAgent

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook/voice", tags=["voice"])

# Initialize voice agent
voice_agent = VoiceAgent(supabase_service, whatsapp_service)


# Request/Response models
class InboundCallRequest(BaseModel):
    """Request model for inbound call."""
    caller_id: str
    call_id: str


class CallStatusRequest(BaseModel):
    """Request model for call status update."""
    call_id: str
    status: str
    duration: float = None
    outcome: str = None


@router.post("/inbound")
async def handle_inbound_call(request: Request):
    """
    Handle inbound voice call from Bland.ai.
    
    This endpoint is called when someone calls the Pillora phone number.
    Returns the appropriate call script based on caller's identity.
    """
    try:
        # Get call details from request
        body = await request.json()
        
        caller_id = body.get("caller_id", "")
        call_id = body.get("call_id", "")
        
        logger.info(f"Inbound call from {caller_id}, call_id: {call_id}")
        
        # Get call script based on caller
        script = voice_agent.handle_inbound_call(caller_id)
        
        # Return script for Bland.ai to read
        return {
            "script": script,
            "action": "speak"
        }
        
    except Exception as e:
        logger.error(f"Error handling inbound call: {e}")
        return {
            "script": "Thank you for calling Pillora Pharmacy. Please try again later. Goodbye!",
            "action": "speak"
        }


@router.post("/status")
async def handle_call_status(request: Request):
    """
    Handle call status updates from Bland.ai.
    
    Called when a call completes or has status changes.
    Logs the call and can trigger follow-up actions.
    """
    try:
        body = await request.json()
        
        call_id = body.get("call_id", "")
        status = body.get("status", "")
        duration = body.get("duration", 0)
        outcome = body.get("outcome", "")
        
        logger.info(f"Call {call_id} status: {status}, outcome: {outcome}")
        
        # Get call details from Bland.ai if needed
        call_details = voice_agent.get_call_status(call_id)
        
        # Log to database
        try:
            # Store call log in conversation_states or create new table
            # For now, just log
            logger.info(f"Call completed: {call_id}, duration: {duration}s, outcome: {outcome}")
            
            # Handle voicemail case
            if outcome == "voicemail":
                logger.info(f"Call {call_id} went to voicemail")
                # Could trigger WhatsApp follow-up here
            
            # Handle failed call
            if status == "failed" or outcome == "failed":
                logger.warning(f"Call {call_id} failed: {body.get('error', 'unknown')}")
                
        except Exception as e:
            logger.error(f"Error logging call status: {e}")
        
        return {"success": True}
        
    except Exception as e:
        logger.error(f"Error handling call status: {e}")
        return {"success": False, "error": str(e)}


@router.post("/dtmf")
async def handle_dtmf_input(request: Request):
    """
    Handle DTMF (key press) input during call.
    
    Called when caller presses a number during the call.
    """
    try:
        body = await request.json()
        
        caller_id = body.get("caller_id", "")
        call_id = body.get("call_id", "")
        digit = body.get("digit", "")
        
        logger.info(f"DTMF from {caller_id}: digit {digit}")
        
        # Process the choice
        response = voice_agent.process_inbound_choice(caller_id, digit)
        
        return {
            "script": response,
            "action": "speak"
        }
        
    except Exception as e:
        logger.error(f"Error handling DTMF: {e}")
        return {
            "script": "Sorry, an error occurred. Goodbye!",
            "action": "hangup"
        }


@router.post("/transfer")
async def handle_call_transfer(request: Request):
    """
    Handle call transfer to pharmacist.
    
    Called when caller chooses to speak with pharmacist.
    """
    try:
        body = await request.json()
        
        caller_id = body.get("caller_id", "")
        
        # Get pharmacist phone
        pharmacist_phone = config.pharmacist_phone
        
        # Log the transfer request
        logger.info(f"Transfer request from {caller_id} to {pharmacist_phone}")
        
        # Return transfer instruction
        return {
            "action": "transfer",
            "to": pharmacist_phone
        }
        
    except Exception as e:
        logger.error(f"Error handling transfer: {e}")
        return {
            "script": "Sorry, we couldn't transfer your call. Our pharmacist will call you back. Goodbye!",
            "action": "hangup"
        }


@router.get("/health")
async def voice_webhook_health():
    """Health check for voice webhook."""
    return {"status": "active", "service": "voice_webhook"}


@router.post("/test-call")
async def test_voice_call(
    phone_number: str,
    message: str = "This is a test call from Pillora Pharmacy."
):
    """
    Test endpoint to make a voice call.
    
    For testing purposes only.
    """
    try:
        # Create a dummy patient for testing
        patient = {
            "id": "test",
            "name": "Test User",
            "phone": phone_number,
            "annotation": "sir"
        }
        
        result = voice_agent.make_adherence_call(
            patient=patient,
            medicine_name="Test Medicine",
            remaining_count=10
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Error in test call: {e}")
        raise HTTPException(status_code=500, detail=str(e))
