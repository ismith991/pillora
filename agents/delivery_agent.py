"""
Delivery Agent for Pillora

Handles order delivery and scheduling adherence reminders.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

logger = logging.getLogger(__name__)


class DeliveryAgent:
    """
    Delivery Agent for Pillora Pharmacy.
    
    Handles order delivery and scheduling medication adherence reminders.
    """

    def __init__(self, db, whatsapp):
        """Initialize DeliveryAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "DeliveryAgent"
        self.description = "Handles order delivery and adherence scheduling"
        logger.info("DeliveryAgent initialized")

    def prepare_order(self, order_id: str) -> Dict[str, Any]:
        """
        Prepare an order for delivery.
        
        Steps:
        1. Get order from DB
        2. Update status to 'preparing'
        3. Get patient
        4. Send WhatsApp to patient
        5. Return success
        
        Args:
            order_id: Order ID to prepare
            
        Returns:
            Success status
        """
        try:
            # Step 1: Get order
            order = self.db.get_order_by_id(order_id)
            if not order:
                return {
                    "success": False,
                    "error": "Order not found"
                }
            
            # Step 2: Update status to preparing
            self.db.update_order_status(order_id, "preparing")
            
            # Step 3: Get patient
            patient = self.db.get_patient_by_id(order.get("patient_id"))
            
            # Step 4: Send WhatsApp notification
            if patient:
                language = patient.get("preferred_language", "nepali")
                if language == "nepali":
                    message = f"""🔄 {patient.get('annotation', '')} {patient.get('name', '')}!

Tapai ko order tayar bhaisakyo cha!
Ab delivery ko lagi prepare garirahahe.

Caincha! 🙏
- Pillora Pharmacy"""
                else:
                    message = f"""🔄 Hello {patient.get('annotation', '')} {patient.get('name', '')}!

Your order is being prepared!
We will notify you when it's ready for delivery.

Thank you! 🙏
- Pillora Pharmacy"""
                
                self.whatsapp.send_message(patient.get("whatsapp"), message)
            
            logger.info(f"Order {order_id} marked as preparing")
            
            return {
                "success": True,
                "order_id": order_id,
                "status": "preparing"
            }
            
        except Exception as e:
            logger.error(f"Error preparing order {order_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def mark_out_for_delivery(
        self,
        order_id: str,
        delivery_person: str = None
    ) -> Dict[str, Any]:
        """
        Mark order as out for delivery.
        
        Steps:
        1. Update order status to 'out_for_delivery'
        2. Set out_for_delivery_at timestamp
        3. Save delivery_person name
        4. Send WhatsApp to patient
        5. Return success
        
        Args:
            order_id: Order ID
            delivery_person: Name of delivery person
            
        Returns:
            Success status
        """
        try:
            # Step 1-3: Update order
            extra_data = {
                "out_for_delivery_at": datetime.now().isoformat()
            }
            if delivery_person:
                extra_data["delivery_person"] = delivery_person
            
            self.db.update_order_status(order_id, "out_for_delivery", extra_data)
            
            # Step 4: Get patient and send notification
            order = self.db.get_order_by_id(order_id)
            if order:
                patient = self.db.get_patient_by_id(order.get("patient_id"))
                if patient:
                    self.whatsapp.send_delivery_update(patient, order, "out_for_delivery")
            
            logger.info(f"Order {order_id} marked as out for delivery")
            
            return {
                "success": True,
                "order_id": order_id,
                "status": "out_for_delivery",
                "delivery_person": delivery_person
            }
            
        except Exception as e:
            logger.error(f"Error marking order {order_id} out for delivery: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def mark_delivered(self, order_id: str) -> Dict[str, Any]:
        """
        Mark order as delivered and schedule adherence reminders.
        
        This is the most important method - it:
        1. Updates order status to 'delivered'
        2. Logs inventory deduction
        3. Sends delivery confirmation
        4. Schedules adherence reminders for each medicine
        
        Args:
            order_id: Order ID to mark as delivered
            
        Returns:
            Success status with reminders scheduled count
        """
        try:
            # Step 1-2: Update order status
            self.db.update_order_status(
                order_id,
                "delivered",
                {"delivered_at": datetime.now().isoformat()}
            )
            
            # Step 3: Get order and log inventory
            order = self.db.get_order_by_id(order_id)
            if not order:
                return {
                    "success": False,
                    "error": "Order not found"
                }
            
            order_items = self.db.get_order_items(order_id)
            patient = self.db.get_patient_by_id(order.get("patient_id"))
            
            # Log inventory as fulfilled
            for item in order_items:
                medicine = self.db.get_medicine_by_id(item.get("medicine_id"))
                if medicine:
                    self.db.log_inventory_change({
                        "medicine_id": item["medicine_id"],
                        "change_amount": -item.get("quantity", 0),
                        "previous_stock": medicine.get("current_stock", 0),
                        "new_stock": medicine.get("current_stock", 0),
                        "reason": "order_fulfilled",
                        "order_id": order_id,
                        "performed_by": "DeliveryAgent"
                    })
            
            # Step 4: Send delivery confirmation
            if patient:
                self.whatsapp.send_delivery_update(patient, order, "delivered")
            
            # Step 5: Schedule adherence reminders
            reminders_scheduled = 0
            
            for item in order_items:
                # Get dosage information
                dosage_times = item.get("dosage_times", [])
                duration_days = item.get("duration_days")
                
                if not dosage_times or not duration_days:
                    continue
                
                # Schedule reminders for each day
                tomorrow = date.today() + timedelta(days=1)
                
                for day_offset in range(duration_days):
                    scheduled_date = tomorrow + timedelta(days=day_offset)
                    
                    for time_str in dosage_times:
                        # Parse time (expect HH:MM format)
                        try:
                            scheduled_time = datetime.strptime(time_str, "%H:%M").time()
                        except:
                            # Default to 8 AM if parsing fails
                            scheduled_time = datetime.strptime("08:00", "%H:%M").time()
                        
                        # Create adherence log
                        adherence_data = {
                            "patient_id": order.get("patient_id"),
                            "order_item_id": item["id"],
                            "scheduled_date": scheduled_date.isoformat(),
                            "scheduled_time": time_str,
                            "reminder_sent_at": None,
                            "taken": None,
                            "remaining_count": None,
                            "reorder_requested": False
                        }
                        
                        self.db.create_adherence_log(adherence_data)
                        reminders_scheduled += 1
            
            logger.info(f"Order {order_id} delivered, {reminders_scheduled} reminders scheduled")
            
            return {
                "success": True,
                "order_id": order_id,
                "status": "delivered",
                "reminders_scheduled": reminders_scheduled
            }
            
        except Exception as e:
            logger.error(f"Error marking order {order_id} delivered: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_active_deliveries(self) -> List[Dict]:
        """
        Get all orders currently out for delivery.
        
        Returns:
            List of orders with status 'out_for_delivery'
        """
        try:
            return self.db.get_orders_by_status("out_for_delivery")
        except Exception as e:
            logger.error(f"Error getting active deliveries: {e}")
            return []

    def update_delivery_status(
        self,
        order_id: str,
        status: str,
        delivery_person: str = None
    ) -> Dict[str, Any]:
        """
        Update delivery status with proper workflow.
        
        Args:
            order_id: Order ID
            status: New status (preparing, out_for_delivery, delivered)
            delivery_person: Optional delivery person name
            
        Returns:
            Success status
        """
        if status == "preparing":
            return self.prepare_order(order_id)
        elif status == "out_for_delivery":
            return self.mark_out_for_delivery(order_id, delivery_person)
        elif status == "delivered":
            return self.mark_delivered(order_id)
        else:
            return {
                "success": False,
                "error": f"Unknown status: {status}"
            }
