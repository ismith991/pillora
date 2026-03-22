"""
Order Agent for Pillora

Handles incoming medication orders from patients via WhatsApp.
"""

import logging
import re
from typing import Optional, List, Dict, Any
from difflib import SequenceMatcher
from datetime import datetime

logger = logging.getLogger(__name__)


class OrderAgent:
    """
    Order Agent for Pillora Pharmacy.
    
    Handles incoming medication orders from patients via WhatsApp.
    """

    def __init__(self, db, whatsapp):
        """Initialize OrderAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "OrderAgent"
        self.description = "Handles new medication orders for Pillora pharmacy"
        logger.info("OrderAgent initialized")

    def process_order(self, whatsapp_number: str, message_text: str) -> Dict[str, Any]:
        """
        Process an incoming order from a patient.
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            message_text: Order message from patient
            
        Returns:
            Dictionary with success status and order details
        """
        try:
            # Step 1: Get patient from DB
            patient = self.db.get_patient_by_whatsapp(whatsapp_number)
            
            # Step 2: If patient not found, prompt registration
            if not patient:
                return {
                    "success": False,
                    "needs_registration": True,
                    "message": self.handle_new_patient(whatsapp_number)
                }
            
            # Step 3: Parse the order message
            available_medicines = self.db.get_all_medicines()
            parsed_items = self.parse_order_message(message_text, available_medicines)
            
            if not parsed_items:
                return {
                    "success": False,
                    "needs_clarification": True,
                    "message": self._get_clarification_message(message_text)
                }
            
            # Step 4-5: Validate each medicine exists
            valid_items = []
            unknown_medicines = []
            
            for item in parsed_items:
                medicine = self.db.get_medicine_by_id(item["medicine_id"])
                if medicine:
                    # Check stock
                    if medicine.get("current_stock", 0) >= item["quantity"]:
                        valid_items.append({
                            **item,
                            "medicine": medicine,
                            "price_per_unit": medicine.get("price_per_unit", 0),
                            "total_price": medicine.get("price_per_unit", 0) * item["quantity"]
                        })
                    else:
                        return {
                            "success": False,
                            "out_of_stock": True,
                            "medicine_name": medicine.get("name"),
                            "available_stock": medicine.get("current_stock", 0),
                            "message": f"Sorry, we only have {medicine.get('current_stock', 0)} {medicine.get('unit', 'units')} of {medicine.get('name')} in stock."
                        }
                else:
                    unknown_medicines.append(item["raw_text"])
            
            if unknown_medicines:
                return {
                    "success": False,
                    "unknown_medicines": unknown_medicines,
                    "message": f"We couldn't find: {', '.join(unknown_medicines)}. Please check the names and try again."
                }
            
            # Step 6: Create order record
            total_amount = sum(item["total_price"] for item in valid_items)
            
            order_data = {
                "patient_id": patient["id"],
                "status": "pending",
                "delivery_address": patient.get("address"),
                "total_amount": total_amount,
                "notes": f"Order via WhatsApp: {message_text[:200]}"
            }
            
            order = self.db.create_order(order_data)
            
            if not order:
                return {
                    "success": False,
                    "error": "Failed to create order"
                }
            
            # Step 7: Create order items
            for item in valid_items:
                order_item_data = {
                    "order_id": order["id"],
                    "medicine_id": item["medicine_id"],
                    "medicine_name": item["medicine"]["name"],
                    "quantity": item["quantity"],
                    "dosage_instructions": item.get("dosage", "As directed by doctor"),
                    "price_per_unit": item["price_per_unit"],
                    "total_price": item["total_price"]
                }
                self.db.add_order_item(order_item_data)
                
                # Step 8: Deduct stock tentatively
                medicine = item["medicine"]
                new_stock = medicine.get("current_stock", 0) - item["quantity"]
                self.db.update_stock(item["medicine_id"], new_stock)
                
                # Log inventory change
                self.db.log_inventory_change({
                    "medicine_id": item["medicine_id"],
                    "change_amount": -item["quantity"],
                    "previous_stock": medicine.get("current_stock", 0),
                    "new_stock": new_stock,
                    "reason": "order_pending",
                    "order_id": order["id"],
                    "performed_by": "OrderAgent"
                })
            
            # Step 9: Send order confirmation to patient
            order_items = self.db.get_order_items(order["id"])
            self.whatsapp.send_order_confirmation(patient, order, order_items)
            
            # Step 10: Send verification request to pharmacist
            self.whatsapp.send_pharmacist_verification_request(order, patient, order_items)
            
            # Step 11: Set conversation state to idle
            self.db.set_conversation_state(whatsapp_number, "idle", "order_placed", {"order_id": order["id"]})
            
            logger.info(f"Order {order['id']} created successfully for patient {patient['id']}")
            
            return {
                "success": True,
                "order_id": order["id"],
                "total_amount": total_amount,
                "item_count": len(valid_items)
            }
            
        except Exception as e:
            logger.error(f"Error processing order: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def parse_order_message(self, message: str, available_medicines: List[Dict]) -> List[Dict]:
        """
        Parse natural language order into structured items.
        
        Args:
            message: Raw order message from patient
            available_medicines: List of medicines from database
            
        Returns:
            List of parsed items with medicine_id, quantity, etc.
        """
        parsed = []
        message_lower = message.lower()
        
        # Clean up message
        message_clean = re.sub(r'[^\w\s\d,+-]', ' ', message)
        
        # Try different parsing patterns
        
        # Pattern 1: "medicine x quantity" or "medicine quantity"
        # e.g., "paracetamol 10", "amoxicillin 500mg x20"
        
        # Get medicine names for matching
        medicine_names = []
        for med in available_medicines:
            name_lower = med.get("name", "").lower()
            generic = med.get("generic_name", "").lower() if med.get("generic_name") else ""
            medicine_names.append({
                "id": med["id"],
                "name": med["name"],
                "name_lower": name_lower,
                "generic": generic,
                "unit": med.get("unit", "tablet")
            })
        
        # Split by common delimiters
        segments = re.split(r',|and|&|\n', message_clean)
        
        for segment in segments:
            segment = segment.strip()
            if not segment:
                continue
            
            # Try to find quantity
            quantity = 1  # Default
            quantity_match = re.search(r'(\d+)\s*(?:pcs|pieces|tabs?|caps?|ml|g|mg)?s?', segment, re.IGNORECASE)
            if quantity_match:
                quantity = int(quantity_match.group(1))
            
            # Try to find medicine name
            medicine_name_found = None
            medicine_id_found = None
            best_match_ratio = 0
            
            # Remove quantity from segment for matching
            segment_clean = re.sub(r'\d+\s*(?:pcs|pieces|tabs?|caps?|ml|g|mg)?s?', '', segment).strip()
            
            for med in medicine_names:
                # Check exact match first
                if med["name_lower"] in segment_lower := segment_clean.lower():
                    medicine_name_found = med["name"]
                    medicine_id_found = med["id"]
                    best_match_ratio = 1.0
                    break
                
                # Check generic name
                if med["generic"] and med["generic"] in segment_lower:
                    medicine_name_found = med["name"]
                    medicine_id_found = med["id"]
                    best_match_ratio = 0.9
                    break
                
                # Fuzzy match
                for word in segment_lower.split():
                    if len(word) < 3:
                        continue
                    
                    # Match against name
                    ratio_name = SequenceMatcher(None, word, med["name_lower"]).ratio()
                    if ratio_name > best_match_ratio and ratio_name > 0.6:
                        best_match_ratio = ratio_name
                        medicine_name_found = med["name"]
                        medicine_id_found = med["id"]
                    
                    # Match against generic
                    if med["generic"]:
                        ratio_generic = SequenceMatcher(None, word, med["generic"]).ratio()
                        if ratio_generic > best_match_ratio and ratio_generic > 0.6:
                            best_match_ratio = ratio_generic
                            medicine_name_found = med["name"]
                            medicine_id_found = med["id"]
            
            if medicine_id_found:
                parsed.append({
                    "medicine_id": medicine_id_found,
                    "medicine_name": medicine_name_found,
                    "quantity": quantity,
                    "raw_text": segment.strip()
                })
        
        return parsed

    def handle_new_patient(self, whatsapp_number: str) -> str:
        """
        Return registration prompt for new patient.
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            
        Returns:
            Registration prompt message
        """
        return """Namaste! 🙏 Welcome to Pillora Pharmacy!

