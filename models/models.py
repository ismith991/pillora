"""
Pillora Database Models

Pydantic models for database tables.
"""

from datetime import datetime, date, time
from typing import Optional, List
from pydantic import BaseModel, Field
import uuid


# ============================================
# Patient Model
# ============================================
class Patient(BaseModel):
    """Patient model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    name: str
    phone: str
    whatsapp: str
    address: Optional[str] = None
    annotation: str
    preferred_language: str = "nepali"
    date_of_birth: Optional[date] = None
    notes: Optional[str] = None
    is_active: bool = True

    @property
    def display_name(self) -> str:
        """Get display name with annotation."""
        return f"{self.annotation} {self.name}"

    class Config:
        from_attributes = True


# ============================================
# Order Models
# ============================================
class OrderItem(BaseModel):
    """Order item model."""
    id: Optional[str] = None
    order_id: str
    medicine_id: str
    quantity: int
    dosage_instructions: str
    dosage_times: Optional[List[str]] = []
    duration_days: Optional[int] = None
    price_per_unit: Optional[float] = None
    total_price: Optional[float] = None

    class Config:
        from_attributes = True


class Order(BaseModel):
    """Order model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    patient_id: str
    status: str = "pending"
    delivery_address: Optional[str] = None
    total_amount: Optional[float] = None
    notes: Optional[str] = None
    verified_at: Optional[datetime] = None
    verified_by: Optional[str] = None
    verification_notes: Optional[str] = None
    out_for_delivery_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    delivery_person: Optional[str] = None
    whatsapp_conversation_id: Optional[str] = None

    class Config:
        from_attributes = True


class OrderWithItems(BaseModel):
    """Order with its items."""
    order: Order
    items: List[OrderItem] = []


# ============================================
# Medicine Model
# ============================================
class Medicine(BaseModel):
    """Medicine model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    name: str
    generic_name: Optional[str] = None
    category: Optional[str] = None
    unit: str
    current_stock: int = 0
    reorder_threshold: int = 20
    reorder_quantity: int = 100
    supplier_name: Optional[str] = None
    supplier_phone: Optional[str] = None
    price_per_unit: Optional[float] = None
    is_active: bool = True

    @property
    def needs_reorder(self) -> bool:
        """Check if medicine needs reorder."""
        return self.current_stock <= self.reorder_threshold

    class Config:
        from_attributes = True


# ============================================
# Appointment Model
# ============================================
class Appointment(BaseModel):
    """Appointment model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    patient_id: str
    doctor_id: str
    scheduled_at: datetime
    duration_minutes: int = 30
    status: str = "scheduled"
    reason: Optional[str] = None
    notes: Optional[str] = None
    reminder_sent: bool = False
    cancelled_reason: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================
# Adherence Log Model
# ============================================
class AdherenceLog(BaseModel):
    """Adherence log model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    patient_id: str
    order_item_id: str
    scheduled_date: date
    scheduled_time: time
    reminder_sent_at: Optional[datetime] = None
    patient_responded_at: Optional[datetime] = None
    taken: Optional[bool] = None
    remaining_count: Optional[int] = None
    patient_response_raw: Optional[str] = None
    reorder_requested: bool = False
    notes: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================
# Inventory Log Model
# ============================================
class InventoryLog(BaseModel):
    """Inventory log model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    medicine_id: str
    change_amount: int
    previous_stock: int
    new_stock: int
    reason: str
    order_id: Optional[str] = None
    performed_by: Optional[str] = None

    class Config:
        from_attributes = True


# ============================================
# Doctor Model
# ============================================
class Doctor(BaseModel):
    """Doctor model matching database schema."""
    id: Optional[str] = None
    created_at: Optional[datetime] = None
    name: str
    specialization: str
    phone: Optional[str] = None
    whatsapp: Optional[str] = None
    available_days: Optional[List[str]] = []
    slot_duration_minutes: int = 30
    start_time: time = "09:00"
    end_time: time = "17:00"
    is_active: bool = True

    class Config:
        from_attributes = True


# ============================================
# Conversation State Model
# ============================================
class ConversationState(BaseModel):
    """Conversation state model matching database schema."""
    id: Optional[str] = None
    updated_at: Optional[datetime] = None
    whatsapp_number: str
    current_flow: Optional[str] = None
    current_step: Optional[str] = None
    context_data: dict = {}
    last_message_at: Optional[datetime] = None

    class Config:
        from_attributes = True
