"""
Dashboard Routes for Pillora

FastAPI router for pharmacist web dashboard.
"""

import logging
from typing import Dict, Any, List
from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from datetime import datetime, date, timedelta

from config import config
from services.supabase_client import supabase_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/dashboard", tags=["dashboard"])

# Templates
templates = Jinja2Templates(directory="dashboard/templates")


# ===================
# HTML PAGE ROUTES
# ===================

@router.get("/", response_class=HTMLResponse)
async def dashboard_home(request: Request):
    """Dashboard home page."""
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/orders", response_class=HTMLResponse)
async def orders_page(request: Request):
    """Orders management page."""
    return templates.TemplateResponse("orders.html", {"request": request})


@router.get("/inventory", response_class=HTMLResponse)
async def inventory_page(request: Request):
    """Inventory management page."""
    return templates.TemplateResponse("inventory.html", {"request": request})


@router.get("/patients", response_class=HTMLResponse)
async def patients_page(request: Request):
    """Patients list page."""
    return templates.TemplateResponse("patients.html", {"request": request})


@router.get("/appointments", response_class=HTMLResponse)
async def appointments_page(request: Request):
    """Appointments page."""
    return templates.TemplateResponse("appointments.html", {"request": request})


# ===================
# API ROUTES
# ===================

@router.get("/api/orders")
async def get_orders(status: str = None) -> List[Dict]:
    """Get all orders with patient names."""
    try:
        if status:
            orders = supabase_service.get_orders_by_status(status)
        else:
            orders = supabase_service.select("orders", order_by="created_at")
            orders = list(reversed(orders))
        
        # Add patient names
        for order in orders:
            patient = supabase_service.get_patient_by_id(order.get("patient_id"))
            if patient:
                order["patient_name"] = f"{patient.get('annotation', '')} {patient.get('name', '')}"
                order["patient_phone"] = patient.get("phone", "")
            else:
                order["patient_name"] = "Unknown"
            
            # Get items
            items = supabase_service.get_order_items(order.get("id"))
            order["items"] = items
            order["item_count"] = len(items)
        
        return orders
    except Exception as e:
        logger.error(f"Error getting orders: {e}")
        return []


@router.get("/api/orders/{order_id}")
async def get_order(order_id: str) -> Dict:
    """Get single order with details."""
    try:
        order = supabase_service.get_order_by_id(order_id)
        if not order:
            raise HTTPException(status_code=404, detail="Order not found")
        
        # Get patient
        patient = supabase_service.get_patient_by_id(order.get("patient_id"))
        if patient:
            order["patient"] = patient
        
        # Get items
        items = supabase_service.get_order_items(order_id)
        order["items"] = items
        
        return order
    except Exception as e:
        logger.error(f"Error getting order: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/orders/{order_id}/status")
async def update_order_status(order_id: str, data: Dict) -> Dict:
    """Update order status."""
    try:
        status = data.get("status")
        notes = data.get("notes", "")
        
        extra_data = {}
        if notes:
            extra_data["notes"] = notes
        
        if status == "verified":
            extra_data["verified_at"] = datetime.now().isoformat()
            extra_data["verified_by"] = "Pharmacist"
        
        result = supabase_service.update_order_status(order_id, status, extra_data)
        
        if result:
            return {"success": True, "order_id": order_id, "status": status}
        return {"success": False, "error": "Failed to update"}
    except Exception as e:
        logger.error(f"Error updating order status: {e}")
        return {"success": False, "error": str(e)}


@router.get("/api/inventory")
async def get_inventory() -> List[Dict]:
    """Get all medicines with stock levels."""
    try:
        medicines = supabase_service.get_all_medicines(active_only=False)
        
        for med in medicines:
            stock = med.get("current_stock", 0)
            threshold = med.get("reorder_threshold", 20)
            
            if stock == 0:
                med["status"] = "out"
            elif stock <= threshold:
                med["status"] = "low"
            else:
                med["status"] = "ok"
        
        return medicines
    except Exception as e:
        logger.error(f"Error getting inventory: {e}")
        return []


@router.post("/api/inventory/{medicine_id}/stock")
async def update_stock(medicine_id: str, data: Dict) -> Dict:
    """Update medicine stock."""
    try:
        quantity = data.get("quantity", 0)
        reason = data.get("reason", "manual_add")
        
        medicine = supabase_service.get_medicine_by_id(medicine_id)
        if not medicine:
            raise HTTPException(status_code=404, detail="Medicine not found")
        
        old_stock = medicine.get("current_stock", 0)
        new_stock = old_stock + quantity
        
        if new_stock < 0:
            return {"success": False, "error": "Stock cannot be negative"}
        
        # Update stock
        supabase_service.update_stock(medicine_id, new_stock)
        
        # Log change
        supabase_service.log_inventory_change({
            "medicine_id": medicine_id,
            "change_amount": quantity,
            "previous_stock": old_stock,
            "new_stock": new_stock,
            "reason": reason,
            "performed_by": "Pharmacist"
        })
        
        return {
            "success": True,
            "medicine_name": medicine.get("name"),
            "old_stock": old_stock,
            "new_stock": new_stock
        }
    except Exception as e:
        logger.error(f"Error updating stock: {e}")
        return {"success": False, "error": str(e)}


