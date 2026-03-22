"""
Message Templates for Pillora

Bilingual (Nepali & English) message templates for all pharmacy communications.
"""

from typing import List, Dict, Optional
from datetime import datetime


class MessageTemplates:
    """Static message templates for Pillora WhatsApp communications."""

    # ============================================
    # ORDER CONFIRMATION
    # ============================================
    
    @staticmethod
    def order_received(
        patient_name: str,
        annotation: str,
        order_id: str,
        items: List[Dict],
        language: str = "nepali"
    ) -> str:
        """Order received confirmation message."""
        
        # Build items list
        items_text = ""
        for item in items:
            medicine = item.get("medicine_name", item.get("medicine", "Medicine"))
            qty = item.get("quantity", 0)
            dosage = item.get("dosage_instructions", "")
            items_text += f"\n• {medicine} x{qty} - {dosage}"
        
        if language == "nepali":
            return f"""Namaste {annotation} {patient_name}! 🙏

Tapai ko order hami lai prapta bhayo!
Order ID: #{order_id}

Aushadhi haru:
{items_text}

Hamro pharmacist le verify garnu bhayepachi 
confirm garnechhau.

Dhanyabad! 🙏
- Pillora Pharmacy"""
        
        else:
            return f"""Hello {annotation} {patient_name}! 🙏

Your order has been received!
Order ID: #{order_id}

Medicines ordered:
{items_text}

We will confirm once our pharmacist verifies your order.

Thank you! 🙏
- Pillora Pharmacy"""

    # ============================================
    # PHARMACIST VERIFICATION REQUEST
    # ============================================
    
    @staticmethod
    def pharmacist_verification(
        patient_name: str,
        phone: str,
        order_id: str,
        items: List[Dict],
        total: float
    ) -> str:
        """Verification request to pharmacist (always English)."""
        
        items_text = ""
        for item in items:
            medicine = item.get("medicine", "Unknown")
            qty = item.get("quantity", 0)
            dosage = item.get("dosage", "")
            price = item.get("total", 0)
            items_text += f"\n• {medicine} x{qty}"
            items_text += f"\n  Dosage: {dosage}"
            items_text += f"\n  Price: Rs. {price:.2f}"
        
        return f"""🔔 NEW ORDER VERIFICATION

Order ID: #{order_id}
Patient: {patient_name}
Phone: {phone}

Medicines:
{items_text}

Total Amount: Rs. {total:.2f}

━━━━━━━━━━━━━━━━━━━━
To process this order:
• Reply: APPROVE {order_id}
• Reply: REJECT {order_id} [reason]

- Pillora Pharmacy"""

    # ============================================
    # ORDER APPROVED
    # ============================================
    
    @staticmethod
    def order_approved(
        patient_name: str,
        annotation: str,
        order_id: str,
        language: str = "nepali",
        phone: str = None
    ) -> str:
        """Order approved confirmation."""
        
        phone_display = phone or "[Your Phone Number]"
        
        if language == "nepali":
            return f"""✅ {annotation} {patient_name}!

Tapai ko order #{order_id} approved bhayo!

Aushadhi tayar cha. Tapai lai pathauna sakchhau ya 
hami bata linu aauchna.

Khadyakosh bata order garna:
📞 {phone_display}

Dhanyabad! 🙏
- Pillora Pharmacy"""
        
        else:
            return f"""✅ Hello {annotation} {patient_name}!

Your order #{order_id} has been APPROVED!

Your medicines are ready. You can pick them up 
from the pharmacy or request delivery.

To order again:
📞 {phone_display}

Thank you! 🙏
- Pillora Pharmacy"""

    # ============================================
    # ORDER REJECTED
    # ============================================
    
    @staticmethod
    def order_rejected(
        patient_name: str,
        annotation: str,
        reason: str,
        language: str = "nepali",
        phone: str = None
    ) -> str:
        """Order rejected notification."""
        
        phone_display = phone or "[Your Phone Number]"
        
        if language == "nepali":
            return f"""❌ {annotation} {patient_name}!

Maaf garnus, tapai ko order reject bhayo.

Karan: {reason}

Kripya pharmacist sanga contact garnuhos.
📞 {phone_display}

Dhanyabad!
- Pillora Pharmacy"""
        
        else:
            return f"""❌ Hello {annotation} {patient_name}!

Sorry, your order has been REJECTED.

Reason: {reason}

Please contact the pharmacist for more information.
📞 {phone_display}

Thank you!
- Pillora Pharmacy"""

    # ============================================
    # OUT FOR DELIVERY
    # ============================================
    
    @staticmethod
    def out_for_delivery(
        patient_name: str,
        annotation: str,
        order_id: str,
        language: str = "nepali"
    ) -> str:
        """Order out for delivery notification."""
        
        if language == "nepali":
            return f"""🚚 {annotation} {patient_name}!

Tapai ko order #{order_id} delivery ma 
pathaiyeko cha!

Darasal ma aushadhi transport ma cha.
Soon tapai sanga contact garnechhau.

- Pillora Pharmacy"""
        
        else:
            return f"""🚚 Hello {annotation} {patient_name}!

Your order #{order_id} is OUT FOR DELIVERY!

Your medicines are on the way.
We will contact you soon for delivery.

- Pillora Pharmacy"""

    # ============================================
    # DELIVERED
    # ============================================
    
    @staticmethod
    def delivered(
        patient_name: str,
        annotation: str,
        order_id: str,
        language: str = "nepali"
    ) -> str:
        """Order delivered confirmation."""
        
        if language == "nepali":
            return f"""✅ {annotation} {patient_name}!

Tapai ko order #{order_id} delivered bhayo!

Aushadhi safai cha? Kuna pani problem bhaye 
kripya taadhari garnuhos.

Pillora lai trust garnu bhagwan ko dhanyabad!
🙏
- Pillora Pharmacy"""
        
        else:
            return f"""✅ Hello {annotation} {patient_name}!

Your order #{order_id} has been DELIVERED!

We hope you are satisfied with your medicines.
Please let us know if you have any concerns.

Thank you for choosing Pillora! 🙏
- Pillora Pharmacy"""

    # ============================================
    # ADHERENCE REMINDER
    # ============================================
    
    @staticmethod
    def adherence_reminder(
        patient_name: str,
        annotation: str,
        medicine_name: str,
        dosage: str,
        time_of_day: str = "morning",
        remaining_count: int = None,
        language: str = "nepali"
    ) -> str:
        """Daily medication reminder."""
        
        # Time mapping
        time_nepali = {
            "morning": "bihanako",
            "afternoon": "dopaharko",
            "evening": "sayankal ko",
            "night": "raatiko"
        }
        
        time_english = {
            "morning": "morning",
            "afternoon": "afternoon",
            "evening": "evening",
            "night": "night"
        }
        
        nepali_time = time_nepali.get(time_of_day, "bihanako")
        english_time = time_english.get(time_of_day, "morning")
        
        remaining_text = ""
        if remaining_count is not None:
            if language == "nepali":
                remaining_text = f"\nKati g特许ta baki cha? Number pathaunu hola."
            else:
                remaining_text = f"\nHow many tablets are remaining? Please reply with a number."
        
        if language == "nepali":
            return f"""💊 Namaste {annotation} {patient_name}!

Tapai ko {nepali_time} {medicine_name} 
khanu bhayo?

{remaining_text}

(Reorder ko lagi R type garnuhos)

- Pillora Pharmacy 💊"""
        
        else:
            return f"""💊 Hello {annotation} {patient_name}!

Have you taken your {english_time} {medicine_name}?

Dosage: {dosage}
{remaining_text}

(Type R to request a reorder)

- Pillora Pharmacy 💊"""

    # ============================================
    # REORDER PROMPT
    # ============================================
    
    @staticmethod
    def reorder_prompt(
        patient_name: str,
        annotation: str,
        medicine_name: str,
        remaining: int,
        language: str = "nepali"
    ) -> str:
        """Prompt patient to reorder medicine."""
        
        if language == "nepali":
            return f"""🔄 {annotation} {patient_name}!

Tapai ko {medicine_name} ma 
khojeko {remaining} g特许ta baki cha.

Kya tapai le feri order garnu hunchha?
(Yes/No)

- Pillora Pharmacy"""
        
        else:
            return f"""🔄 Hello {annotation} {patient_name}!

You have {remaining} tablets of {medicine_name} remaining.

Would you like to reorder?
(Yes/No)

- Pillora Pharmacy"""

    # ============================================
    # APPOINTMENT CONFIRMED
    # ============================================
    
    @staticmethod
    def appointment_confirmed(
        patient_name: str,
        annotation: str,
        doctor_name: str,
        datetime_str: str,
        language: str = "nepali"
    ) -> str:
        """Appointment confirmation."""
        
        if language == "nepali":
            return f"""📅 {annotation} {patient_name}!

Tapai ko appointment confirm bhayo!

Doctor: {doctor_name}
Samay: {datetime_str}

Kripya samay ma aauchnos.
See you soon! 🙏

- Pillora Pharmacy"""
        
        else:
            return f"""📅 Hello {annotation} {patient_name}!

Your appointment has been CONFIRMED!

Doctor: {doctor_name}
Date & Time: {datetime_str}

Please arrive on time.
See you soon! 🙏

- Pillora Pharmacy"""

    # ============================================
    # APPOINTMENT REMINDER
    # ============================================
    
    @staticmethod
    def appointment_reminder(
        patient_name: str,
        annotation: str,
        doctor_name: str,
        datetime_str: str,
        language: str = "nepali"
    ) -> str:
        """Appointment reminder (1 hour before)."""
        
        if language == "nepali":
            return f"""⏰ {annotation} {patient_name}!

Tapai ko appointment herna 1 ghanta baki cha!

Doctor: {doctor_name}
Samay: {datetime_str}

Kripya time ma aauchnos!

- Pillora Pharmacy"""
        
        else:
            return f"""⏰ Hello {annotation} {patient_name}!

Your appointment is in 1 hour!

Doctor: {doctor_name}
Time: {datetime_str}

Please arrive on time!

- Pillora Pharmacy"""

    # ============================================
    # LOW STOCK ALERT (to pharmacist)
    # ============================================
    
    @staticmethod
    def low_stock_alert(medicines: List[Dict]) -> str:
        """Low stock inventory alert to pharmacist (always English)."""
        
        if not medicines:
            return "✅ All medicines are adequately stocked!"
        
        items_text = ""
        for med in medicines:
            name = med.get("name", "Unknown")
            stock = med.get("current_stock", 0)
            threshold = med.get("reorder_threshold", 20)
            items_text += f"\n• {name}"
            items_text += f"\n  Current: {stock} | Reorder at: {threshold}"
        
        return f"""⚠️ LOW STOCK ALERT

The following medicines need reordering:
{items_text}

Please check and reorder soon.

- Pillora System"""

    # ============================================
    # WELCOME MESSAGE
    # ============================================
    
    @staticmethod
    def welcome(patient_name: str, annotation: str, language: str = "nepali") -> str:
        """Welcome message for new patients."""
        
        if language == "nepali":
            return f"""Namaste {annotation} {patient_name}! 🙏

Pillora Pharmacy ma welcome!

Ab tapai:
• WhatsApp bata aushadhi order garna sakchhau
• Medication reminder paune hunchha
• Doctor appointment banauna sakchhau

Khana ma help chhaiyo bhane message pathaunu hola!

Thank you! 🙏
- Pillora Pharmacy"""
        
        else:
            return f"""Hello {annotation} {patient_name}! 🙏

Welcome to Pillora Pharmacy!

Now you can:
• Order medicines via WhatsApp
• Get medication reminders
• Book doctor appointments

Need help? Just send us a message!

Thank you! 🙏
- Pillora Pharmacy"""
