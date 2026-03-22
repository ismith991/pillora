"""
Tests for WhatsApp Service
"""

import pytest
from unittest.mock import Mock, patch


@pytest.fixture
def whatsapp_service():
    """Create WhatsAppService without actual Twilio."""
    with patch('services.whatsapp.Client'):
        from services.whatsapp import WhatsAppService
        service = WhatsAppService()
        service.client = Mock()
        return service


class TestSendMessage:
    """Tests for send_message method."""

    def test_send_message_success(self, whatsapp_service):
        """Test sending a message successfully."""
        # Setup mock
        mock_message = Mock()
        mock_message.sid = "SM123456"
        mock_message.status = "queued"
        
        whatsapp_service.client.messages.create.return_value = mock_message
        
        # Execute
        result = whatsapp_service.send_message(
            "whatsapp:+9779841000001",
            "Test message"
        )
        
        # Assert
        assert result["success"] is True
        assert result["sid"] == "SM123456"


class TestAdherenceReminders:
    """Tests for adherence reminder messages."""

    def test_adherence_reminder_nepali(self, whatsapp_service):
        """Test Nepali adherence reminder message."""
        from utils.message_templates import MessageTemplates
        
        patient = {
            "name": "Sunita",
            "annotation": "aama",
            "preferred_language": "nepali"
        }
        
        message = MessageTemplates.adherence_reminder(
            patient_name="Sunita",
            annotation="aama",
            medicine_name="Metformin",
            dosage="Take 1 tablet twice daily",
            time_of_day="morning",
            remaining_count=20,
            language="nepali"
        )
        
        assert "Namaste" in message
        assert "aama" in message
        assert "Metformin" in message
        assert "bihanako" in message

    def test_adherence_reminder_english(self, whatsapp_service):
        """Test English adherence reminder message."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.adherence_reminder(
            patient_name="Ram",
            annotation="sir",
            medicine_name="Metformin",
            dosage="Take 1 tablet twice daily",
            time_of_day="morning",
            remaining_count=20,
            language="english"
        )
        
        assert "Hello" in message
        assert "sir" in message
        assert "Metformin" in message


class TestOrderMessages:
    """Tests for order-related messages."""

    def test_order_received_nepali(self, whatsapp_service):
        """Test Nepali order received message."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.order_received(
            patient_name="Ram Singh",
            annotation="buwa",
            order_id="123456",
            items=[{"medicine_name": "Paracetamol", "quantity": 10}],
            language="nepali"
        )
        
        assert "Namaste" in message
        assert "order" in message.lower()

    def test_pharmacist_verification(self, whatsapp_service):
        """Test pharmacist verification message."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.pharmacist_verification(
            patient_name="Ram Singh",
            phone="+9779841000001",
            order_id="123456",
            items=[{"medicine": "Paracetamol", "quantity": 10, "dosage": "As directed", "total": 10.0}],
            total=10.0
        )
        
        assert "NEW ORDER VERIFICATION" in message
        assert "APPROVE" in message
        assert "REJECT" in message


class TestAppointmentMessages:
    """Tests for appointment messages."""

    def test_appointment_confirmed_nepali(self, whatsapp_service):
        """Test Nepali appointment confirmation."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.appointment_confirmed(
            patient_name="Sunita",
            annotation="aama",
            doctor_name="Dr. Sharma",
            datetime_str="15 March 2026 at 10:00 AM",
            language="nepali"
        )
        
        assert "appointment" in message.lower()
        assert "confirm" in message.lower()


class TestLowStockAlert:
    """Tests for low stock alerts."""

    def test_low_stock_alert(self, whatsapp_service):
        """Test low stock alert message."""
        from utils.message_templates import MessageTemplates
        
        medicines = [
            {"name": "Metformin", "current_stock": 5, "reorder_threshold": 20},
            {"name": "Amoxicillin", "current_stock": 0, "reorder_threshold": 10}
        ]
        
        message = MessageTemplates.low_stock_alert(medicines)
        
        assert "LOW STOCK ALERT" in message
        assert "Metformin" in message
        assert "Amoxicillin" in message


class TestWelcomeMessage:
    """Tests for welcome messages."""

    def test_welcome_nepali(self, whatsapp_service):
        """Test Nepali welcome message."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.welcome(
            patient_name="Ram",
            annotation="buwa",
            language="nepali"
        )
        
        assert "Namaste" in message
        assert "welcome" in message.lower()

    def test_welcome_english(self, whatsapp_service):
        """Test English welcome message."""
        from utils.message_templates import MessageTemplates
        
        message = MessageTemplates.welcome(
            patient_name="Ram",
            annotation="sir",
            language="english"
        )
        
        assert "Hello" in message
        assert "Welcome" in message
