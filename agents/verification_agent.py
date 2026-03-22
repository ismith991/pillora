"""
Verification Agent for Pillora

Handles pharmacist's approve/reject responses for orders.
"""

import logging
import re
from typing import Dict, Any, Optional, List
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class VerificationAgent:
    """
    Verification Agent for Pillora Pharmacy.
    
    Handles the pharmacist's approve/reject responses for orders.
    """

    def __init__(self, db, whatsapp):
        """Initialize VerificationAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "VerificationAgent"
        self.description = "Handles pharmacist verification of orders"
        logger.info("VerificationAgent initialized")

    def process_pharmacist_response(self, message: str) -> Dict[str, Any]:
        """
        Process pharmacist's WhatsApp response.
        
        Parses messages for:
        - "APPROVE [order_id]" → approve the order
        - "REJECT [order_id] [reason]" → reject with reason
        - "STATUS" → send summary of pending orders
        
        Args:
            message: Pharmacist's response message
            
        Returns:
            Parsed action details
        """
        message_upper = message.upper().strip()
        
        # Check for APPROVE
        approve_match = re.search(r'APPROVE\s+([A-Z0-9-]+)', message_upper)
        if approve_match:
            order_id = approve_match.group(1)
            return self.approve_order(order_id)
        
        # Check for REJECT
        reject_match = re.search(r'REJECT\s+([A-Z0-9-]+)\s*(.*)', message_upper)
        if reject_match:
            order_id = reject_match.group(1)
            reason = reject_match.group(2).strip() if reject_match.group(2) else "Order could not be processed"
            return self.reject_order(order_id, reason)
        
        # Check for STATUS
        if "STATUS" in message_upper:
            summary = self.get_pending_summary()
            return {
                "action": "status",
                "message": summary
            }
        
        # Check for LIST
        if "LIST" in message_upper or "PENDING" in message_upper:
            summary = self.get_pending_summary()
            return {
                "action": "list",
                "message": summary
            }
        
        # Check for details of specific order
        details_match = re.search(r'DETAILS\s+([A-Z0-9-]+)', message_upper)
        if details_match:
            order_id = details_match.group(1)
            order = self.db.get_order_by_id(order_id)
            if order:
                details = self._get_order_details(order)
                return {
                    "action": "details",
                    "order_id": order_id,
                    "message": details
                }
            return {
                "action": "error",
                "message": f"Order {order_id} not found"
            }
        
        # Unknown command
        return {
            "action": "unknown",
            "message": """Unknown command. Use:
