"""
Tests for OrderAgent
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime


@pytest.fixture
def mock_db():
    """Mock database service."""
    db = Mock()
    db.get_patient_by_whatsapp = Mock()
    db.get_patient_by_id = Mock()
    db.create_patient = Mock()
    db.get_all_medicines = Mock()
    db.get_medicine_by_id = Mock()
    db.create_order = Mock()
    db.add_order_item = Mock()
    db.update_stock = Mock()
    db.log_inventory_change = Mock()
    db.get_order_items = Mock()
    db.set_conversation_state = Mock()
    return db


@pytest.fixture
def mock_whatsapp():
    """Mock WhatsApp service."""
    whatsapp = Mock()
    whatsapp.send_order_confirmation = Mock(return_value={"success": True})
    whatsapp.send_pharmacist_verification_request = Mock(return_value={"success": True})
    whatsapp.send_message = Mock(return_value={"success": True})
    return whatsapp


@pytest.fixture
def order_agent(mock_db, mock_whatsapp):
    """Create OrderAgent with mocked dependencies."""
    from agents.order_agent import OrderAgent
    return OrderAgent(mock_db, mock_whatsapp)


class TestProcessOrder:
    """Tests for process_order method."""

    def test_process_order_known_patient(self, order_agent, mock_db, mock_whatsapp):
        """Test processing order for known patient."""
        # Setup mocks
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "phone": "+9779841000001",
            "whatsapp": "whatsapp:+9779841000001",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "address": "Kathmandu"
        }
        
        mock_db.get_all_medicines.return_value = [
            {"id": "med-1", "name": "Paracetamol 500mg", "current_stock": 100, "price_per_unit": 1.0}
        ]
        
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Paracetamol 500mg",
            "current_stock": 100,
            "price_per_unit": 1.0
        }
        
        mock_db.create_order.return_value = {"id": "order-123"}
        mock_db.get_order_items.return_value = []
        
        # Execute
        result = order_agent.process_order(
            "whatsapp:+9779841000001",
            "I need paracetamol 10 tablets"
        )
        
        # Assert
        assert result["success"] is True
        assert "order_id" in result
        mock_db.create_order.assert_called_once()
        mock_whatsapp.send_order_confirmation.assert_called_once()
        mock_whatsapp.send_pharmacist_verification_request.assert_called_once()

    def test_process_order_unknown_patient(self, order_agent, mock_db):
        """Test processing order for unknown patient returns registration prompt."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = None
        
        # Execute
        result = order_agent.process_order(
            "whatsapp:+9779841000001",
            "I need medicine"
        )
        
        # Assert
        assert result["needs_registration"] is True
        assert "message" in result

    def test_process_order_out_of_stock(self, order_agent, mock_db):
        """Test order when medicine is out of stock."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "phone": "+9779841000001",
            "whatsapp": "whatsapp:+9779841000001",
            "annotation": "buwa",
            "preferred_language": "nepali"
        }
        
        mock_db.get_all_medicines.return_value = [
            {"id": "med-1", "name": "Paracetamol 500mg", "current_stock": 5, "price_per_unit": 1.0}
        ]
        
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Paracetamol 500mg",
            "current_stock": 5,
            "price_per_unit": 1.0,
            "unit": "tablet"
        }
        
        # Execute
        result = order_agent.process_order(
            "whatsapp:+9779841000001",
            "I need paracetamol 10 tablets"
        )
        
        # Assert
        assert result["out_of_stock"] is True
        assert "available_stock" in result


class TestParseOrderMessage:
    """Tests for parse_order_message method."""

    def test_parse_order_message_english(self, order_agent):
        """Test parsing English order message."""
        medicines = [
            {"id": "med-1", "name": "Paracetamol 500mg", "generic_name": "Paracetamol", "unit": "tablet"},
            {"id": "med-2", "name": "Amoxicillin 500mg", "generic_name": "Amoxicillin", "unit": "capsule"}
        ]
        
        result = order_agent.parse_order_message(
            "paracetamol 10, amoxicillin 20",
            medicines
        )
        
        assert len(result) == 2
        assert result[0]["medicine_name"] == "Paracetamol 500mg"
        assert result[0]["quantity"] == 10
        assert result[1]["medicine_name"] == "Amoxicillin 500mg"
        assert result[1]["quantity"] == 20

    def test_parse_order_message_nepali(self, order_agent):
        """Test parsing Nepali order message with numerals."""
        medicines = [
            {"id": "med-1", "name": "Metformin 500mg", "generic_name": "Metformin", "unit": "tablet"}
        ]
        
        # Test with Nepali numerals (Devanagari)
        result = order_agent.parse_order_message(
            "metformin chahiyo १० tablet",
            medicines
        )
        
        assert len(result) >= 1

    def test_parse_order_message_with_x(self, order_agent):
        """Test parsing with 'x' quantity notation."""
        medicines = [
            {"id": "med-1", "name": "Vitamin D3", "unit": "piece"}
        ]
        
        result = order_agent.parse_order_message(
            "vitamin D3 x30",
            medicines
        )
        
        assert len(result) >= 1


class TestRegisterPatient:
    """Tests for register_patient method."""

    def test_register_new_patient(self, order_agent, mock_db, mock_whatsapp):
        """Test registering a new patient."""
        # Setup
        mock_db.create_patient.return_value = {
            "id": "new-patient-123",
            "name": "Test Patient",
            "phone": "+9779841000001",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        # Execute
        result = order_agent.register_patient(
            "whatsapp:+9779841000001",
            "Test Patient",
            "Kathmandu"
        )
        
        # Assert
        assert result is not None
        mock_db.create_patient.assert_called_once()
        mock_whatsapp.send_message.assert_called_once()

    def test_infer_annotation(self, order_agent):
        """Test annotation inference from names."""
        assert order_agent._infer_annotation("Aama Sunita") == "aama"
        assert order_agent._infer_annotation("Buwa Ram") == "buwa"
        assert order_agent._infer_annotation("Didi Gita") == "didi"
        assert order_agent._infer_annotation("Ram Kumar") == "sir"
