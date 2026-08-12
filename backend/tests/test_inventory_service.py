import pytest
import sys
import os
from unittest.mock import Mock, patch, MagicMock

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# Unset Supabase env vars BEFORE importing anything that uses them
os.environ.pop("SUPABASE_URL", None)
os.environ.pop("SUPABASE_KEY", None)

# Also need to prevent config from loading .env with Supabase credentials
# We'll mock the get_supabase_client to return None

with patch('app.services.inventory_service.get_supabase_client', return_value=None):
    from app.services.inventory_service import (
        get_inventory_summary,
        find_item_by_name,
        seed_inventory,
        update_stock,
        record_transaction,
        get_transaction_history,
        inventory_tbl,
        transactions_tbl
    )

class TestInventoryService:
    """Test inventory service functions."""
    
    def setup_method(self):
        """Reset TinyDB before each test."""
        if inventory_tbl:
            inventory_tbl.truncate()
        if transactions_tbl:
            transactions_tbl.truncate()
        seed_inventory()
    
    def test_seed_inventory(self):
        """Test that inventory is seeded correctly."""
        result = seed_inventory()
        assert "Inventory" in result
        items = inventory_tbl.all() if inventory_tbl else []
        assert len(items) == 10
    
    def test_get_inventory_summary(self):
        """Test getting inventory summary."""
        summary = get_inventory_summary()
        assert isinstance(summary, list)
        assert len(summary) == 10
        
        # Check structure
        for item in summary:
            assert "item_id" in item
            assert "name" in item
            assert "price" in item
            assert "quantity_in_stock" in item
    
    def test_find_item_by_name_exact(self):
        """Test finding item by exact name."""
        item = find_item_by_name("Aviator")
        assert item is not None
        assert item["name"] == "Aviator"
        assert item["price"] == 80.0
    
    def test_find_item_by_name_partial(self):
        """Test finding item by partial name."""
        item = find_item_by_name("aviator")
        assert item is not None
        assert item["name"] == "Aviator"
        
        item = find_item_by_name("club")
        assert item is not None
        assert item["name"] == "Clubmaster"
    
    def test_find_item_by_name_not_found(self):
        """Test finding non-existent item."""
        item = find_item_by_name("NonExistent")
        assert item is None
    
    def test_update_stock_decrease(self):
        """Test decreasing stock."""
        item = find_item_by_name("Aviator")
        initial_stock = item["stock"]
        
        result = update_stock("Aviator", -2)
        assert result is True
        
        updated_item = find_item_by_name("Aviator")
        assert updated_item["stock"] == initial_stock - 2
    
    def test_update_stock_increase(self):
        """Test increasing stock."""
        item = find_item_by_name("Aviator")
        initial_stock = item["stock"]
        
        result = update_stock("Aviator", 5)
        assert result is True
        
        updated_item = find_item_by_name("Aviator")
        assert updated_item["stock"] == initial_stock + 5
    
    def test_update_stock_not_found(self):
        """Test updating stock for non-existent item."""
        result = update_stock("NonExistent", -1)
        assert result is False
    
    def test_record_transaction(self):
        """Test recording a transaction."""
        transaction = record_transaction("Aviator", 2, 160.0, "Test Customer")
        
        assert transaction["item_name"] == "Aviator"
        assert transaction["quantity"] == 2
        assert transaction["total_price"] == 160.0
        assert transaction["customer_name"] == "Test Customer"
        assert "timestamp" in transaction
    
    def test_get_transaction_history(self):
        """Test getting transaction history."""
        # Add a transaction
        record_transaction("Aviator", 1, 80.0, "Test Customer")
        
        history = get_transaction_history(limit=5)
        assert isinstance(history, list)
        assert len(history) >= 1
        
        latest = history[0]
        assert latest["item_name"] == "Aviator"
        assert latest["customer_name"] == "Test Customer"

class TestDecisionEngine:
    """Test decision engine logic (if imported)."""
    
    def test_import(self):
        """Test that decision engine can be imported."""
        # This would test the root decision_engine.py if moved to backend
        pass

if __name__ == "__main__":
    pytest.main([__file__, "-v"])