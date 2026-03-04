import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from common_core.database import DatabaseService
from nodes.strategies import LLMClient, DeepSeekClient, QwenClient

@pytest.mark.asyncio
async def test_database_service_shutdown():
    """
    Test that DatabaseService.shutdown() calls the underlying connection close method.
    """
    # Mock aiosqlite.connect
    mock_conn = AsyncMock()
    
    # We need aiosqlite.connect to be an AsyncMock so that awaiting it works
    # and returns our mock_conn
    with patch("common_core.database.aiosqlite.connect", new_callable=AsyncMock) as mock_connect:
        mock_connect.return_value = mock_conn
        
        service = DatabaseService("test_shutdown.db")
        await service.connect()
        
        # Verify connection was established
        assert service._connection is mock_conn
        
        # Call shutdown
        await service.shutdown()
        
        # Verify close was called on the connection
        mock_conn.close.assert_awaited_once()
        
        # Verify the service reference is cleared
        assert service._connection is None

@pytest.mark.asyncio
async def test_llm_client_aclose_deepseek():
    """
    Test that DeepSeekClient.aclose() calls the underlying resource cleanup.
    """
    with patch("nodes.strategies.ChatDeepSeek") as MockChatDeepSeek:
        mock_llm_instance = MockChatDeepSeek.return_value
        # Ensure the mock instance has an aclose method to be called
        mock_llm_instance.aclose = AsyncMock()
        
        # We need to mock environment variable for initialization
        with patch.dict("os.environ", {"DEEPSEEK_API_KEY": "dummy_key"}):
            client = DeepSeekClient()
            
            # Verify client.llm is our mock
            assert client.llm is mock_llm_instance
            
            # Call aclose
            await client.aclose()
            
            # Verify underlying resource cleanup was called
            # We assume the underlying resource cleanup is calling aclose on the llm object
            # or handling session cleanup.
            mock_llm_instance.aclose.assert_awaited_once()

@pytest.mark.asyncio
async def test_llm_client_aclose_qwen():
    """
    Test that QwenClient.aclose() calls the underlying resource cleanup.
    """
    with patch("nodes.strategies.ChatTongyi") as MockChatTongyi:
        mock_llm_instance = MockChatTongyi.return_value
        # Ensure the mock instance has an aclose method to be called
        mock_llm_instance.aclose = AsyncMock()
        
        # We need to mock environment variable for initialization
        with patch.dict("os.environ", {"DASHSCOPE_API_KEY": "dummy_key"}):
            client = QwenClient()
            
            # Verify client.llm is our mock
            assert client.llm is mock_llm_instance
            
            # Call aclose
            await client.aclose()
            
            # Verify underlying resource cleanup was called
            mock_llm_instance.aclose.assert_awaited_once()
