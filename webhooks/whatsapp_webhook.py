"""
WhatsApp Webhook for Pillora

Receives incoming WhatsApp messages from Twilio and routes to appropriate agents.
"""

import logging
import hashlib
import hmac
from typing import Dict, Any
from fastapi import APIRouter, Request, Form, HTTPException, Header
from twilio.twiml import Response as TwilioResponse

from config import config
from services.supabase_client import supabase_service
from services.whatsapp import whatsapp_service
from agents.order_agent import OrderAgent
from agents.verification_agent import VerificationAgent
from agents.delivery_agent import DeliveryAgent
from agents.adherence_agent import AdherenceAgent
from agents.inventory_agent import InventoryAgent
from agents.appointment_agent import AppointmentAgent

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook", tags=["whatsapp"])

# Initialize agents
order_agent = OrderAgent(supabase_service, whatsapp_service)
verification_agent = VerificationAgent(supabase_service, whatsapp_service)
delivery_agent = DeliveryAgent(supabase_service, whatsapp_service)
adherence_agent = AdherenceAgent(supabase_service, whatsapp_service)
inventory_agent = InventoryAgent(supabase_service, whatsapp_service)
appointment_agent = AppointmentAgent(supabase_service, whatsapp_service)


def validate_twilio_signature(
    url: str,
    form_data: Dict,
    signature: str
) -> bool:
    """
    Validate that the request is from Twilio.
    
    Args:
        url: The webhook URL
        form_data: Form data from request
        signature: X-Twilio-Signature header value
        
    Returns:
        True if valid, False otherwise
    """
    if not signature:
        return False
    
    # Sort form data keys
    sorted_params = sorted(form_data.items())
    param_string = "".join([f"{k}{v}" for k, v in sorted_params])
    
    # Create signature
    signature_data = url + param_string
    expected_signature = hmac.new(
        config.twilio_auth_token.encode(),
        signature_data.encode(),
        hashlib.sha1
    ).digest()
    
    # Compare signatures
    return hmac.compare_digest(
        f"SHA1={expected_signature.hexdigest()}",
        signature
    )


@router.get("/whatsapp")
async def whatsapp_webhook_get():
    """
    Twilio webhook verification endpoint.
    
    Twilio sends GET request to verify the webhook.
    """
    return "Pillora Webhook Active"


@router.post("/whatsapp")
async def whatsapp_webhook_post(
    request: Request,
    From: str = Form(...),
    Body: str = Form(""),
    MessageSid: str = Form(""),
    NumMedia: str = Form("0"),
    x_twilio_signature: str = Header(None, alias="X-Twilio-Signature")
):
    """
    Receive incoming WhatsApp messages from Twilio.
    
    Routes messages to appropriate handler based on sender:
    - Pharmacist: VerificationAgent, InventoryAgent
    - Patient: OrderAgent, AppointmentAgent, AdherenceAgent
    """
    try:
        # Log incoming message
        logger.info(f"Received WhatsApp message from {From}: {Body[:100]}")
        
        # Get full URL for signature validation
        url = str(request.url)
        
        # Get form data for validation
        form_data = {
            "Body": Body,
            "From": From,
            "MessageSid": MessageSid,
            "NumMedia": NumMedia
        }
        
        # Validate Twilio signature (skip in development for testing)
        if config.is_production:
            if not validate_twilio_signature(url, form_data, x_twilio_signature):
                logger.warning(f"Invalid Twilio signature from {From}")
                # Don't reject - still process but log warning
        
        # Determine if sender is pharmacist
        is_pharmacist = From == f"whatsapp:{config.pharmacist_whatsapp}" or From == config.pharmacist_whatsapp
        
        # Route to appropriate handler
        if is_pharmacist:
            response_text = await handle_pharmacist_message(From, Body)
        else:
            response_text = await handle_patient_message(From, Body)
        
        # Return TwiML response
        twiml = TwilioResponse()
        twiml.message(response_text)
        
        return twiml
        
    except Exception as e:
        logger.error(f"Error processing WhatsApp webhook: {e}")
        # Return error message
        twiml = TwilioResponse()
        twiml.message("Sorry, an error occurred. Please try again.")
        return twiml


async def handle_pharmacist_message(
    from_number: str,
    message: str
) -> str:
    """
    Handle messages from the pharmacist.
    
    Commands:
    - APPROVE [order_id]
    - REJECT [order_id] [reason]
    - STATUS
    - STOCK
    - STOCK ADD [medicine_name] [quantity]
    - HELP
    """
    try:
        message_upper = message.upper().strip()
        
        # APPROVE command
        if message_upper.startswith("APPROVE"):
            result = verification_agent.process_pharmacist_response(message)
            return result.get("message", "Order processed.")
        
        # REJECT command
        elif message_upper.startswith("REJECT"):
            result = verification_agent.process_pharmacist_response(message)
            return result.get("message", "Order processed.")
        
        # STATUS command
        elif "STATUS" in message_upper:
            result = verification_agent.process_pharmacist_response(message)
            return result.get("message", "")
        
        # STOCK command
        elif message_upper.startswith("STOCK"):
            # Check for STOCK ADD
            if "ADD" in message_upper:
                # Parse: STOCK ADD [medicine] [quantity]
                parts = message.split()
                if len(parts) >= 4:
                    medicine_name = " ".join(parts[2:-1])
                    try:
                        quantity = int(parts[-1])
                    except:
                        return "Invalid quantity. Use: STOCK ADD [medicine] [quantity]"
                    
                    # Find medicine
                    medicines = supabase_service.get_all_medicines()
                    from utils.helpers import fuzzy_match_medicine
                    medicine = fuzzy_match_medicine(medicine_name, medicines)
                    
                    if medicine:
                        result = inventory_agent.receive_stock(
                            medicine["id"],
                            quantity,
                            supplier="Pharmacist"
                        )
                        if result.get("success"):
                            return f"Stock updated! New total: {result.get('new_stock')}"
                    return "Medicine not found."
                
                return "Use: STOCK ADD [medicine_name] [quantity]"
            
            # STOCK report
            report = inventory_agent.get_inventory_report()
            return report
        
        # DELIVER command (quick delivery update)
        elif message_upper.startswith("DELIVER"):
            parts = message.split()
            if len(parts) >= 2:
                order_id = parts[1]
                result = delivery_agent.mark_delivered(order_id)
                return result.get("message", "Delivery recorded.")
            return "Use: DELIVER [order_id]"
        
        # HELP command
        elif "HELP" in message_upper:
            return """📋 PHARMACIST COMMANDS

• APPROVE [order_id] - Approve order
• REJECT [order_id] [reason] - Reject order
• STATUS - View pending orders
• STOCK - Inventory report
• STOCK ADD [med] [qty] - Add stock
• DELIVER [order_id] - Mark delivered
• HELP - Show this menu

- Pillora"""
        
        # Unknown command
        return """Command not recognized.

Send HELP for available commands.

- Pillora"""
        
    except Exception as e:
        logger.error(f"Error handling pharmacist message: {e}")
        return "An error occurred. Please try again."


