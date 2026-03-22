"""
Pillora Database Seed Script

Seeds the database with initial data for testing and development.
"""

import os
import sys
from datetime import datetime, date, time, timedelta
from supabase import create_client

# Add parent directory to path for config import
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))from config import config


def get_supabase_client():
    """Create Supabase client with service role key for admin access."""
    return create_client(
        config.supabase_url,
        config.supabase_service_key
    )


def seed_doctors(client):
    """Seed doctors table with realistic Nepali doctors."""
    doctors = [
        {
            "name": "Dr. Rajesh Kumar Singh",
            "specialization": "General Physician",
            "phone": "+9779841234567",
            "whatsapp": "whatsapp:+9779841234567",
            "available_days": ["monday", "tuesday", "wednesday", "thursday", "friday"],
            "slot_duration_minutes": 30,
            "start_time": "09:00",
            "end_time": "17:00"
        },
        {
            "name": "Dr. Priya Sharma",
            "specialization": "Cardiologist",
            "phone": "+9779841234568",
            "whatsapp": "whatsapp:+9779841234568",
            "available_days": ["monday", "wednesday", "friday"],
            "slot_duration_minutes": 45,
            "start_time": "10:00",
            "end_time": "16:00"
        },
        {
            "name": "Dr. Binod Kumar Yadav",
            "specialization": "Diabetologist",
            "phone": "+9779841234569",
            "whatsapp": "whatsapp:+9779841234569",
            "available_days": ["tuesday", "thursday", "saturday"],
            "slot_duration_minutes": 30,
            "start_time": "08:00",
            "end_time": "14:00"
        },
        {
            "name": "Dr. Sunita Rai",
            "specialization": "Gynecologist",
            "phone": "+9779841234570",
            "whatsapp": "whatsapp:+9779841234570",
            "available_days": ["monday", "tuesday", "wednesday", "thursday"],
            "slot_duration_minutes": 30,
            "start_time": "09:00",
            "end_time": "15:00"
        },
        {
            "name": "Dr. Amit Kumar Gupta",
            "specialization": "Orthopedic",
            "phone": "+9779841234571",
            "whatsapp": "whatsapp:+9779841234571",
            "available_days": ["monday", "wednesday", "friday"],
            "slot_duration_minutes": 30,
            "start_time": "11:00",
            "end_time": "17:00"
        }
    ]
    
    for doctor in doctors:
        client.table("doctors").insert(doctor).execute()
    
    print(f"✓ Seeded {len(doctors)} doctors")


