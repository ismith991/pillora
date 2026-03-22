"""
Pillora Supabase Client Service

Database operations for Pillora pharmacy management.
"""

import logging
from datetime import datetime, date, time, timedelta
from typing import Optional, List, Dict, Any
from supabase import create_client
from config import config

logger = logging.getLogger(__name__)


class SupabaseService:
    """Supabase database service for Pillora."""

    def __init__(self):
        """Initialize Supabase client."""
        try:
            self.client = create_client(
                config.supabase_url,
                config.supabase_service_key
            )
            logger.info("Supabase client initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}")
            raise

    # ============================================
    # PATIENT METHODS
    # ============================================
    
    def get_patient_by_whatsapp(self, whatsapp: str) -> Optional[Dict]:
        """Get patient by WhatsApp number."""
        try:
            result = self.client.table("patients").select("*").eq("whatsapp", whatsapp).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting patient by whatsapp: {e}")
            return None

    def get_patient_by_id(self, patient_id: str) -> Optional[Dict]:
        """Get patient by ID."""
        try:
            result = self.client.table("patients").select("*").eq("id", patient_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting patient by id: {e}")
            return None

    def create_patient(self, data: Dict) -> Optional[Dict]:
        """Create new patient."""
        try:
            result = self.client.table("patients").insert(data).execute()
            logger.info(f"Created patient: {data.get('name')}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating patient: {e}")
            return None

    def update_patient(self, patient_id: str, data: Dict) -> Optional[Dict]:
        """Update patient."""
        try:
            result = self.client.table("patients").update(data).eq("id", patient_id).execute()
            logger.info(f"Updated patient: {patient_id}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating patient: {e}")
            return None

    def get_all_patients(self, active_only: bool = True) -> List[Dict]:
        """Get all patients."""
        try:
            query = self.client.table("patients").select("*")
            if active_only:
                query = query.eq("is_active", True)
            result = query.execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting patients: {e}")
            return []

    # ============================================
    # ORDER METHODS
    # ============================================

    def create_order(self, data: Dict) -> Optional[Dict]:
        """Create new order."""
        try:
            result = self.client.table("orders").insert(data).execute()
            logger.info(f"Created order: {data.get('order_number', 'unknown')}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating order: {e}")
            return None

    def get_order_by_id(self, order_id: str) -> Optional[Dict]:
        """Get order by ID."""
        try:
            result = self.client.table("orders").select("*").eq("id", order_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting order: {e}")
            return None

    def update_order_status(self, order_id: str, status: str, extra_data: Dict = None) -> Optional[Dict]:
        """Update order status."""
        try:
            data = {"status": status}
            if extra_data:
                data.update(extra_data)
            
            result = self.client.table("orders").update(data).eq("id", order_id).execute()
            logger.info(f"Updated order {order_id} status to {status}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating order status: {e}")
            return None

    def get_orders_by_patient(self, patient_id: str) -> List[Dict]:
        """Get orders by patient ID."""
        try:
            result = self.client.table("orders").select("*").eq("patient_id", patient_id).order("created_at", desc=True).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting orders by patient: {e}")
            return []

    def get_pending_orders(self) -> List[Dict]:
        """Get all pending orders."""
        try:
            result = self.client.table("orders").select("*").eq("status", "pending").order("created_at").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting pending orders: {e}")
            return []

    def get_orders_by_status(self, status: str) -> List[Dict]:
        """Get orders by status."""
        try:
            result = self.client.table("orders").select("*").eq("status", status).order("created_at", desc=True).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting orders by status: {e}")
            return []

    def add_order_item(self, data: Dict) -> Optional[Dict]:
        """Add item to order."""
        try:
            result = self.client.table("order_items").insert(data).execute()
            logger.info(f"Added order item: {data.get('medicine_id')}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error adding order item: {e}")
            return None

    def get_order_items(self, order_id: str) -> List[Dict]:
        """Get items for an order."""
        try:
            result = self.client.table("order_items").select("*").eq("order_id", order_id).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting order items: {e}")
            return []

    # ============================================
    # MEDICINE METHODS
    # ============================================

    def get_medicine_by_id(self, medicine_id: str) -> Optional[Dict]:
        """Get medicine by ID."""
        try:
            result = self.client.table("medicines").select("*").eq("id", medicine_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting medicine: {e}")
            return None

    def get_medicine_by_name(self, name: str) -> Optional[Dict]:
        """Get medicine by name (partial match)."""
        try:
            result = self.client.table("medicines").select("*").ilike("name", f"%{name}%").execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting medicine by name: {e}")
            return None

    def get_all_medicines(self, active_only: bool = True) -> List[Dict]:
        """Get all medicines."""
        try:
            query = self.client.table("medicines").select("*")
            if active_only:
                query = query.eq("is_active", True)
            result = query.order("name").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting medicines: {e}")
            return []

    def update_stock(self, medicine_id: str, new_stock: int) -> Optional[Dict]:
        """Update medicine stock."""
        try:
            result = self.client.table("medicines").update({"current_stock": new_stock}).eq("id", medicine_id).execute()
            logger.info(f"Updated stock for medicine {medicine_id} to {new_stock}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating stock: {e}")
            return None

    def get_low_stock_medicines(self) -> List[Dict]:
        """Get medicines where current_stock <= reorder_threshold."""
        try:
            medicines = self.get_all_medicines()
            return [m for m in medicines if m.get("current_stock", 0) <= m.get("reorder_threshold", 20)]
        except Exception as e:
            logger.error(f"Error getting low stock medicines: {e}")
            return []

    def search_medicines(self, query: str) -> List[Dict]:
        """Search medicines by name or generic name."""
        try:
            result = self.client.table("medicines").select("*").ilike("name", f"%{query}%").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error searching medicines: {e}")
            return []

    # ============================================
    # ADHERENCE METHODS
    # ============================================

    def create_adherence_log(self, data: Dict) -> Optional[Dict]:
        """Create adherence log."""
        try:
            result = self.client.table("adherence_logs").insert(data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating adherence log: {e}")
            return None

    def update_adherence_log(self, log_id: str, data: Dict) -> Optional[Dict]:
        """Update adherence log."""
        try:
            result = self.client.table("adherence_logs").update(data).eq("id", log_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating adherence log: {e}")
            return None

    def get_todays_reminders(self) -> List[Dict]:
        """Get today's reminders that haven't been sent yet."""
        try:
            today = date.today().isoformat()
            result = self.client.table("adherence_logs").select("*").eq("scheduled_date", today).is_("reminder_sent_at", "null").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting today's reminders: {e}")
            return []

    def get_active_order_items_for_patient(self, patient_id: str) -> List[Dict]:
        """Get active order items for patient (within duration)."""
        try:
            # Get delivered orders for patient
            orders = self.client.table("orders").select("id").eq("patient_id", patient_id).eq("status", "delivered").execute()
            if not orders.data:
                return []
            
            order_ids = [o["id"] for o in orders.data]
            
            # Get order items for these orders
            items = []
            for order_id in order_ids:
                order_items = self.client.table("order_items").select("*").eq("order_id", order_id).execute()
                items.extend(order_items.data if order_items.data else [])
            
            return items
        except Exception as e:
            logger.error(f"Error getting active order items: {e}")
            return []

    # ============================================
    # APPOINTMENT METHODS
    # ============================================

    def create_appointment(self, data: Dict) -> Optional[Dict]:
        """Create new appointment."""
        try:
            result = self.client.table("appointments").insert(data).execute()
            logger.info(f"Created appointment for {data.get('patient_id')}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error creating appointment: {e}")
            return None

    def get_appointment_by_id(self, appt_id: str) -> Optional[Dict]:
        """Get appointment by ID."""
        try:
            result = self.client.table("appointments").select("*").eq("id", appt_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting appointment: {e}")
            return None

    def get_available_slots(self, doctor_id: str, appointment_date: str) -> List[str]:
        """Get available time slots for a doctor on a date."""
        try:
            # Get doctor's availability
            doctor = self.client.table("doctors").select("*").eq("id", doctor_id).execute()
            if not doctor.data:
                return []
            
            doctor = doctor.data[0]
            day_of_week = datetime.strptime(appointment_date, "%Y-%m-%d").strftime("%A").lower()
            
            # Check if doctor is available on this day
            if day_of_week not in doctor.get("available_days", []):
                return []
            
            # Get existing appointments for this day
            existing = self.client.table("appointments").select("scheduled_at").eq("doctor_id", doctor_id).eq("status", "scheduled").execute()
            booked_times = []
            if existing.data:
                for apt in existing.data:
                    apt_time = apt.get("scheduled_at", "")
                    if appointment_date in str(apt_time):
                        booked_times.append(str(apt_time)[11:16])
            
            # Generate available slots
            start = doctor.get("start_time", "09:00")
            end = doctor.get("end_time", "17:00")
            duration = doctor.get("slot_duration_minutes", 30)
            
            slots = []
            current = datetime.strptime(start, "%H:%M")
            end_dt = datetime.strptime(end, "%H:%M")
            
            while current < end_dt:
                slot_str = current.strftime("%H:%M")
                if slot_str not in booked_times:
                    slots.append(slot_str)
                current += timedelta(minutes=duration)
            
            return slots
        except Exception as e:
            logger.error(f"Error getting available slots: {e}")
            return []

    def get_todays_appointments(self) -> List[Dict]:
        """Get today's appointments."""
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            result = self.client.table("appointments").select("*").ilike("scheduled_at", f"{today}%").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting today's appointments: {e}")
            return []

    def update_appointment(self, appt_id: str, data: Dict) -> Optional[Dict]:
        """Update appointment."""
        try:
            result = self.client.table("appointments").update(data).eq("id", appt_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error updating appointment: {e}")
            return None

    def get_appointments_needing_reminder(self) -> List[Dict]:
        """Get appointments in next 1 hour needing reminder."""
        try:
            now = datetime.now()
            one_hour_later = now + timedelta(hours=1)
            
            result = self.client.table("appointments").select("*").eq("reminder_sent", False).eq("status", "scheduled").execute()
            
            if not result.data:
                return []
            
            # Filter to appointments in next hour
            needing_reminder = []
            for apt in result.data:
                scheduled = apt.get("scheduled_at")
                if scheduled:
                    scheduled_dt = datetime.fromisoformat(scheduled.replace("Z", "+00:00"))
                    if now <= scheduled_dt <= one_hour_later:
                        needing_reminder.append(apt)
            
            return needing_reminder
        except Exception as e:
            logger.error(f"Error getting appointments needing reminder: {e}")
            return []

    # ============================================
    # INVENTORY METHODS
    # ============================================

    def log_inventory_change(self, data: Dict) -> Optional[Dict]:
        """Log inventory change."""
        try:
            result = self.client.table("inventory_logs").insert(data).execute()
            logger.info(f"Logged inventory change: {data.get('reason')}")
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error logging inventory change: {e}")
            return None

    def get_inventory_logs(self, medicine_id: str) -> List[Dict]:
        """Get inventory logs for a medicine."""
        try:
            result = self.client.table("inventory_logs").select("*").eq("medicine_id", medicine_id).order("created_at", desc=True).execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting inventory logs: {e}")
            return []

    # ============================================
    # CONVERSATION STATE METHODS
    # ============================================

    def get_conversation_state(self, whatsapp: str) -> Optional[Dict]:
        """Get conversation state."""
        try:
            result = self.client.table("conversation_states").select("*").eq("whatsapp_number", whatsapp).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting conversation state: {e}")
            return None

    def set_conversation_state(self, whatsapp: str, flow: str, step: str, context: Dict = None) -> Optional[Dict]:
        """Set or update conversation state."""
        try:
            existing = self.get_conversation_state(whatsapp)
            
            data = {
                "whatsapp_number": whatsapp,
                "current_flow": flow,
                "current_step": step,
                "context_data": context or {},
                "last_message_at": datetime.now().isoformat()
            }
            
            if existing:
                result = self.client.table("conversation_states").update(data).eq("whatsapp_number", whatsapp).execute()
            else:
                result = self.client.table("conversation_states").insert(data).execute()
            
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error setting conversation state: {e}")
            return None

    def clear_conversation_state(self, whatsapp: str) -> bool:
        """Clear conversation state."""
        try:
            self.client.table("conversation_states").update({
                "current_flow": "idle",
                "current_step": None,
                "context_data": {}
            }).eq("whatsapp_number", whatsapp).execute()
            return True
        except Exception as e:
            logger.error(f"Error clearing conversation state: {e}")
            return False

    # ============================================
    # DOCTOR METHODS
    # ============================================

    def get_doctor_by_id(self, doctor_id: str) -> Optional[Dict]:
        """Get doctor by ID."""
        try:
            result = self.client.table("doctors").select("*").eq("id", doctor_id).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            logger.error(f"Error getting doctor: {e}")
            return None

    def get_all_doctors(self, active_only: bool = True) -> List[Dict]:
        """Get all doctors."""
        try:
            query = self.client.table("doctors").select("*")
            if active_only:
                query = query.eq("is_active", True)
            result = query.order("name").execute()
            return result.data if result.data else []
        except Exception as e:
            logger.error(f"Error getting doctors: {e}")
            return []


# Singleton instance
supabase_service = SupabaseService()
