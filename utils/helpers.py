"""
Helper Utilities for Pillora

Utility functions for text processing, Nepali handling, and fuzzy matching.
"""

import re
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)

# Nepali numeral mapping
NEPALI_NUMERALS = {
    '०': '0', '१': '1', '२': '2', '३': '3', '४': '4',
    '५': '5', '६': '6', '७': '7', '८': '8', '९': '9'
}

# Basic Nepali number words
NEPALI_WORDS = {
    'ek': 1, 'dui': 2, 'tin': 3, 'char': 4, 'panch': 5,
    'chha': 6, 'sat': 7, 'aath': 8, 'nau': 9, 'das': 10,
    'ekais': 11, 'bais': 12, 'teis': 13, 'chaudis': 14,
    'pachais': 15, 'solais': 16, 'satrah': 17, 'atharah': 18,
    'unais': 19, 'bis': 20, 'ekkus': 30, 'nabbis': 40,
    'bayis': 50, 'sath': 60, 'sattar': 70, 'asali': 80,
    'nabu': 90, 'sau': 100
}


def normalize_nepali_number(text: str) -> Optional[int]:
    """
    Convert text containing Nepali or English numerals to integer.
    
    Handles:
    - Devanagari numerals: ०, १, २, ३, ४, ५, ६, ७, ८, ٩
    - English numerals: 0-9
    - Basic Nepali words: ek, dui, tin, etc.
    
    Args:
        text: Input text
        
    Returns:
        Integer value or None if no number found
    """
    if not text:
        return None
    
    text = text.strip()
    
    # First try Devanagari numerals
    result = ""
    for char in text:
        if char in NEPALI_NUMERALS:
            result += NEPALI_NUMERALS[char]
        elif char.isdigit():
            result += char
        elif char.isalpha():
            break
        else:
            result += char
    
    # If we found digits, parse as int
    if result and any(c.isdigit() for c in result):
        try:
            # Extract just digits
            digits = re.search(r'\d+', result)
            if digits:
                return int(digits.group())
        except:
            pass
    
    # Try Nepali word to number
    text_lower = text.lower().strip()
    
    # Handle hundred (sau)
    if 'sau' in text_lower:
        return 100
    
    # Handle simple words
    for word, value in NEPALI_WORDS.items():
        if word in text_lower:
            return value
    
    return None


def extract_order_id_from_message(message: str) -> Optional[str]:
    """
    Extract order ID from pharmacist messages.
    
    Handles formats like:
    - APPROVE abc123def456
    - REJECT abc123
    - Order #abc123
    
    Args:
        message: Input message
        
    Returns:
        Order ID or None
    """
    if not message:
        return None
    
    message_upper = message.upper()
    
    # Try APPROVE/REJECT pattern
    match = re.search(r'(?:APPROVE|REJECT|DELIVER)\s+([A-Z0-9-]{6,})', message_upper)
    if match:
        return match.group(1)
    
    # Try Order #pattern
    match = re.search(r'#?([A-Z0-9-]{6,})', message_upper)
    if match:
        return match.group(1)
    
    return None


def fuzzy_match_medicine(
    query: str,
    medicines: List[Dict],
    threshold: float = 0.6
) -> Optional[Dict]:
    """
    Find best matching medicine using string similarity.
    
    Handles:
    - Partial names: "parac" matches "Paracetamol"
    - Generic names: "calci" matches "Shelcal (Calcium)"
    - Common misspellings
    
    Args:
        query: Search query
        medicines: List of medicine dictionaries
        threshold: Minimum similarity score (0-1)
        
    Returns:
        Best matching medicine or None
    """
    if not query or not medicines:
        return None
    
    query_lower = query.lower().strip()
    best_match = None
    best_score = 0
    
    for medicine in medicines:
        name = medicine.get("name", "").lower()
        generic = medicine.get("generic_name", "").lower()
        
        # Calculate similarity scores
        score_name = SequenceMatcher(None, query_lower, name).ratio()
        
        # Also check if query is contained in name
        if query_lower in name:
            score_name = max(score_name, 0.8)
        
        # Check generic name
        score_generic = 0
        if generic:
            score_generic = SequenceMatcher(None, query_lower, generic).ratio()
            if query_lower in generic:
                score_generic = max(score_generic, 0.8)
        
        # Use best score
        score = max(score_name, score_generic)
        
        if score > best_score and score >= threshold:
            best_score = score
            best_match = medicine
    
    return best_match