• APPROVE [order_id] - Approve an order
• REJECT [order_id] [reason] - Reject an order
• STATUS - See pending orders
• DETAILS [order_id] - See order details"""
        }

    def approve_order(self, order_id: str) -> Dict[str, Any]:
        """
        Approve an order.
        
        Steps:
        1. Get order from DB
        2. Update order status to 'verified'
        3. Set verified_at to now()
        4. Get patient from DB
        5. Get order items
        6. Send approval WhatsApp to patient
        7. Trigger DeliveryAgent (if available)
        
        Args:
            order_id: Order ID to approve
            
        Returns:
            Success status
        """
        try:
            # Step 1: Get order
            order = self.db.get_order_by_id(order_id)
            if not order:
                return {
                    "success": False,
                    "action": "approved",
                    "message": f"Order {order_id} not found"
                }
            
            if order.get("status") != "pending":
                return {
                    "success": False,
                    "action": "approved",
                    "message": f"Order {order_id} is not pending (current: {order.get('status')})"
                }
            
            # Step 2-3: Update order status
            self.db.update_order_status(
                order_id,
                "verified",
                {
                    "verified_at": datetime.now().isoformat(),
                    "verified_by": "Pharmacist"
                }
            )
            
            # Step 4: Get patient
            patient = self.db.get_patient_by_id(order.get("patient_id"))
            if not patient:
                return {
                    "success": False,
                    "error": "Patient not found"
                }
            
            # Step 5: Get order items
            order_items = self.db.get_order_items(order_id)
            
            # Step 6: Send approval to patient
            self.whatsapp.send_verification_result_to_patient(
                patient=patient,
                order=order,
                approved=True
            )
            
            logger.info(f"Order {order_id} approved by pharmacist")
            
            # Step 7: Trigger delivery agent if available
            try:
                from pillora.agents.delivery_agent import DeliveryAgent
                delivery_agent = DeliveryAgent(self.db, self.whatsapp)
                delivery_agent.prepare_order(order_id)
            except ImportError:
                logger.warning("DeliveryAgent not available")
            
            return {
                "success": True,
                "action": "approved",
                "order_id": order_id,
                "patient_name": patient.get("name"),
                "total_amount": order.get("total_amount"),
                "message": f"✅ Order {order_id} APPROVED!\nPatient: {patient.get('name')}\nAmount: Rs. {order.get('total_amount', 0):.2f}\n\nPatient has been notified."
            }
            
        except Exception as e:
            logger.error(f"Error approving order {order_id}: {e}")
            return {
                "success": False,
                "action": "approved",
                "error": str(e)
            }

    def reject_order(self, order_id: str, reason: str) -> Dict[str, Any]:
        """
        Reject an order.
        
        Steps:
        1. Get order from DB
        2. Update order status to 'rejected'
        3. Restore stock for all order items
        4. Log inventory restoration
        5. Get patient
        6. Send rejection WhatsApp to patient
        
        Args:
            order_id: Order ID to reject
            reason: Rejection reason
            
        Returns:
            Success status
        """
        try:
            # Step 1: Get order
            order = self.db.get_order_by_id(order_id)
            if not order:
                return {
                    "success": False,
                    "action": "rejected",
                    "message": f"Order {order_id} not found"
                }
            
            # Step 2: Update order status
            self.db.update_order_status(
                order_id,
                "rejected",
                {
                    "verification_notes": reason,
                    "verified_at": datetime.now().isoformat(),
                    "verified_by": "Pharmacist"
                }
            )
            
            # Step 3: Restore stock for each item
            order_items = self.db.get_order_items(order_id)
            
            for item in order_items:
                medicine = self.db.get_medicine_by_id(item.get("medicine_id"))
                if medicine:
                    # Restore stock
                    current_stock = medicine.get("current_stock", 0)
                    restored_stock = current_stock + item.get("quantity", 0)
                    self.db.update_stock(item["medicine_id"], restored_stock)
                    
                    # Step 4: Log inventory restoration
                    self.db.log_inventory_change({
                        "medicine_id": item["medicine_id"],
                        "change_amount": item.get("quantity", 0),
                        "previous_stock": current_stock,
                        "new_stock": restored_stock,
                        "reason": "order_rejected",
                        "order_id": order_id,
                        "performed_by": "Pharmacist"
                    })
            
            # Step 5: Get patient
            patient = self.db.get_patient_by_id(order.get("patient_id"))
            
            # Step 6: Send rejection to patient
            if patient:
                self.whatsapp.send_verification_result_to_patient(
                    patient=patient,
                    order=order,
                    approved=False,
                    reason=reason
                )
            
            logger.info(f"Order {order_id} rejected by pharmacist, stock restored")
            
            return {
                "success": True,
                "action": "rejected",
                "order_id": order_id,
                "reason": reason,
                "message": f"❌ Order {order_id} REJECTED!\nReason: {reason}\n\nStock has been restored. Patient has been notified."
            }
            
        except Exception as e:
            logger.error(f"Error rejecting order {order_id}: {e}")
            return {
                "success": False,
                "action": "rejected",
                "error": str(e)
            }

    def get_pending_summary(self) -> str:
        """
        Get summary of all pending orders.
        
        Returns:
            Formatted string of pending orders
        """
        try:
            pending_orders = self.db.get_pending_orders()
            
            if not pending_orders:
                return "✅ No pending orders!"
            
            summary = f"📋 PENDING ORDERS ({len(pending_orders)})\n"
            summary += "━━━━━━━━━━━━━━━━━━━━\n\n"
            
            for i, order in enumerate(pending_orders, 1):
                order_id_short = order.get("id", "")[-6:]
                created_at = order.get("created_at", "")
                
                # Try to format time
                try:
                    dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                    time_ago = self._time_ago(dt)
                except:
                    time_ago = "Unknown"
                
                # Get patient
                patient = self.db.get_patient_by_id(order.get("patient_id"))
                patient_name = patient.get("name", "Unknown") if patient else "Unknown"
                
                # Get items count
                items = self.db.get_order_items(order.get("id"))
                item_count = len(items)
                
                total = order.get("total_amount", 0)
                
                summary += f"{i}. Order #{order_id_short}\n"
                summary += f"   Patient: {patient_name}\n"
                summary += f"   Items: {item_count} | Rs. {total:.2f}\n"
                summary += f"   Pending: {time_ago}\n\n"
            
            summary += "━━━━━━━━━━━━━━━━━━━━\n"
            summary += "Commands:\n"
            summary += "• APPROVE [order_id]\n"
            summary += "• REJECT [order_id] [reason]\n"
            summary += "• DETAILS [order_id]"
            
            return summary
            
        except Exception as e:
            logger.error(f"Error getting pending summary: {e}")
            return f"Error getting pending orders: {str(e)}"

    def handle_unverified_timeout(self) -> None:
        """
        Handle orders pending verification for too long.
        
        Called by scheduler every 30 minutes.
        Finds orders pending > 30 minutes and sends reminder to pharmacist.
        """
        try:
            pending_orders = self.db.get_pending_orders()
            
            if not pending_orders:
                return
            
            # Find orders pending > 30 minutes
            now = datetime.now()
            overdue_orders = []
            
            for order in pending_orders:
                created_at = order.get("created_at", "")
                if created_at:
                    try:
                        dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                        if (now - dt).total_seconds() > 1800:  # 30 minutes
                            overdue_orders.append({
                                "order": order,
                                "minutes_pending": int((now - dt).total_seconds() / 60)
                            })
                    except:
                        pass
            
            if overdue_orders:
                # Send reminder to pharmacist
                oldest = min(overdue_orders, key=lambda x: x["minutes_pending"])
                oldest_time = oldest["minutes_pending"]
                
                message = f"""⚠️ Pillora Alert: {len(overdue_orders)} orders waiting for verification!