def seed_medicines(client):
    """Seed medicines table with common Nepalese medications."""
    medicines = [
        # Antibiotics
        {"name": "Amoxicillin 500mg", "generic_name": "Amoxicillin", "category": "antibiotic", "unit": "tablet", "current_stock": 500, "reorder_threshold": 100, "reorder_quantity": 500, "price_per_unit": 2.50},
        {"name": "Azithromycin 250mg", "generic_name": "Azithromycin", "category": "antibiotic", "unit": "tablet", "current_stock": 300, "reorder_threshold": 50, "reorder_quantity": 300, "price_per_unit": 8.00},
        {"name": "Ciprofloxacin 500mg", "generic_name": "Ciprofloxacin", "category": "antibiotic", "unit": "tablet", "current_stock": 250, "reorder_threshold": 50, "reorder_quantity": 250, "price_per_unit": 6.00},
        
        # Painkillers
        {"name": "Paracetamol 500mg", "generic_name": "Paracetamol", "category": "painkiller", "unit": "tablet", "current_stock": 1000, "reorder_threshold": 200, "reorder_quantity": 1000, "price_per_unit": 1.00},
        {"name": "Ibuprofen 400mg", "generic_name": "Ibuprofen", "category": "painkiller", "unit": "tablet", "current_stock": 400, "reorder_threshold": 100, "reorder_quantity": 500, "price_per_unit": 2.00},
        {"name": "Aspirin 75mg", "generic_name": "Aspirin", "category": "painkiller", "unit": "tablet", "current_stock": 200, "reorder_threshold": 50, "reorder_quantity": 200, "price_per_unit": 1.50},
        
        # Diabetes
        {"name": "Metformin 500mg", "generic_name": "Metformin", "category": "diabetes", "unit": "tablet", "current_stock": 600, "reorder_threshold": 100, "reorder_quantity": 500, "price_per_unit": 3.00},
        {"name": "Glimepride 2mg", "generic_name": "Glimepride", "category": "diabetes", "unit": "tablet", "current_stock": 150, "reorder_threshold": 30, "reorder_quantity": 150, "price_per_unit": 5.50},
        {"name": "Januvia 50mg", "generic_name": "Sitagliptin", "category": "diabetes", "unit": "tablet", "current_stock": 50, "reorder_threshold": 20, "reorder_quantity": 50, "price_per_unit": 25.00},
        
        # BP / Cardiac
        {"name": "Amlodipine 5mg", "generic_name": "Amlodipine", "category": "blood pressure", "unit": "tablet", "current_stock": 400, "reorder_threshold": 80, "reorder_quantity": 400, "price_per_unit": 3.50},
        {"name": "Losartan 50mg", "generic_name": "Losartan", "category": "blood pressure", "unit": "tablet", "current_stock": 350, "reorder_threshold": 70, "reorder_quantity": 350, "price_per_unit": 4.00},
        {"name": "Atenolol 50mg", "generic_name": "Atenolol", "category": "blood pressure", "unit": "tablet", "current_stock": 200, "reorder_threshold": 40, "reorder_quantity": 200, "price_per_unit": 3.00},
        {"name": "Ecosprin 75mg", "generic_name": "Aspirin", "category": "cardiac", "unit": "tablet", "current_stock": 500, "reorder_threshold": 100, "reorder_quantity": 500, "price_per_unit": 2.00},
        
        # Vitamins
        {"name": "Becosules Capsules", "generic_name": "Vitamin B Complex", "category": "vitamin", "unit": "capsule", "current_stock": 300, "reorder_threshold": 60, "reorder_quantity": 300, "price_per_unit": 3.00},
        {"name": "Vitamin D3 60k", "generic_name": "Cholecalciferol", "category": "vitamin", "unit": "piece", "current_stock": 100, "reorder_threshold": 20, "reorder_quantity": 100, "price_per_unit": 45.00},
        {"name": "Shelcal 500mg", "generic_name": "Calcium", "category": "vitamin", "unit": "tablet", "current_stock": 400, "reorder_threshold": 80, "reorder_quantity": 400, "price_per_unit": 2.50},
        {"name": "Zincovit Tablets", "generic_name": "Multivitamin", "category": "vitamin", "unit": "tablet", "current_stock": 350, "reorder_threshold": 70, "reorder_quantity": 350, "price_per_unit": 4.00},
        
        # Allergy
        {"name": "Cetirizine 10mg", "generic_name": "Cetirizine", "category": "allergy", "unit": "tablet", "current_stock": 600, "reorder_threshold": 100, "reorder_quantity": 600, "price_per_unit": 1.50},
        {"name": "Montelukast 10mg", "generic_name": "Montelukast", "category": "allergy", "unit": "tablet", "current_stock": 200, "reorder_threshold": 40, "reorder_quantity": 200, "price_per_unit": 18.00},
        
        # Digestion
        {"name": "Omeprazole 20mg", "generic_name": "Omeprazole", "category": "digestion", "unit": "capsule", "current_stock": 400, "reorder_threshold": 80, "reorder_quantity": 400, "price_per_unit": 3.00},
        {"name": "Domperidone 10mg", "generic_name": "Domperidone", "category": "digestion", "unit": "tablet", "current_stock": 300, "reorder_threshold": 60, "reorder_quantity": 300, "price_per_unit": 2.00},
        
        # Skin
        {"name": "Clindamycin Gel", "generic_name": "Clindamycin", "category": "skin", "unit": "piece", "current_stock": 50, "reorder_threshold": 15, "reorder_quantity": 50, "price_per_unit": 85.00},
        {"name": "Mometasone Cream", "generic_name": "Mometasone", "category": "skin", "unit": "piece", "current_stock": 40, "reorder_threshold": 10, "reorder_quantity": 40, "price_per_unit": 120.00},
        
        # Other common
        {"name": "ORS Powder", "generic_name": "Oral Rehydration Salt", "category": "other", "unit": "piece", "current_stock": 200, "reorder_threshold": 50, "reorder_quantity": 200, "price_per_unit": 25.00},
        {"name": "Betadine Solution", "generic_name": "Povidone Iodine", "category": "other", "unit": "ml", "current_stock": 100, "reorder_threshold": 25, "reorder_quantity": 100, "price_per_unit": 45.00},
    ]
    
    for medicine in medicines:
        client.table("medicines").insert(medicine).execute()
    
    print(f"✓ Seeded {len(medicines)} medicines")