You are not registered with us yet. To place an order, we need to register you first.

Please share:
1. Your full name
2. Your address (optional)

We will create your account and you can start ordering medicines right away!

- Pillora Pharmacy 💊"""

    def register_patient(
        self,
        whatsapp_number: str,
        name: str,
        address: str = None,
        preferred_language: str = "nepali"
    ) -> Optional[Dict]:
        """
        Register a new patient.
        
        Args:
            whatsapp_number: Patient's WhatsApp number
            name: Patient's full name
            address: Patient's address (optional)
            preferred_language: Language preference
            
        Returns:
            Created patient record or None
        """
        try:
            # Infer annotation from name
            annotation = self._infer_annotation(name)
            
            # Format phone numbers
            phone = whatsapp_number.replace("whatsapp:+", "+")
            
            patient_data = {
                "name": name,
                "phone": phone,
                "whatsapp": whatsapp_number,
                "address": address,
                "annotation": annotation,
                "preferred_language": preferred_language,
                "is_active": True
            }
            
            patient = self.db.create_patient(patient_data)
            
            if patient:
                logger.info(f"Registered new patient: {name} ({whatsapp_number})")
                
                # Send welcome message
                from utils.message_templates import MessageTemplates
                welcome_msg = MessageTemplates.welcome(name, annotation, preferred_language)
                self.whatsapp.send_message(whatsapp_number, welcome_msg)
            
            return patient
            
        except Exception as e:
            logger.error(f"Error registering patient: {e}")
            return None

    def _infer_annotation(self, name: str) -> str:
        """
        Infer appropriate annotation from name.
        
        Args:
            name: Patient's name
            
        Returns:
            Annotation string (aama, buwa, sir, madam, etc.)
        """
        name_lower = name.lower()
        
        # Check if explicitly mentioned
        if "aama" in name_lower or "amma" in name_lower:
            return "aama"
        if "buwa" in name_lower or "buwa" in name_lower:
            return "buwa"
        if "didi" in name_lower:
            return "didi"
        if "bahini" in name_lower:
            return "bahini"
        if "dai" in name_lower:
            return "dai"
        if "bhai" in name_lower:
            return "bhai"
        
        # Try to infer from common Nepali names
        female_indicators = ["kumari", "rai", "sharma", "joshi", "thapa", "lama", "magar", "gurung"]
        male_indicators = ["kumar", "singh", "prasad", "lal", "raj", "ram", "shyam"]
        
        for indicator in female_indicators:
            if indicator in name_lower:
                return "didi"  # Default to didi for women
        
        for indicator in male_indicators:
            if indicator in name_lower:
                return "sir"  # Default to sir for men
        
        # Default
        return "sir"

    def _get_clarification_message(self, message: str) -> str:
        """
        Return message asking for clarification when order cannot be parsed.
        
        Args:
            message: Original unparseable message
            
        Returns:
            Clarification request message
        """
        return """We couldn't understand your order. 😅