async def handle_patient_message(
    from_number: str,
    message: str
) -> str:
    """
    Handle messages from patients.
    
    Routes based on:
    1. Keywords (appointment, order, status)
    2. Conversation state
    3. Default help/welcome
    """
    try:
        message_lower = message.lower().strip()
        
        # Get patient and conversation state
        patient = supabase_service.get_patient_by_whatsapp(from_number)
        conv_state = supabase_service.get_conversation_state(from_number)
        
        # KEYWORD DETECTION
        # Check for appointment keywords
        appointment_keywords = [
            "appointment", "doctor", "appoint", "अपोइन्टमेन्ट", 
            "डाक्टर", "अपोइन्ट"
        ]
        if any(kw in message_lower for kw in appointment_keywords):
            return appointment_agent.start_booking_flow(from_number)
        
        # Check for order keywords
        order_keywords = [
            "order", "medicine", "aushadhi", "chahiyo", 
            "launus", "need", "buy", "किन्नु", "चाहियो"
        ]
        if any(kw in message_lower for kw in order_keywords):
            result = order_agent.process_order(from_number, message)
            
            if result.get("needs_registration"):
                return result.get("message", "Please register first.")
            
            if result.get("success"):
                return f"Order placed! Order ID: #{result.get('order_id', '')[:6]}\nWe will verify shortly."
            
            if result.get("needs_clarification"):
                return result.get("message", "Could not understand order. Please try again.")
            
            if result.get("out_of_stock"):
                return result.get("message", "Medicine out of stock.")
            
            return result.get("message", "Error placing order. Please try again.")
        
        # Check for status keywords
        status_keywords = ["status", "kaha cha", "order status", "स्थिति"]
        if any(kw in message_lower for kw in status_keywords):
            if patient:
                orders = supabase_service.get_orders_by_patient(patient["id"])
                if orders:
                    latest = orders[0]
                    status_msg = f"Your latest order: #{latest.get('id', '')[:6]}\nStatus: {latest.get('status', 'unknown')}"
                    return status_msg
                return "You have no orders yet."
            return "Please register first."
        
        # Check for HELP
        if "help" in message_lower or "सहयोग" in message_lower:
            return get_patient_help_message(patient)
        
        # CONVERSATION STATE ROUTING
        if conv_state and conv_state.get("current_flow") != "idle":
            flow = conv_state.get("current_flow")
            
            if flow == "appointment_booking":
                return appointment_agent.process_booking_response(from_number, message)
            
            elif flow == "adherence_check":
                result = adherence_agent.process_patient_response(from_number, message)
                return result.get("message", "")
            
            elif flow == "reorder_confirm":
                result = adherence_agent.process_patient_response(from_number, message)
                return result.get("message", "")
            
            elif flow == "ordering":
                # Continue order flow
                result = order_agent.process_order(from_number, message)
                if result.get("success"):
                    return f"Order placed! #{result.get('order_id', '')[:6]}"
                return result.get("message", "")
        
        # DEFAULT: Welcome/Help message
        return get_patient_help_message(patient)
        
    except Exception as e:
        logger.error(f"Error handling patient message: {e}")
        return "An error occurred. Please try again."


def get_patient_help_message(patient: Dict = None) -> str:
    """
    Generate bilingual help message for patients.
    
    Args:
        patient: Patient dictionary (optional)
        
    Returns:
        Help message in patient's language
    """
    if patient:
        language = patient.get("preferred_language", "nepali")
        name = patient.get("name", "")
        annotation = patient.get("annotation", "Namaste")
    else:
        language = "nepali"
        name = ""
        annotation = "Namaste"
    
    if language == "nepali":
        return f"""Namaste {annotation} {name}! 🙏

Pillora Pharmacy ma swagat cha!

Options:
💊 Medicine order: 'order [medicine name]'
🏥 Book appointment: 'appointment' or 'doctor'
📦 Order status: 'status'

Tapai lai ke chahiyo?

- Pillora Pharmacy 💊"""
    
    else:
        return f"""Hello {annotation} {name}! 🙏

Welcome to Pillora Pharmacy!

Options:
💊 Order medicine: 'order [medicine name]'
🏥 Book appointment: 'appointment' or 'doctor'
📦 Check status: 'status'

How can we help you?

- Pillora Pharmacy 💊"""
