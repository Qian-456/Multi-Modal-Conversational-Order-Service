import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from tools import normalize_order_id, query_order

# --- normalize_order_id Tests ---

def test_normalize_order_id_valid():
    """Test valid order IDs are normalized correctly."""
    assert normalize_order_id("ORD123") == "ORD123"
    assert normalize_order_id("ord-123") == "ORD123"
    assert normalize_order_id("ORD-123") == "ORD123"
    assert normalize_order_id("  ord123  ") == "ORD123"
    assert normalize_order_id("ord-9999") == "ORD9999"

def test_normalize_order_id_invalid_empty():
    """Test empty input raises ValueError."""
    with pytest.raises(ValueError, match="Order ID cannot be empty"):
        normalize_order_id("")
    with pytest.raises(ValueError, match="Order ID cannot be empty"):
        normalize_order_id(None)

def test_normalize_order_id_invalid_format():
    """Test invalid formats raise ValueError."""
    invalid_inputs = ["ABC123", "ORD", "ORD-ABC", "ORD-"]
    for inp in invalid_inputs:
        with pytest.raises(ValueError, match="Invalid Order ID format"):
            normalize_order_id(inp)

# --- query_order Tests ---

@pytest.mark.asyncio
async def test_query_order_success():
    """Test successful order query."""
    mock_order = {"order_id": "ORD123", "status": "shipped", "items": "apple"}
    
    # Patch aget_order where it is imported in tools.py
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        mock_aget.return_value = mock_order
        
        result = await query_order.ainvoke("ORD123")
        
        assert result == mock_order
        mock_aget.assert_called_once()

@pytest.mark.asyncio
async def test_query_order_success_dict_input():
    """Test successful order query with dictionary input."""
    mock_order = {"order_id": "ORD123", "status": "shipped", "items": "apple"}
    
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        mock_aget.return_value = mock_order
        
        result = await query_order.ainvoke({"order_id": "ORD123"})
        
        assert result == mock_order
        mock_aget.assert_called_once()

@pytest.mark.asyncio
async def test_query_order_normalization():
    """Test that query_order normalizes input ID."""
    mock_order = {"order_id": "ORD123", "status": "shipped", "items": "apple"}
    
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        mock_aget.return_value = mock_order
        
        # Input 'ord-123' should be normalized to 'ORD123'
        await query_order.ainvoke("ord-123")
        
        # Verify aget_order was called with normalized ID
        # aget_order("orders.db", oid)
        args, _ = mock_aget.call_args
        assert args[1] == "ORD123" 

@pytest.mark.asyncio
async def test_query_order_not_found():
    """Test query for non-existent order."""
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        mock_aget.return_value = None
        
        result = await query_order.ainvoke("ORD999")
        
        assert "error" in result
        assert "not found" in result["error"]

@pytest.mark.asyncio
async def test_query_order_invalid_id_format():
    """Test query with invalid ID format returns error immediately."""
    # Should not call database
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        result = await query_order.ainvoke("INVALID")
        
        assert "error" in result
        assert "Invalid Order ID format" in result["error"]
        mock_aget.assert_not_called()

@pytest.mark.asyncio
async def test_query_order_db_error_retry_failure():
    """Test that database errors trigger retries and eventually fail."""
    with patch("tools.aget_order", new_callable=AsyncMock) as mock_aget:
        mock_aget.side_effect = Exception("DB Connection Failed")
        
        # To speed up test, we can try to patch tenacity's wait
        # But simpler to just let it run (3 attempts with 1s wait = 2s total wait)
        # Or we can mock the inner function if we could reach it, but it's closure.
        # Alternatively, we can use tenacity's retry settings to lower wait time during test?
        # But here we just run it.
        
        result = await query_order.ainvoke("ORD123")
        
        assert "error" in result
        assert "System error" in result["error"]
        assert mock_aget.call_count == 3  # stop_after_attempt(3)
