-- Pillora Database Schema
-- Migration: 001_initial_schema.sql
-- Created: March 2026

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ============================================
-- TABLE 1: patients
-- ============================================
CREATE TABLE IF NOT EXISTS patients (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    name TEXT NOT NULL,
    phone TEXT NOT NULL UNIQUE,
    whatsapp TEXT NOT NULL UNIQUE,
    address TEXT,
    annotation TEXT NOT NULL CHECK (annotation IN ('aama', 'buwa', 'sir', 'madam', 'didi', 'dai', 'bhai', 'bahini')),
    preferred_language TEXT NOT NULL DEFAULT 'nepali' CHECK (preferred_language IN ('nepali', 'english')),
    date_of_birth DATE,
    notes TEXT,
    is_active BOOLEAN DEFAULT true
);

-- ============================================
-- TABLE 2: doctors
-- ============================================
CREATE TABLE IF NOT EXISTS doctors (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    phone TEXT,
    whatsapp TEXT,
    available_days TEXT[] DEFAULT ARRAY['monday', 'wednesday', 'friday']::TEXT[],
    slot_duration_minutes INTEGER DEFAULT 30,
    start_time TIME DEFAULT '09:00',
    end_time TIME DEFAULT '17:00',
    is_active BOOLEAN DEFAULT true
);

-- ============================================
-- TABLE 3: medicines
-- ============================================
CREATE TABLE IF NOT EXISTS medicines (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    name TEXT NOT NULL,
    generic_name TEXT,
    category TEXT CHECK (category IN ('antibiotic', 'painkiller', 'vitamin', 'cardiac', 'diabetes', 'blood pressure', 'allergy', 'digestion', 'skin', 'other')),
    unit TEXT NOT NULL CHECK (unit IN ('tablet', 'capsule', 'ml', 'mg', 'bottle', 'strip', 'piece')),
    current_stock INTEGER NOT NULL DEFAULT 0,
    reorder_threshold INTEGER NOT NULL DEFAULT 20,
    reorder_quantity INTEGER NOT NULL DEFAULT 100,
    supplier_name TEXT,
    supplier_phone TEXT,
    price_per_unit DECIMAL(10,2),
    is_active BOOLEAN DEFAULT true
);

-- ============================================
-- TABLE 4: orders
-- ============================================
CREATE TABLE IF NOT EXISTS orders (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    patient_id UUID NOT NULL REFERENCES patients(id),
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'verified', 'rejected', 'preparing', 'out_for_delivery', 'delivered', 'cancelled')),
    delivery_address TEXT,
    total_amount DECIMAL(10,2),
    notes TEXT,
    verified_at TIMESTAMPTZ,
    verified_by TEXT,
    verification_notes TEXT,
    out_for_delivery_at TIMESTAMPTZ,
    delivered_at TIMESTAMPTZ,
    delivery_person TEXT,
    whatsapp_conversation_id TEXT
);

-- ============================================
-- TABLE 5: order_items
-- ============================================
CREATE TABLE IF NOT EXISTS order_items (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    order_id UUID NOT NULL REFERENCES orders(id),
    medicine_id UUID NOT NULL REFERENCES medicines(id),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    dosage_instructions TEXT NOT NULL,
    dosage_times TEXT[] DEFAULT ARRAY[]::TEXT[],
    duration_days INTEGER,
    price_per_unit DECIMAL(10,2),
    total_price DECIMAL(10,2)
);

-- ============================================
-- TABLE 6: adherence_logs
-- ============================================
CREATE TABLE IF NOT EXISTS adherence_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    patient_id UUID NOT NULL REFERENCES patients(id),
    order_item_id UUID NOT NULL REFERENCES order_items(id),
    scheduled_date DATE NOT NULL,
    scheduled_time TIME NOT NULL,
    reminder_sent_at TIMESTAMPTZ,
    patient_responded_at TIMESTAMPTZ,
    taken BOOLEAN,
    remaining_count INTEGER,
    patient_response_raw TEXT,
    reorder_requested BOOLEAN DEFAULT false,
    notes TEXT
);

-- ============================================
-- TABLE 7: appointments
-- ============================================
CREATE TABLE IF NOT EXISTS appointments (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    patient_id UUID NOT NULL REFERENCES patients(id),
    doctor_id UUID NOT NULL REFERENCES doctors(id),
    scheduled_at TIMESTAMPTZ NOT NULL,
    duration_minutes INTEGER DEFAULT 30,
    status TEXT DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'confirmed', 'completed', 'cancelled', 'no_show')),
    reason TEXT,
    notes TEXT,
    reminder_sent BOOLEAN DEFAULT false,
    cancelled_reason TEXT
);