def seed_patients(client):
    """Seed patients table with realistic Nepali patients."""
    patients = [
        {"name": "Ram Prasad Shrestha", "phone": "+9779841012345", "whatsapp": "whatsapp:+9779841012345", "address": "Thamel, Kathmandu", "annotation": "buwa", "preferred_language": "nepali", "date_of_birth": "1975-03-15", "notes": "Diabetic patient"},
        {"name": "Sita Devi Sharma", "phone": "+9779841012346", "whatsapp": "whatsapp:+9779841012346", "address": "Lazimpat, Kathmandu", "annotation": "aama", "preferred_language": "nepali", "date_of_birth": "1960-07-22", "notes": "BP and cardiac patient"},
        {"name": "Hari Kumar Singh", "phone": "+9779841012347", "whatsapp": "whatsapp:+9779841012347", "address": "Baneshwor, Kathmandu", "annotation": "sir", "preferred_language": "english", "date_of_birth": "1980-11-05", "notes": "Regular customer"},
        {"name": "Gita Kumari Rai", "phone": "+9779841012348", "whatsapp": "whatsapp:+9779841012348", "address": "Koteshwor, Kathmandu", "annotation": "didi", "preferred_language": "nepali", "date_of_birth": "1992-05-18", "notes": "Young professional"},
        {"name": "Mohan Kumar Gupta", "phone": "+9779841012349", "whatsapp": "whatsapp:+9779841012349", "address": "Kalanki, Kathmandu", "annotation": "bhai", "preferred_language": "nepali", "date_of_birth": "1988-09-12"},
        {"name": "Laxmi Devi Joshi", "phone": "+9779841012350", "whatsapp": "whatsapp:+9779841012350", "address": "Patan, Lalitpur", "annotation": "aama", "preferred_language": "nepali", "date_of_birth": "1955-02-28", "notes": "Senior citizen"},
        {"name": "Anil Kumar Yadav", "phone": "+9779841012351", "whatsapp": "whatsapp:+9779841012351", "address": "Kirtipur, Kathmandu", "annotation": "sir", "preferred_language": "nepali", "date_of_birth": "1978-12-03"},
        {"name": "Sunita Kumari Mahajan", "phone": "+9779841012352", "whatsapp": "whatsapp:+9779841012352", "address": "Maharajgunj, Kathmandu", "annotation": "madam", "preferred_language": "english", "date_of_birth": "1985-06-20"},
        {"name": "Rabin Kumar Shahi", "phone": "+9779841012353", "whatsapp": "whatsapp:+9779841012353", "address": "Chabahil, Kathmandu", "annotation": "bahini", "preferred_language": "nepali", "date_of_birth": "1998-01-10"},
        {"name": "Kamala Devi Oli", "phone": "+9779841012354", "whatsapp": "whatsapp:+9779841012354", "address": "Sankhamul, Kathmandu", "annotation": "dai", "preferred_language": "nepali", "date_of_birth": "1972-08-25", "notes": "Regular BP medication"}
    ]
    
    for patient in patients:
        client.table("patients").insert(patient).execute()
    
    print(f"✓ Seeded {len(patients)} patients")