@router.get("/api/patients")
async def get_patients() -> List[Dict]:
    """Get all patients."""
    try:
        patients = supabase_service.get_all_patients(active_only=False)
        
        for patient in patients:
            # Get order count
            orders = supabase_service.get_orders_by_patient(patient.get("id"))
            patient["order_count"] = len(orders)
            
            # Get active orders
            active_orders = [o for o in orders if o.get("status") in ["pending", "verified", "preparing"]]
            patient["active_orders"] = len(active_orders)
        
        return patients
    except Exception as e:
        logger.error(f"Error getting patients: {e}")
        return []


@router.get("/api/patients/{patient_id}/adherence")
async def get_patient_adherence(patient_id: str) -> Dict:
    """Get patient adherence statistics."""
    try:
        patient = supabase_service.get_patient_by_id(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Get adherence logs
        logs = supabase_service.select("adherence_logs", {"patient_id": patient_id})
        
        # Filter last 30 days
        thirty_days_ago = (date.today() - timedelta(days=30)).isoformat()
        recent_logs = [l for l in logs if l.get("scheduled_date", "") >= thirty_days_ago]
        
        total = len(recent_logs)
        taken = sum(1 for l in recent_logs if l.get("taken") == True)
        missed = sum(1 for l in recent_logs if l.get("taken") == False)
        
        adherence_pct = (taken / total * 100) if total > 0 else 0
        
        return {
            "patient": patient,
            "total_doses": total,
            "taken": taken,
            "missed": missed,
            "adherence_percentage": round(adherence_pct, 1),
            "logs": recent_logs[-30:]  # Last 30 entries
        }
    except Exception as e:
        logger.error(f"Error getting adherence: {e}")
        return {"error": str(e)}


@router.get("/api/appointments")
async def get_appointments(date_filter: str = None) -> List[Dict]:
    """Get appointments."""
    try:
        if date_filter:
            # Filter by date
            appointments = supabase_service.select("appointments")
            appointments = [a for a in appointments if date_filter in str(a.get("scheduled_at", ""))]
        else:
            appointments = supabase_service.select("appointments", order_by="scheduled_at")
        
        # Add patient and doctor names
        for apt in appointments:
            patient = supabase_service.get_patient_by_id(apt.get("patient_id"))
            doctor = supabase_service.get_doctor_by_id(apt.get("doctor_id"))
            
            if patient:
                apt["patient_name"] = f"{patient.get('annotation', '')} {patient.get('name', '')}"
            if doctor:
                apt["doctor_name"] = doctor.get("name", "")
                apt["doctor_specialization"] = doctor.get("specialization", "")
        
        return appointments
    except Exception as e:
        logger.error(f"Error getting appointments: {e}")
        return []


@router.post("/api/appointments")
async def create_appointment(data: Dict) -> Dict:
    """Create new appointment."""
    try:
        appointment = supabase_service.create_appointment(data)
        if appointment:
            return {"success": True, "appointment": appointment}
        return {"success": False, "error": "Failed to create"}
    except Exception as e:
        logger.error(f"Error creating appointment: {e}")
        return {"success": False, "error": str(e)}


@router.put("/api/appointments/{appointment_id}")
async def update_appointment(appointment_id: str, data: Dict) -> Dict:
    """Update appointment."""
    try:
        result = supabase_service.update_appointment(appointment_id, data)
        if result:
            return {"success": True}
        return {"success": False}
    except Exception as e:
        logger.error(f"Error updating appointment: {e}")
        return {"success": False, "error": str(e)}


# ===================
# DASHBOARD STATS
# ===================

@router.get("/api/stats")
async def get_dashboard_stats() -> Dict:
    """Get dashboard statistics."""
    try:
        # Pending orders
        pending_orders = supabase_service.get_pending_orders()
        
        # Low stock
        low_stock = supabase_service.get_low_stock_medicines()
        
        # Today's appointments
        today_appointments = supabase_service.get_todays_appointments()
        
        # Adherence rate (last 7 days)
        logs = supabase_service.select("adherence_logs")
        seven_days_ago = (date.today() - timedelta(days=7)).isoformat()
        recent_logs = [l for l in logs if l.get("scheduled_date", "") >= seven_days_ago]
        
        total = len(recent_logs)
        taken = sum(1 for l in recent_logs if l.get("taken") == True)
        adherence_rate = (taken / total * 100) if total > 0 else 0
        
        return {
            "pending_orders": len(pending_orders),
            "low_stock_count": len(low_stock),
            "today_appointments": len(today_appointments),
            "adherence_rate": round(adherence_rate, 1),
            "total_medicines": len(supabase_service.get_all_medicines()),
            "out_of_stock": sum(1 for m in low_stock if m.get("current_stock", 0) == 0)
        }
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return {"error": str(e)}
