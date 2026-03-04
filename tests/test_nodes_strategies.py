import pytest
import os
from unittest.mock import MagicMock, patch, AsyncMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from nodes.strategies import DeepSeekStrategy, QwenFlashStrategy, DeepSeekClient, QwenClient, RuleBasedStrategy, LLMClient
from unittest.mock import patch, MagicMock

# Test Strategy Implementation (Unit test with Mock Client)
class TestStrategyInvoke:
    @pytest.mark.asyncio
    async def test_deepseek_strategy_uses_client_async(self):
        mock_client = MagicMock()
        mock_client.agenerate = AsyncMock(return_value=AIMessage(content="Client Success"))
        
        strategy = DeepSeekStrategy(client=mock_client)
        result = await strategy.ainvoke([HumanMessage(content="hi")], tools=[])
        
        assert result.content == "Client Success"
        mock_client.agenerate.assert_called_once()

    @pytest.mark.asyncio
    async def test_qwen_strategy_uses_client_async(self):
        mock_client = MagicMock()
        mock_client.agenerate = AsyncMock(return_value=AIMessage(content="Client Success"))
        
        strategy = QwenFlashStrategy(client=mock_client)
        result = await strategy.ainvoke([HumanMessage(content="hi")], tools=[])
        
        assert result.content == "Client Success"
        mock_client.agenerate.assert_called_once()

    def test_deepseek_strategy_requires_client(self):
        """Test that DeepSeekStrategy creates a client if not provided."""
        # Mock environment variable to avoid ValueError
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "test"}):
            with patch("nodes.strategies.ChatDeepSeek"):
                strategy = DeepSeekStrategy()
                assert strategy.client is not None

    def test_qwen_strategy_requires_client(self):
        """Test that QwenFlashStrategy creates a client if not provided."""
        # Mock environment variable to avoid ValueError
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "test"}):
             with patch("nodes.strategies.ChatTongyi"):
                strategy = QwenFlashStrategy()
                assert strategy.client is not None

# Test Clients (Unit test mocking LangChain models)
class TestClients:
    @pytest.mark.asyncio
    @patch('nodes.strategies.ChatDeepSeek')
    async def test_deepseek_client_async(self, MockChatDeepSeek):
        with patch.dict(os.environ, {"DEEPSEEK_API_KEY": "dummy"}):
            client = DeepSeekClient()
            mock_llm = MockChatDeepSeek.return_value
            mock_llm.ainvoke = AsyncMock(return_value=AIMessage(content="LLM Success"))
            
            result = await client.agenerate([HumanMessage(content="hi")])
            assert result.content == "LLM Success"

    @pytest.mark.asyncio
    @patch('nodes.strategies.ChatTongyi')
    async def test_qwen_client_async(self, MockChatTongyi):
        with patch.dict(os.environ, {"DASHSCOPE_API_KEY": "dummy"}):
            client = QwenClient()
            mock_llm = MockChatTongyi.return_value
            mock_llm.ainvoke = AsyncMock(return_value=AIMessage(content="LLM Success"))
            
            # Create a mock config
            config = RunnableConfig(callbacks=[])
            
            result = await client.agenerate([HumanMessage(content="hi")], config=config)
            assert result.content == "LLM Success"
            
            # Verify ainvoke was called with config
            # args[0] is messages, kwargs['config'] should be our config
            call_kwargs = mock_llm.ainvoke.call_args.kwargs
            assert call_kwargs['config'] == config
