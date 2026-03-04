import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from common_core.resilience import ResilienceManager, CircuitBreakerOpenException
from graph import create_graph
import aiosqlite

@pytest.fixture
def reset_resilience_manager():
    ResilienceManager.reset()
    yield
    ResilienceManager.reset()

@pytest.mark.asyncio
async def test_graph_connection_circuit_breaker_open(reset_resilience_manager):
    """
    Test that when CircuitBreakerOpenException is raised, 
    it is caught and re-raised with the specific message.
    """
    # Create a mock breaker that raises CircuitBreakerOpenException
    mock_breaker = MagicMock()
    mock_breaker.acall = AsyncMock(side_effect=CircuitBreakerOpenException("Circuit breaker is OPEN."))
    
    # Mock ResilienceManager.get_or_create_circuit_breaker to return our mock breaker
    with patch('common_core.resilience.ResilienceManager.get_or_create_circuit_breaker', return_value=mock_breaker):
        # We expect the specific exception message
        with pytest.raises(Exception) as excinfo:
            await create_graph(db_path=":memory:")
        
        assert str(excinfo.value) == "The system database is currently abnormal. Please check its status or try again later."