Oldest: {oldest_time} minutes ago
Order #{oldest['order'].get('id', '')[:6]}

Reply STATUS to see all pending orders.

- Pillora System"""
                
                self.whatsapp.send_message(
                    self.whatsapp.pharmacist_number,
                    message
                )
                
                logger.info(f"Sent reminder: {len(overdue_orders)} orders pending > 30 minutes")
            
        except Exception as e:
            logger.error(f"Error in handle_unverified_timeout: {e}")

    def _get_order_details(self, order: Dict) -> str:
        """
        Get detailed information about an order.
        
        Args:
            order: Order dictionary
            
        Returns:
            Formatted order details
        """
        try:
            order_id_short = order.get("id", "")[-6:]
            
            # Get patient
            patient = self.db.get_patient_by_id(order.get("patient_id"))
            patient_name = patient.get("name", "Unknown") if patient else "Unknown"
            patient_phone = patient.get("phone", "Unknown") if patient else "Unknown"
            
            # Get items
            items = self.db.get_order_items(order.get("id"))
            
            details = f"""📦 Order #{order_id_short}

Patient: {patient_name}
Phone: {patient_phone}
Status: {order.get('status', 'unknown')}
Total: Rs. {order.get('total_amount', 0):.2f}

Medicines:"""
            
            for item in items:
                details += f"\n• {item.get('medicine_name', 'Unknown')}"
                details += f" x{item.get('quantity', 0)}"
                details += f" - Rs. {item.get('total_price', 0):.2f}"
            
            return details
            
        except Exception as e:
            logger.error(f"Error getting order details: {e}")
            return f"Error: {str(e)}"

    def _time_ago(self, dt: datetime) -> str:
        """
        Format datetime as "time ago" string.
        
        Args:
            dt: datetime object
            
        Returns:
            Human-readable time ago string
        """
        now = datetime.now()
        diff = now - dt
        
        minutes = int(diff.total_seconds() / 60)
        
        if minutes < 1:
            return "just now"
        elif minutes < 60:
            return f"{minutes} min"
        elif minutes < 1440:
            return f"{minutes // 60} hr {minutes % 60} min"
        else:
            return f"{minutes // 1440} days"
