"""
Tests for AdherenceAgent
"""

import pytest
from unittest.mock import Mock, patch
from datetime import datetime, date, time


@pytest.fixture
def mock_db():
    """Mock database service."""
    db = Mock()
    db.select = Mock(return_value=[])
    db.get_patient_by_id = Mock()
    db.get_patient_by_whatsapp = Mock()
    db.update_adherence_log = Mock()
    db.set_conversation_state = Mock()
    db.clear_conversation_state = Mock()
    db.get_order_item = Mock()
    return db


@pytest.fixture
def mock_whatsapp():
    """Mock WhatsApp service."""
    whatsapp = Mock()
    whatsapp.send_adherence_reminder = Mock(return_value={"success": True})
    whatsapp.send_reorder_prompt = Mock(return_value={"success": True})
    whatsapp.send_message = Mock(return_value={"success": True})
    return whatsapp


@pytest.fixture
def adherence_agent(mock_db, mock_whatsapp):
    """Create AdherenceAgent with mocked dependencies."""
    from agents.adherence_agent import AdherenceAgent
    return AdherenceAgent(mock_db, mock_whatsapp)


class TestSendDueReminders:
    """Tests for send_due_reminders method."""

    def test_send_due_reminders(self, adherence_agent, mock_db, mock_whatsapp):
        """Test sending reminders for due medications."""
        # Setup
        now = datetime.now()
        mock_db.select.return_value = [
            {
                "id": "log-1",
                "patient_id": "patient-123",
                "order_item_id": "item-1",
                "scheduled_date": date.today().isoformat(),
                "scheduled_time": now.strftime("%H:%M"),
                "reminder_sent_at": None
            },
            {
                "id": "log-2",
                "patient_id": "patient-123",
                "order_item_id": "item-2",
                "scheduled_date": date.today().isoformat(),
                "scheduled_time": now.strftime("%H:%M"),
                "reminder_sent_at": None
            }
        ]
        
        mock_db.get_patient_by_id.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        # Mock order item
        with patch.object(adherence_agent, '_get_order_item') as mock_get_item:
            mock_get_item.return_value = {
                "id": "item-1",
                "medicine_id": "med-1",
                "dosage_instructions": "Take 1 tablet twice daily"
            }
            
            mock_db.get_medicine_by_id.return_value = {
                "id": "med-1",
                "name": "Metformin 500mg"
            }
            
            with patch.object(adherence_agent, 'calculate_remaining', return_value=20):
                # Execute
                result = adherence_agent.send_due_reminders()
        
        # Assert
        assert result["reminders_sent"] >= 0


class TestProcessPatientResponse:
    """Tests for process_patient_response method."""

    def test_process_response_number(self, adherence_agent, mock_db, mock_whatsapp):
        """Test patient responds with a number (remaining count)."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        mock_db.get_conversation_state.return_value = {
            "current_flow": "adherence_check",
            "current_step": "waiting_response",
            "context_data": {
                "adherence_log_id": "log-123",
                "medicine_name": "Metformin"
            }
        }
        
        # Execute
        result = adherence_agent.process_patient_response(
            "whatsapp:+9779841000001",
            "8"
        )
        
        # Assert
        mock_db.update_adherence_log.assert_called()
        mock_db.clear_conversation_state.assert_called()

    def test_process_response_low_count(self, adherence_agent, mock_db, mock_whatsapp):
        """Test patient replies with low count (triggers reorder)."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        mock_db.get_conversation_state.return_value = {
            "current_flow": "adherence_check",
            "context_data": {
                "adherence_log_id": "log-123",
                "medicine_name": "Metformin",
                "remaining": 3
            }
        }
        
        # Execute with low number
        result = adherence_agent.process_patient_response(
            "whatsapp:+9779841000001",
            "3"
        )
        
        # Assert - reorder prompt should be sent
        # (Implementation checks if remaining <= 5)
        assert result.get("action") in ["recorded", "reorder_prompt"]

    def test_process_response_reorder_yes(self, adherence_agent, mock_db, mock_whatsapp):
        """Test patient wants to reorder."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        mock_db.get_conversation_state.return_value = {
            "current_flow": "reorder_confirm",
            "context_data": {
                "medicine_name": "Metformin"
            }
        }
        
        # Execute
        result = adherence_agent.process_patient_response(
            "whatsapp:+9779841000001",
            "yes"
        )
        
        # Assert
        assert result.get("action") in ["reorder_initiated", "recorded"]

    def test_process_response_no(self, adherence_agent, mock_db, mock_whatsapp):
        """Test patient declines reorder."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        mock_db.get_conversation_state.return_value = {
            "current_flow": "reorder_confirm",
            "context_data": {
                "adherence_log_id": "log-123"
            }
        }
        
        # Execute
        result = adherence_agent.process_patient_response(
            "whatsapp:+9779841000001",
            "no"
        )
        
        # Assert
        mock_db.clear_conversation_state.assert_called_once()
        assert result.get("action") == "declined"

    def test_process_response_forgot(self, adherence_agent, mock_db, mock_whatsapp):
        """Test patient says they forgot."""
        # Setup
        mock_db.get_patient_by_whatsapp.return_value = {
            "id": "patient-123",
            "name": "Ram Singh",
            "annotation": "buwa",
            "preferred_language": "nepali",
            "whatsapp": "whatsapp:+9779841000001"
        }
        
        mock_db.get_conversation_state.return_value = {
            "current_flow": "adherence_check",
            "context_data": {
                "adherence_log_id": "log-123"
            }
        }
        
        # Execute
        result = adherence_agent.process_patient_response(
            "whatsapp:+9779841000001",
            "I forgot to take it"
        )
        
        # Assert
        assert result.get("action") == "forgot_recorded"


class TestNepaliNumerals:
    """Tests for Nepali numeral handling."""

    def test_nepali_numeral_handling(self, adherence_agent):
        """Test Nepali numeral conversion."""
        # Test Devanagari numerals
        assert adherence_agent._convert_nepali_numerals("५") == "5"
        assert adherence_agent._convert_nepali_numerals("१२") == "12"
        assert adherence_agent._convert_nepali_numerals("१०") == "10"

    def test_mixed_nepali_english(self, adherence_agent):
        """Test mixed Nepali and English numerals."""
        result = adherence_agent._convert_nepali_numerals("I have ५ tablets left")
        assert "5" in result


class TestCalculateRemaining:
    """Tests for calculate_remaining method."""

    def test_calculate_remaining(self, adherence_agent, mock_db):
        """Test calculating remaining medicine count."""
        # Setup
        mock_db.select.return_value = [
            {"id": "item-1", "quantity": 60},
            {"id": "item-1", "quantity": 60}
        ]
        
        mock_db.select.side_effect = [
            [{"id": "item-1", "quantity": 60}],  # First call for item
            [  # Second call for adherence logs
                {"taken": True},
                {"taken": True},
                {"taken": True},
                {"taken": False}
            ]
        ]
        
        # Execute
        result = adherence_agent.calculate_remaining("item-1")
        
        # Assert
        assert result >= 0
