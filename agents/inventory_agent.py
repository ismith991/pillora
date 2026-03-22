"""
Inventory Agent for Pillora

Handles medicine inventory management and low stock alerts.
"""

import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

logger = logging.getLogger(__name__)


class InventoryAgent:
    """
    Inventory Agent for Pillora Pharmacy.
    
    Manages medicine stock levels, alerts, and reordering.
    """

    def __init__(self, db, whatsapp):
        """Initialize InventoryAgent with database and WhatsApp services."""
        self.db = db
        self.whatsapp = whatsapp
        self.name = "InventoryAgent"
        self.description = "Handles inventory management and low stock alerts"
        logger.info("InventoryAgent initialized")

    def check_and_alert_low_stock(self) -> Dict[str, Any]:
        """
        Check for low stock medicines and alert pharmacist.
        
        Called by scheduler every 6 hours.
        
        Returns:
            Low stock count and medicine names
        """
        try:
            # Get all low stock medicines
            low_stock_medicines = self.db.get_low_stock_medicines()
            
            if not low_stock_medicines:
                return {
                    "low_stock_count": 0,
                    "medicines": []
                }
            
            # Send alert to pharmacist
            self.whatsapp.send_low_stock_alert_to_pharmacist(low_stock_medicines)
            
            # Log the alert
            medicine_names = [m.get("name") for m in low_stock_medicines]
            
            logger.info(f"Low stock alert sent: {len(low_stock_medicines)} medicines")
            
            return {
                "low_stock_count": len(low_stock_medicines),
                "medicines": medicine_names
            }
            
        except Exception as e:
            logger.error(f"Error checking low stock: {e}")
            return {
                "low_stock_count": 0,
                "medicines": [],
                "error": str(e)
            }

    def update_stock_after_order(self, order_id: str) -> Dict[str, Any]:
        """
        Update stock after order delivery.
        
        Called when order is delivered.
        
        Args:
            order_id: Delivered order ID
            
        Returns:
            Updated medicines and any low stock items
        """
        try:
            # Get order items
            order_items = self.db.get_order_items(order_id)
            
            if not order_items:
                return {
                    "updated": [],
                    "low_stock": []
                }
            
            updated_medicines = []
            low_stock_after = []
            
            for item in order_items:
                medicine_id = item.get("medicine_id")
                quantity = item.get("quantity", 0)
                
                # Get current medicine
                medicine = self.db.get_medicine_by_id(medicine_id)
                if not medicine:
                    continue
                
                old_stock = medicine.get("current_stock", 0)
                new_stock = old_stock - quantity
                
                # Update stock
                self.db.update_stock(medicine_id, new_stock)
                
                # Log inventory change
                self.db.log_inventory_change({
                    "medicine_id": medicine_id,
                    "change_amount": -quantity,
                    "previous_stock": old_stock,
                    "new_stock": new_stock,
                    "reason": "order_fulfilled",
                    "order_id": order_id,
                    "performed_by": "InventoryAgent"
                })
                
                updated_medicines.append(medicine.get("name"))
                
                # Check if now below threshold
                if new_stock <= medicine.get("reorder_threshold", 20):
                    low_stock_after.append(medicine.get("name"))
            
            # If any medicine is now low, trigger immediate alert
            if low_stock_after:
                low_stock_objs = [
                    m for m in self.db.get_all_medicines()
                    if m.get("name") in low_stock_after
                ]
                self.whatsapp.send_low_stock_alert_to_pharmacist(low_stock_objs)
            
            logger.info(f"Stock updated for order {order_id}: {len(updated_medicines)} medicines")
            
            return {
                "updated": updated_medicines,
                "low_stock": low_stock_after
            }
            
        except Exception as e:
            logger.error(f"Error updating stock after order: {e}")
            return {
                "updated": [],
                "low_stock": [],
                "error": str(e)
            }

    def receive_stock(
        self,
        medicine_id: str,
        quantity: int,
        supplier: str = None
    ) -> Dict[str, Any]:
        """
        Record received stock.
        
        Called when pharmacy receives new stock from supplier.
        
        Args:
            medicine_id: Medicine ID
            quantity: Quantity received
            supplier: Supplier name (optional)
            
        Returns:
            Success status with new stock level
        """
        try:
            # Get medicine
            medicine = self.db.get_medicine_by_id(medicine_id)
            if not medicine:
                return {
                    "success": False,
                    "error": "Medicine not found"
                }
            
            old_stock = medicine.get("current_stock", 0)
            new_stock = old_stock + quantity
            
            # Update stock
            self.db.update_stock(medicine_id, new_stock)
            
            # Log inventory change
            self.db.log_inventory_change({
                "medicine_id": medicine_id,
                "change_amount": quantity,
                "previous_stock": old_stock,
                "new_stock": new_stock,
                "reason": "reorder_received",
                "performed_by": supplier or "Pharmacist"
            })
            
            # Send confirmation to pharmacist
            message = f"""✅ Stock Updated

Medicine: {medicine.get('name')}
Previous: {old_stock}
Added: {quantity}
New Total: {new_stock}

- Pillora System"""
            
            self.whatsapp.send_message(
                self.whatsapp.pharmacist_number,
                message
            )
            
            logger.info(f"Stock received for {medicine.get('name')}: +{quantity}")
            
            return {
                "success": True,
                "medicine_name": medicine.get("name"),
                "new_stock": new_stock
            }
            
        except Exception as e:
            logger.error(f"Error receiving stock: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_inventory_report(self) -> str:
        """
        Get formatted inventory report.
        
        Returns:
            Formatted inventory report string
        """
        try:
            medicines = self.db.get_all_medicines(active_only=False)
            
            if not medicines:
                return "No medicines in inventory."
            
            # Sort by category then name
            medicines.sort(key=lambda x: (x.get("category", ""), x.get("name", "")))
            
            report = "📦 INVENTORY REPORT\n"
            report += "━━━━━━━━━━━━━━━━━━━━\n\n"
            
            current_category = None
            for med in medicines:
                category = med.get("category", "Other")
                
                if category != current_category:
                    current_category = category
                    report += f"\n📂 {category.upper()}\n"
                
                name = med.get("name", "Unknown")
                stock = med.get("current_stock", 0)
                threshold = med.get("reorder_threshold", 20)
                unit = med.get("unit", "tablet")
                
                # Status indicator
                if stock == 0:
                    indicator = "🚨"
                elif stock <= threshold:
                    indicator = "⚠️"
                else:
                    indicator = "✅"
                
                report += f"{indicator} {name}\n"
                report += f"   Stock: {stock} {unit} | Reorder at: {threshold}\n"
            
            # Summary
            total = len(medicines)
            low_stock = sum(1 for m in medicines if m.get("current_stock", 0) <= m.get("reorder_threshold", 20))
            out_of_stock = sum(1 for m in medicines if m.get("current_stock", 0) == 0)
            
            report += "\n━━━━━━━━━━━━━━━━━━━━\n"
            report += f"📊 Summary: {total} medicines\n"
            report += f"   ✅ In Stock: {total - low_stock}\n"
            report += f"   ⚠️ Low Stock: {low_stock}\n"
            report += f"   🚨 Out of Stock: {out_of_stock}"
            
            return report
            
        except Exception as e:
            logger.error(f"Error generating inventory report: {e}")
            return f"Error generating report: {str(e)}"

    def suggest_reorder(self, medicine_id: str) -> Dict[str, Any]:
        """
        Suggest reorder quantity for a medicine.
        
        Based on average daily consumption from last 30 days.
        
        Args:
            medicine_id: Medicine ID
            
        Returns:
            Suggested quantity and reasoning
        """
        try:
            # Get medicine
            medicine = self.db.get_medicine_by_id(medicine_id)
            if not medicine:
                return {
                    "suggested_quantity": 0,
                    "reasoning": "Medicine not found"
                }
            
            # Get inventory logs from last 30 days
            logs = self.db.get_inventory_logs(medicine_id)
            
            thirty_days_ago = (date.today() - timedelta(days=30)).isoformat()
            recent_logs = [
                log for log in logs
                if log.get("created_at", "") >= thirty_days_ago
                and log.get("reason") in ["order_fulfilled", "order_pending"]
            ]
            
            # Calculate average daily consumption
            if recent_logs:
                total_consumed = sum(
                    abs(log.get("change_amount", 0))
                    for log in recent_logs
                    if log.get("change_amount", 0) < 0
                )
                
                days = min(30, len(recent_logs))
                avg_daily = total_consumed / days if days > 0 else 0
                
                # Calculate suggested quantity
                current_stock = medicine.get("current_stock", 0)
                reorder_qty = medicine.get("reorder_quantity", 100)
                
                # Suggest enough for 30 days or reorder quantity, whichever is higher
                suggested = max(int(avg_daily * 30), reorder_qty)
                
                reasoning = (
                    f"Average daily consumption: {avg_daily:.1f} {medicine.get('unit', 'units')}/day\n"
                    f"Current stock: {current_stock} {medicine.get('unit', 'units')}\n"
                    f"Based on consumption, suggested reorder: {suggested} {medicine.get('unit', 'units')}"
                )
            else:
                # No recent data - use default reorder quantity
                suggested = medicine.get("reorder_quantity", 100)
                reasoning = (
                    f"No recent consumption data available.\n"
                    f"Using default reorder quantity: {suggested} {medicine.get('unit', 'units')}"
                )
            
            return {
                "suggested_quantity": suggested,
                "medicine_name": medicine.get("name"),
                "reasoning": reasoning,
                "current_stock": medicine.get("current_stock", 0),
                "reorder_threshold": medicine.get("reorder_threshold", 20)
            }
            
        except Exception as e:
            logger.error(f"Error suggesting reorder: {e}")
            return {
                "suggested_quantity": 0,
                "reasoning": f"Error: {str(e)}"
            }

    def get_low_stock_list(self) -> List[Dict]:
        """Get list of low stock medicines with details."""
        try:
            return self.db.get_low_stock_medicines()
        except Exception as e:
            logger.error(f"Error getting low stock list: {e}")
            return []

    def add_manual_stock(
        self,
        medicine_id: str,
        quantity: int,
        reason: str,
        performed_by: str = "Pharmacist"
    ) -> Dict[str, Any]:
        """
        Manually add or remove stock.
        
        Args:
            medicine_id: Medicine ID
            quantity: Positive = add, Negative = remove
            reason: Reason for change
            performed_by: Who performed the action
            
        Returns:
            Success status
        """
        try:
            medicine = self.db.get_medicine_by_id(medicine_id)
            if not medicine:
                return {"success": False, "error": "Medicine not found"}
            
            old_stock = medicine.get("current_stock", 0)
            new_stock = old_stock + quantity
            
            if new_stock < 0:
                return {"success": False, "error": "Cannot reduce below zero"}
            
            self.db.update_stock(medicine_id, new_stock)
            
            self.db.log_inventory_change({
                "medicine_id": medicine_id,
                "change_amount": quantity,
                "previous_stock": old_stock,
                "new_stock": new_stock,
                "reason": reason,
                "performed_by": performed_by
            })
            
            return {
                "success": True,
                "medicine_name": medicine.get("name"),
                "previous_stock": old_stock,
                "new_stock": new_stock
            }
            
        except Exception as e:
            logger.error(f"Error adding manual stock: {e}")
            return {"success": False, "error": str(e)}