def format_datetime_nepali(
    dt: datetime,
    language: str = "nepali"
) -> str:
    """
    Format datetime for WhatsApp messages.
    
    Nepali format: "Aaitabar, Chaitra 15, bihanako 10:00 baje"
    English format: "Sunday, March 15 at 10:00 AM"
    
    Args:
        dt: Datetime object
        language: 'nepali' or 'english'
        
    Returns:
        Formatted datetime string
    """
    if not dt:
        return ""
    
    if language == "nepali":
        # Nepali days
        nepali_days = {
            "Sunday": "Aaitabar", "Monday": "Sombar", "Tuesday": "Mangalbar",
            "Wednesday": "Budhbar", "Thursday": "Bihibar", "Friday": "Sukrabar",
            "Saturday": "Sanibar"
        }
        
        # Nepali months
        nepali_months = {
            1: "Baisakh", 2: "Jestha", 3: "Asar", 4: "Shrawan",
            5: "Bhadra", 6: "Aswin", 7: "Kartik", 8: "Mangsir",
            9: "Poush", 10: "Magh", 11: "Falgun", 12: "Chaitra"
        }
        
        day = nepali_days.get(dt.strftime("%A"), dt.strftime("%A"))
        month = nepali_months.get(dt.month, dt.strftime("%B"))
        day_num = dt.day
        
        # Time
        hour = dt.hour
        if hour < 12:
            time_period = "bihanako"
            hour_12 = hour if hour > 0 else 12
        elif hour < 17:
            time_period = "dopaharko"
            hour_12 = hour - 12
        elif hour < 21:
            time_period = "sayankal ko"
            hour_12 = hour - 12
        else:
            time_period = "raatiko"
            hour_12 = hour - 12
        
        minute = dt.strftime("%M")
        
        return f"{day}, {month} {day_num}, {time_period} {hour_12}:{minute} baje"
    
    else:
        # English format
        day = dt.strftime("%A")
        month = dt.strftime("%B")
        day_num = dt.day
        year = dt.year
        time_str = dt.strftime("%I:%M %p")
        
        return f"{day}, {month} {day_num}, {year} at {time_str}"


def is_nepali_text(text: str) -> bool:
    """
    Check if text contains Devanagari (Nepali) characters.
    
    Args:
        text: Input text
        
    Returns:
        True if contains Devanagari characters
    """
    if not text:
        return False
    
    # Devanagari Unicode range: U+0900 - U+097F
    devanagari_range = range(0x0900, 0x0980)
    
    for char in text:
        if ord(char) in devanagari_range:
            return True
    
    return False


def format_phone_number(phone: str) -> str:
    """
    Normalize phone number to standard format.
    
    Handles:
    - +977XXXXXXXXXX
    - 977XXXXXXXXXX
    - 0XXXXXXXXXX
    - whatsapp:+977XXXXXXXXXX
    
    Args:
        phone: Phone number string
        
    Returns:
        Normalized phone number
    """
    if not phone:
        return ""
    
    # Remove common prefixes
    phone = phone.replace("whatsapp:+", "")
    phone = phone.replace("whatsapp:", "")
    phone = phone.replace("+", "")
    
    # Add 977 if starts with 0
    if phone.startswith("0"):
        phone = "977" + phone[1:]
    elif not phone.startswith("977"):
        phone = "977" + phone
    
    return phone


def format_whatsapp_number(phone: str) -> str:
    """
    Format phone number for WhatsApp API.
    
    Args:
        phone: Phone number
        
    Returns:
        WhatsApp formatted number (whatsapp:+977...)
    """
    normalized = format_phone_number(phone)
    return f"whatsapp:+{normalized}"


def parse_dosage_times(times_str: str) -> List[str]:
    """
    Parse dosage times string into list.
    
    Handles:
    - "08:00, 20:00"
    - "8am, 8pm"
    - "morning, evening"
    - "08:00"
    
    Args:
        times_str: Times string
        
    Returns:
        List of time strings in HH:MM format
    """
    if not times_str:
        return []
    
    times = []
    
    # Split by common separators
    parts = re.split(r'[,;&/]', times_str.lower())
    
    for part in parts:
        part = part.strip()
        if not part:
            continue
        
        # Already in HH:MM
        match = re.search(r'(\d{1,2}):(\d{2})', part)
        if match:
            hour = int(match.group(1))
            minute = int(match.group(2))
            if 0 <= hour <= 23 and 0 <= minute <= 59:
                times.append(f"{hour:02d}:{minute:02d}")
            continue
        
        # Handle am/pm
        if 'am' in part or 'pm' in part:
            match = re.search(r'(\d{1,2})\s*(am|pm)', part)
            if match:
                hour = int(match.group(1))
                if 'pm' in part and hour != 12:
                    hour += 12
                elif 'am' in part and hour == 12:
                    hour = 0
                times.append(f"{hour:02d}:00")
    
    return times


def calculate_age(date_of_birth: str) -> Optional[int]:
    """
    Calculate age from date of birth.
    
    Args:
        date_of_birth: Date string (YYYY-MM-DD)
        
    Returns:
        Age in years or None
    """
    if not date_of_birth:
        return None
    
    try:
        dob = datetime.strptime(date_of_birth, "%Y-%m-%d")
        today = datetime.now()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        return age
    except:
        return None


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    Truncate text to maximum length.
    
    Args:
        text: Input text
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        Truncated text
    """
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def format_currency(amount: float, currency: str = "Rs.") -> str:
    """
    Format amount as currency string.
    
    Args:
        amount: Numeric amount
        currency: Currency symbol
        
    Returns:
        Formatted currency string
    """
    return f"{currency} {amount:.2f}"


def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent issues.
    
    Args:
        text: Input text
        
    Returns:
        Sanitized text
    """
    if not text:
        return ""
    
    # Remove control characters
    text = re.sub(r'[\x00-\x1F\x7F-\x9F]', '', text)
    
    # Trim whitespace
    text = text.strip()
    
    # Limit length
    text = truncate_text(text, max_length=1000)
    
    return text
