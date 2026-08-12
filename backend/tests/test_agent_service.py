import pytest
import sys
import os
from unittest.mock import Mock, patch, AsyncMock, MagicMock

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.services.agent_service import (
    parse_json,
    should_escalate,
    extract_customer_name,
    execute_action,
    process_user_message
)

class TestAgentService:
    """Test agent service functions."""
    
    def test_parse_json_clean(self):
        """Test parsing clean JSON."""
        result = parse_json('{"key": "value"}')
        assert result == {"key": "value"}
    
    def test_parse_json_with_markdown(self):
        """Test parsing JSON wrapped in markdown."""
        result = parse_json('```json\n{"key": "value"}\n```')
        assert result == {"key": "value"}
    
    def test_parse_json_with_python_markdown(self):
        """Test parsing JSON wrapped in python markdown."""
        result = parse_json('```python\n{"key": "value"}\n```')
        assert result == {"key": "value"}
    
    def test_should_escalate_positive(self):
        """Test escalation detection for negative keywords."""
        assert should_escalate("This is broken and damaged!") is True
        assert should_escalate("I want to speak to a manager") is True
        assert should_escalate("This is fraud!") is True
        assert should_escalate("Terrible service, worst experience") is True
        assert should_escalate("I want a refund") is True
    
    def test_should_escalate_negative(self):
        """Test escalation detection for normal queries."""
        assert should_escalate("I want to buy sunglasses") is False
        assert should_escalate("Hello, how are you?") is False
        assert should_escalate("What's in stock?") is False
    
    def test_extract_customer_name(self):
        """Test extracting customer name."""
        assert extract_customer_name("My name is John") == "John"
        assert extract_customer_name("I am Sarah") == "Sarah"
        assert extract_customer_name("Call me Mike") == "Mike"
        assert extract_customer_name("I'm David") == "David"
        assert extract_customer_name("Hello there") is None
    
    @pytest.mark.asyncio
    async def test_execute_action_get_inventory(self):
        """Test execute_action for get_inventory."""
        with patch('app.services.agent_service.get_inventory_summary') as mock_get:
            mock_get.return_value = [{"name": "Aviator", "price": 80, "stock": 10}]
            result = await execute_action("get_inventory", {})
            assert result["success"] is True
            assert len(result["data"]) == 1
    
    @pytest.mark.asyncio
    async def test_execute_action_check_stock_found(self):
        """Test execute_action for check_stock when item found."""
        with patch('app.services.agent_service.get_inventory') as mock_get:
            mock_get.return_value = [
                {"name": "Aviator", "stock": 10, "price": 80, "brand": "Ray-Ban", "description": "Classic"}
            ]
            result = await execute_action("check_stock", {"item_name": "Aviator"})
            assert result["success"] is True
            assert result["data"]["name"] == "Aviator"
            assert result["data"]["stock"] == 10
    
    @pytest.mark.asyncio
    async def test_execute_action_check_stock_not_found(self):
        """Test execute_action for check_stock when item not found."""
        with patch('app.services.agent_service.get_inventory') as mock_get:
            mock_get.return_value = [
                {"name": "Aviator", "stock": 10, "price": 80, "brand": "Ray-Ban", "description": "Classic"}
            ]
            result = await execute_action("check_stock", {"item_name": "NonExistent"})
            assert result["success"] is False
            assert "not found" in result["error"].lower()
    
    @pytest.mark.asyncio
    async def test_execute_action_get_history(self):
        """Test execute_action for get_history."""
        with patch('app.services.agent_service.get_transaction_history') as mock_get:
            mock_get.return_value = [{"item_name": "Aviator", "quantity": 1}]
            result = await execute_action("get_history", {})
            assert result["success"] is True
            assert len(result["data"]) == 1
    
    @pytest.mark.asyncio
    async def test_execute_action_unknown(self):
        """Test execute_action for unknown action."""
        result = await execute_action("unknown_action", {})
        assert result["success"] is False
        assert "unknown" in result["error"].lower()

class TestProcessUserMessage:
    """Test the main process_user_message function."""
    
    @pytest.mark.asyncio
    async def test_process_escalation(self):
        """Test processing an escalation trigger."""
        response, intent = await process_user_message("This is broken and I want a refund!", [])
        assert intent == "COMPLAINT"
        assert "human agent" in response.lower() or "connect" in response.lower()
    
    @pytest.mark.asyncio
    async def test_process_greeting(self):
        """Test processing a greeting with mocked LLM."""
        with patch('app.services.agent_service.call_llm') as mock_call:
            # Mock intent classification
            mock_call.side_effect = [
                {"choices": [{"message": {"content": '{"intent": "GREETING", "reason": "greeting"}'}}]},
                {"choices": [{"message": {"content": '{"actions": [], "response_strategy": "greet"}'}}]},
                {"choices": [{"message": {"content": "Hello! Welcome to SunStore!"}}]}
            ]
            response, intent = await process_user_message("Hello!", [])
            assert intent == "GREETING"
            assert "Hello" in response or "Welcome" in response

if __name__ == "__main__":
    pytest.main([__file__, "-v"])