-- ============================================
-- TABLE 8: inventory_logs
-- ============================================
CREATE TABLE IF NOT EXISTS inventory_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    medicine_id UUID NOT NULL REFERENCES medicines(id),
    change_amount INTEGER NOT NULL,
    previous_stock INTEGER NOT NULL,
    new_stock INTEGER NOT NULL,
    reason TEXT NOT NULL CHECK (reason IN ('order_fulfilled', 'manual_add', 'manual_remove', 'reorder_received', 'expired', 'damaged')),
    order_id UUID REFERENCES orders(id),
    performed_by TEXT
);

-- ============================================
-- TABLE 9: conversation_states
-- ============================================
CREATE TABLE IF NOT EXISTS conversation_states (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    whatsapp_number TEXT NOT NULL UNIQUE,
    current_flow TEXT CHECK (current_flow IN ('idle', 'ordering', 'appointment_booking', 'adherence_check', 'reorder_confirm')),
    current_step TEXT,
    context_data JSONB DEFAULT '{}',
    last_message_at TIMESTAMPTZ
);

-- ============================================
-- INDEXES
-- ============================================
CREATE INDEX IF NOT EXISTS idx_patients_phone ON patients(phone);
CREATE INDEX IF NOT EXISTS idx_patients_whatsapp ON patients(whatsapp);
CREATE INDEX IF NOT EXISTS idx_orders_patient ON orders(patient_id);
CREATE INDEX IF NOT EXISTS idx_orders_status ON orders(status);
CREATE INDEX IF NOT EXISTS idx_orders_created ON orders(created_at);
CREATE INDEX IF NOT EXISTS idx_order_items_order ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_adherence_patient ON adherence_logs(patient_id);
CREATE INDEX IF NOT EXISTS idx_adherence_date ON adherence_logs(scheduled_date);
CREATE INDEX IF NOT EXISTS idx_appointments_patient ON appointments(patient_id);
CREATE INDEX IF NOT EXISTS idx_appointments_scheduled ON appointments(scheduled_at);
CREATE INDEX IF NOT EXISTS idx_conversation_whatsapp ON conversation_states(whatsapp_number);

-- ============================================
-- ROW LEVEL SECURITY
-- ============================================

-- Enable RLS on all tables
ALTER TABLE patients ENABLE ROW LEVEL SECURITY;
ALTER TABLE doctors ENABLE ROW LEVEL SECURITY;
ALTER TABLE medicines ENABLE ROW LEVEL SECURITY;
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;
ALTER TABLE order_items ENABLE ROW LEVEL SECURITY;
ALTER TABLE adherence_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE appointments ENABLE ROW LEVEL SECURITY;
ALTER TABLE inventory_logs ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversation_states ENABLE ROW LEVEL SECURITY;

-- ============================================
-- RLS POLICIES
-- ============================================

-- Patients: service role full access, anon read only
CREATE POLICY "service_role_full_access_patients" ON patients
    FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "anon_read_patients" ON patients
    FOR SELECT USING (true);

-- Doctors: service role full access, anon read only
CREATE POLICY "service_role_full_access_doctors" ON doctors
    FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "anon_read_doctors" ON doctors
    FOR SELECT USING (true);

-- Medicines: service role full access, anon read only
CREATE POLICY "service_role_full_access_medicines" ON medicines
    FOR ALL USING (true) WITH CHECK (true);

CREATE POLICY "anon_read_medicines" ON medicines
    FOR SELECT USING (true);

-- Orders: service role full access
CREATE POLICY "service_role_full_access_orders" ON orders
    FOR ALL USING (true) WITH CHECK (true);

-- Order items: service role full access
CREATE POLICY "service_role_full_access_order_items" ON order_items
    FOR ALL USING (true) WITH CHECK (true);

-- Adherence logs: service role full access
CREATE POLICY "service_role_full_access_adherence_logs" ON adherence_logs
    FOR ALL USING (true) WITH CHECK (true);

-- Appointments: service role full access
CREATE POLICY "service_role_full_access_appointments" ON appointments
    FOR ALL USING (true) WITH CHECK (true);

-- Inventory logs: service role full access
CREATE POLICY "service_role_full_access_inventory_logs" ON inventory_logs
    FOR ALL USING (true) WITH CHECK (true);

-- Conversation states: service role full access
CREATE POLICY "service_role_full_access_conversation_states" ON conversation_states
    FOR ALL USING (true) WITH CHECK (true);

-- ============================================
-- FUNCTION: Update updated_at timestamp
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger for conversation_states
CREATE TRIGGER update_conversation_states_updated
    BEFORE UPDATE ON conversation_states
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();
