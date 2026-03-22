"""
Tests for InventoryAgent
"""

import pytest
from unittest.mock import Mock, patch


@pytest.fixture
def mock_db():
    """Mock database service."""
    db = Mock()
    db.get_all_medicines = Mock(return_value=[])
    db.get_low_stock_medicines = Mock(return_value=[])
    db.get_medicine_by_id = Mock()
    db.update_stock = Mock()
    db.log_inventory_change = Mock()
    return db


@pytest.fixture
def mock_whatsapp():
    """Mock WhatsApp service."""
    whatsapp = Mock()
    whatsapp.send_low_stock_alert_to_pharmacist = Mock(return_value={"success": True})
    whatsapp.send_message = Mock(return_value={"success": True})
    return whatsapp


@pytest.fixture
def inventory_agent(mock_db, mock_whatsapp):
    """Create InventoryAgent with mocked dependencies."""
    from agents.inventory_agent import InventoryAgent
    return InventoryAgent(mock_db, mock_whatsapp)


class TestCheckLowStock:
    """Tests for check_and_alert_low_stock method."""

    def test_check_low_stock_none(self, inventory_agent, mock_db, mock_whatsapp):
        """Test when all medicines are adequately stocked."""
        # Setup
        mock_db.get_low_stock_medicines.return_value = []
        
        # Execute
        result = inventory_agent.check_and_alert_low_stock()
        
        # Assert
        assert result["low_stock_count"] == 0
        mock_whatsapp.send_low_stock_alert_to_pharmacist.assert_not_called()

    def test_check_low_stock_found(self, inventory_agent, mock_db, mock_whatsapp):
        """Test when low stock medicines are found."""
        # Setup
        mock_db.get_low_stock_medicines.return_value = [
            {"name": "Metformin 500mg", "current_stock": 5, "reorder_threshold": 20},
            {"name": "Amlodipine 5mg", "current_stock": 10, "reorder_threshold": 15}
        ]
        
        # Execute
        result = inventory_agent.check_and_alert_low_stock()
        
        # Assert
        assert result["low_stock_count"] == 2
        mock_whatsapp.send_low_stock_alert_to_pharmacist.assert_called_once()


class TestReceiveStock:
    """Tests for receive_stock method."""

    def test_receive_stock(self, inventory_agent, mock_db, mock_whatsapp):
        """Test receiving new stock."""
        # Setup
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Metformin 500mg",
            "current_stock": 50
        }
        
        # Execute
        result = inventory_agent.receive_stock(
            "med-1",
            100,
            "Local Supplier"
        )
        
        # Assert
        assert result["success"] is True
        assert result["new_stock"] == 150
        mock_db.update_stock.assert_called_once_with("med-1", 150)
        mock_db.log_inventory_change.assert_called_once()
        mock_whatsapp.send_message.assert_called_once()


class TestGetInventoryReport:
    """Tests for get_inventory_report method."""

    def test_get_inventory_report(self, inventory_agent, mock_db):
        """Test generating inventory report."""
        # Setup
        mock_db.get_all_medicines.return_value = [
            {"name": "Paracetamol", "current_stock": 100, "reorder_threshold": 20, "category": "painkiller", "unit": "tablet"},
            {"name": "Metformin", "current_stock": 5, "reorder_threshold": 20, "category": "diabetes", "unit": "tablet"},
            {"name": "Amoxicillin", "current_stock": 0, "reorder_threshold": 10, "category": "antibiotic", "unit": "tablet"}
        ]
        
        # Execute
        result = inventory_agent.get_inventory_report()
        
        # Assert
        assert "Paracetamol" in result
        assert "Metformin" in result
        assert "Amoxicillin" in result
        assert "Summary" in result


class TestSuggestReorder:
    """Tests for suggest_reorder method."""

    def test_suggest_reorder_with_data(self, inventory_agent, mock_db):
        """Test reorder suggestion with consumption data."""
        # Setup
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Metformin 500mg",
            "current_stock": 30,
            "reorder_threshold": 20,
            "reorder_quantity": 100,
            "unit": "tablet"
        }
        
        mock_db.get_inventory_logs.return_value = []
        
        # Execute
        result = inventory_agent.suggest_reorder("med-1")
        
        # Assert
        assert "suggested_quantity" in result
        assert result["suggested_quantity"] > 0


class TestAddManualStock:
    """Tests for add_manual_stock method."""

    def test_add_manual_stock_positive(self, inventory_agent, mock_db):
        """Test adding stock manually."""
        # Setup
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Test Medicine",
            "current_stock": 50
        }
        
        # Execute
        result = inventory_agent.add_manual_stock("med-1", 25, "Manual adjustment")
        
        # Assert
        assert result["success"] is True
        assert result["new_stock"] == 75

    def test_add_manual_stock_negative(self, inventory_agent, mock_db):
        """Test removing stock manually."""
        # Setup
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Test Medicine",
            "current_stock": 50
        }
        
        # Execute
        result = inventory_agent.add_manual_stock("med-1", -10, "Damaged")
        
        # Assert
        assert result["success"] is True
        assert result["new_stock"] == 40

    def test_add_manual_stock_below_zero(self, inventory_agent, mock_db):
        """Test that stock cannot go below zero."""
        # Setup
        mock_db.get_medicine_by_id.return_value = {
            "id": "med-1",
            "name": "Test Medicine",
            "current_stock": 5
        }
        
        # Execute
        result = inventory_agent.add_manual_stock("med-1", -10, "Remove")
        
        # Assert
        assert result["success"] is False
