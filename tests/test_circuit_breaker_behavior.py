import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from common_core.resilience import ResilienceManager, CircuitBreakerOpenException
from common_core.database import aget_order

# Helper to reset resilience manager
def reset_resilience_manager():
    ResilienceManager._instance = None
    ResilienceManager._breakers = {}

@pytest.mark.asyncio
async def test_circuit_breaker_logic():
    """
    Verify Circuit Breaker behavior:
    1. Normal query -> CLOSED
    2. Not Found query -> CLOSED (Business failure is not System failure)
    3. Exception -> Failure Count increases -> OPEN
    4. OPEN state -> Fast fail
    """
    reset_resilience_manager()
    
    # 1. Normal Query (Mock success)
    # Don't use new_callable=AsyncMock for connect itself, because we need to control its return value to be a Context Manager
    with patch("aiosqlite.connect") as mock_connect:
        # Create a Mock for the DB connection (Context Manager)
        mock_db_context = MagicMock()
        mock_db = MagicMock()
        mock_cursor_context = MagicMock()
        mock_cursor = AsyncMock() # Cursor methods like fetchone are async

        # Wiring up the Context Managers
        # async with aiosqlite.connect(...) as db:
        mock_connect.return_value = mock_db_context
        mock_db_context.__aenter__.return_value = mock_db
        mock_db_context.__aexit__.return_value = None
        
        # async with db.execute(...) as cursor:
        mock_db.execute.return_value = mock_cursor_context
        mock_cursor_context.__aenter__.return_value = mock_cursor
        mock_cursor_context.__aexit__.return_value = None
        
        # Mock fetchone to return a valid row
        mock_cursor.fetchone.return_value = {"order_id": "ORD1", "status": "ok"}
        
        result = await aget_order("test.db", "ORD1")
        assert result["order_id"] == "ORD1"
        
        # Check Breaker State
        breaker = ResilienceManager.get_or_create_circuit_breaker("database_ops")
        assert breaker.state == "CLOSED"
        assert breaker.failure_count == 0

    # 2. Not Found Query (Mock None return)
    with patch("aiosqlite.connect") as mock_connect:
        mock_db_context = MagicMock()
        mock_db = MagicMock()
        mock_cursor_context = MagicMock()
        mock_cursor = AsyncMock()

        mock_connect.return_value = mock_db_context
        mock_db_context.__aenter__.return_value = mock_db
        mock_db_context.__aexit__.return_value = None
        
        mock_db.execute.return_value = mock_cursor_context
        mock_cursor_context.__aenter__.return_value = mock_cursor
        mock_cursor_context.__aexit__.return_value = None
        
        # Mock fetchone to return None
        mock_cursor.fetchone.return_value = None
        
        result = await aget_order("test.db", "ORD_MISSING")
        assert result is None
        
        # Check Breaker State - Should STILL be 0 failures
        assert breaker.state == "CLOSED"
        assert breaker.failure_count == 0

    # 3. System Failure (Mock Exception)
    # Simulate DB Connection Timeout
    with patch("aiosqlite.connect") as mock_connect:
        # When calling connect(), it raises Exception
        mock_connect.side_effect = Exception("DB Connection Timeout")
        
        # Call 1: Will retry 3 times internally, then fail -> Breaker Count = 1
        try: await aget_order("test.db", "ORD_FAIL") 
        except: pass
        assert breaker.failure_count == 1
        
        # Call 2: Will retry 3 times internally, then fail -> Breaker Count = 2
        try: await aget_order("test.db", "ORD_FAIL") 
        except: pass
        assert breaker.failure_count == 2
        
        # Call 3: Will retry 3 times internally, then fail -> Breaker Count = 3 -> OPEN
        try: await aget_order("test.db", "ORD_FAIL") 
        except: pass
        
        # Now it should be OPEN
        assert breaker.state == "OPEN"

    # 4. Fast Fail
    # Now that it is OPEN, next call should return the fallback message immediately
    # It should NOT call aiosqlite.connect
    with patch("aiosqlite.connect") as mock_connect:
        result = await aget_order("test.db", "ORD_ANY")
        
        # Verify it returned the error dict
        assert "error" in result
        assert "The system database is currently abnormal" in result["error"]
        
        # Verify DB was NOT touched
        mock_connect.assert_not_called()