def seed_orders(client):
    """Seed orders and order_items with sample data."""
    # First get patient and medicine IDs
    patients = client.table("patients").select("id").execute().data
    medicines = client.table("medicines").select("id", "name", "price_per_unit").execute().data
    doctors = client.table("doctors").select("id").execute().data
    
    if not patients or not medicines:
        print("⚠ Skipping orders - no patients or medicines found")
        return
    
    # Create 5 sample orders
    orders_data = [
        {
            "patient_id": patients[0]["id"],
            "status": "delivered",
            "delivery_address": "Thamel, Kathmandu",
            "total_amount": 450.00,
            "notes": "Regular diabetic medicines",
            "verified_at": datetime.now() - timedelta(hours=2),
            "verified_by": "Pharmacist",
            "delivered_at": datetime.now() - timedelta(hours=1)
        },
        {
            "patient_id": patients[1]["id"],
            "status": "out_for_delivery",
            "delivery_address": "Lazimpat, Kathmandu",
            "total_amount": 680.00,
            "notes": "BP and cardiac medicines",
            "verified_at": datetime.now() - timedelta(hours=1),
            "verified_by": "Pharmacist",
            "out_for_delivery_at": datetime.now() - timedelta(minutes=30)
        },
        {
            "patient_id": patients[2]["id"],
            "status": "verified",
            "delivery_address": "Baneshwor, Kathmandu",
            "total_amount": 250.00,
            "notes": "Painkiller and vitamins",
            "verified_at": datetime.now() - timedelta(minutes=30),
            "verified_by": "Pharmacist"
        },
        {
            "patient_id": patients[3]["id"],
            "status": "pending",
            "delivery_address": "Koteshwor, Kathmandu",
            "total_amount": 320.00,
            "notes": "First order"
        },
        {
            "patient_id": patients[4]["id"],
            "status": "preparing",
            "delivery_address": "Kalanki, Kathmandu",
            "total_amount": 890.00,
            "notes": "Multiple medicines",
            "verified_at": datetime.now(),
            "verified_by": "Pharmacist"
        }
    ]
    
    order_ids = []
    for order_data in orders_data:
        result = client.table("orders").insert(order_data).execute()
        order_ids.append(result.data[0]["id"])
    
    # Add order items
    order_items_data = [
        # Order 1 - Delivered
        {"order_id": order_ids[0], "medicine_id": medicines[6]["id"], "quantity": 2, "dosage_instructions": "Take 1 tablet twice daily after meals", "dosage_times": ["08:00", "20:00"], "duration_days": 30, "price_per_unit": medicines[6]["price_per_unit"], "total_price": 180.00},
        {"order_id": order_ids[0], "medicine_id": medicines[9]["id"], "quantity": 1, "dosage_instructions": "Take 1 tablet daily in morning", "dosage_times": ["08:00"], "duration_days": 30, "price_per_unit": medicines[9]["price_per_unit"], "total_price": 210.00},
        
        # Order 2 - Out for delivery
        {"order_id": order_ids[1], "medicine_id": medicines[9]["id"], "quantity": 2, "dosage_instructions": "Take 1 tablet daily", "dosage_times": ["09:00"], "duration_days": 60, "price_per_unit": medicines[9]["price_per_unit"], "total_price": 420.00},
        {"order_id": order_ids[1], "medicine_id": medicines[12]["id"], "quantity": 2, "dosage_instructions": "Take 1 tablet daily", "dosage_times": ["21:00"], "duration_days": 60, "price_per_unit": medicines[12]["price_per_unit"], "total_price": 140.00},
        
        # Order 3 - Verified
        {"order_id": order_ids[2], "medicine_id": medicines[3]["id"], "quantity": 3, "dosage_instructions": "Take 1 tablet when needed for pain", "dosage_times": [], "duration_days": 10, "price_per_unit": medicines[3]["price_per_unit"], "total_price": 90.00},
        {"order_id": order_ids[2], "medicine_id": medicines[13]["id"], "quantity": 2, "dosage_instructions": "Take 1 capsule daily", "dosage_times": ["10:00"], "duration_days": 30, "price_per_unit": medicines[13]["price_per_unit"], "total_price": 120.00},
        
        # Order 4 - Pending
        {"order_id": order_ids[3], "medicine_id": medicines[4]["id"], "quantity": 1, "dosage_instructions": "Take 1 tablet twice daily after food", "dosage_times": ["12:00", "20:00"], "duration_days": 5, "price_per_unit": medicines[4]["price_per_unit"], "total_price": 40.00},
        {"order_id": order_ids[3], "medicine_id": medicines[16]["id"], "quantity": 1, "dosage_instructions": "Take at night", "dosage_times": ["21:00"], "duration_days": 5, "price_per_unit": medicines[16]["price_per_unit"], "total_price": 22.50},
        
        # Order 5 - Preparing
        {"order_id": order_ids[4], "medicine_id": medicines[7]["id"], "quantity": 2, "dosage_instructions": "Take 1 tablet twice daily", "dosage_times": ["08:00", "20:00"], "duration_days": 60, "price_per_unit": medicines[7]["price_per_unit"], "total_price": 330.00},
        {"order_id": order_ids[4], "medicine_id": medicines[8]["id"], "quantity": 1, "dosage_instructions": "Take 1 tablet daily before breakfast", "dosage_times": ["07:00"], "duration_days": 30, "price_per_unit": medicines[8]["price_per_unit"], "total_price": 375.00},
    ]
    
    for item in order_items_data:
        client.table("order_items").insert(item).execute()
    
    print(f"✓ Seeded {len(orders_data)} orders with items")


def seed_conversation_states(client):
    """Seed conversation states for WhatsApp flows."""
    patients = client.table("patients").select("whatsapp").execute().data
    
    conversation_states = [
        {
            "whatsapp_number": patients[0]["whatsapp"],
            "current_flow": "idle",
            "current_step": "welcome",
            "context_data": {"last_order_date": "2026-03-10"}
        },
        {
            "whatsapp_number": patients[1]["whatsapp"],
            "current_flow": "adherence_check",
            "current_step": "daily_check",
            "context_data": {"medicine": "Amlodipine 5mg", "last_dose": "09:00"}
        },
        {
            "whatsapp_number": patients[2]["whatsapp"],
            "current_flow": "ordering",
            "current_step": "confirm_order",
            "context_data": {"cart_total": 250}
        }
    ]
    
    for state in conversation_states:
        client.table("conversation_states").insert(state).execute()
    
    print(f"✓ Seeded {len(conversation_states)} conversation states")


def main():
    """Main seed function."""
    print("🌱 Starting Pillora database seed...")
    
    try:
        client = get_supabase_client()
        
        # Check if data already exists
        existing = client.table("patients").select("id", count="exact").execute()
        if existing.count and existing.count > 0:
            response = input("⚠ Database already has data. Continue seeding? (yes/no): ")
            if response.lower() != "yes":
                print("❌ Seeding cancelled")
                return
        
        seed_doctors(client)
        seed_medicines(client)
        seed_patients(client)
        seed_orders(client)
        seed_conversation_states(client)
        
        print("\n✅ Database seeding completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