Please format your order like this:
• Medicine name + quantity
• Example: "Paracetamol 10 tablets" or "Metformin 50"

You can also call us to place your order:
📞 [Your Phone Number]

- Pillora Pharmacy"""

    def cancel_order(self, order_id: str, reason: str = None) -> Dict[str, Any]:
        """
        Cancel an order and restore stock.
        
        Args:
            order_id: Order ID to cancel
            reason: Cancellation reason
            
        Returns:
            Success status
        """
        try:
            # Get order
            order = self.db.get_order_by_id(order_id)
            if not order:
                return {"success": False, "error": "Order not found"}
            
            # Get order items
            items = self.db.get_order_items(order_id)
            
            # Restore stock for each item
            for item in items:
                medicine = self.db.get_medicine_by_id(item["medicine_id"])
                if medicine:
                    new_stock = medicine.get("current_stock", 0) + item["quantity"]
                    self.db.update_stock(item["medicine_id"], new_stock)
                    
                    # Log restoration
                    self.db.log_inventory_change({
                        "medicine_id": item["medicine_id"],
                        "change_amount": item["quantity"],
                        "previous_stock": medicine.get("current_stock", 0),
                        "new_stock": new_stock,
                        "reason": "order_cancelled",
                        "order_id": order_id,
                        "performed_by": "OrderAgent"
                    })
            
            # Update order status
            self.db.update_order_status(order_id, "cancelled", {"notes": reason or "Cancelled by customer"})
            
            logger.info(f"Order {order_id} cancelled, stock restored")
            
            return {"success": True}
            
        except Exception as e:
            logger.error(f"Error cancelling order: {e}")
            return {"success": False, "error": str(e)}
