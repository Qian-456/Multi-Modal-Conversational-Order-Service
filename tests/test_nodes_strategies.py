import pytest
import os
from unittest.mock import MagicMock, patch, AsyncMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from nodes.chatbot import chat_bot
from nodes.strategies import DeepSeekStrategy, QwenFlashStrategy, DeepSeekClient, QwenClient

# Test ChatBot flow (Integration style mocking strategies)
@pytest.fixture
def mock_strategies():
    with patch('nodes.chatbot.DeepSeekStrategy') as MockDeepSeek, \
         patch('nodes.chatbot.QwenFlashStrategy') as MockQwen, \
         patch('nodes.chatbot.RuleBasedStrategy') as MockRule:
        
        deepseek_instance = MockDeepSeek.return_value
        qwen_instance = MockQwen.return_value
        rule_instance = MockRule.return_value
        
        deepseek_instance.name = "DeepSeek-Primary"
        qwen_instance.name = "Qwen-Backup"
        rule_instance.name = "RuleBased-Fallback"
        
        yield deepseek_instance, qwen_instance, rule_instance

@pytest.mark.asyncio
async def test_chat_bot_primary_success(mock_strategies):
    deepseek, qwen, rule = mock_strategies
    # Mock async execute
    deepseek.aexecute = AsyncMock(return_value=AIMessage(content="DeepSeek Response"))
    
    state = {"messages": [HumanMessage(content="Hello")]}
    result = await chat_bot(state)
    
    assert result["messages"][0].content == "DeepSeek Response"
    deepseek.aexecute.assert_called_once()
    qwen.aexecute.assert_not_called()

@pytest.mark.asyncio
async def test_chat_bot_primary_fail_backup_success(mock_strategies):
    deepseek, qwen, rule = mock_strategies
    deepseek.aexecute = AsyncMock(side_effect=Exception("API Error"))
    qwen.aexecute = AsyncMock(return_value=AIMessage(content="Qwen Response"))
    
    state = {"messages": [HumanMessage(content="Hello")]}
    result = await chat_bot(state)
    
    assert result["messages"][0].content == "Qwen Response"
    deepseek.aexecute.assert_called_once()
    qwen.aexecute.assert_called_once()

@pytest.mark.asyncio
async def test_chat_bot_all_fail(mock_strategies):
    deepseek, qwen, rule = mock_strategies
    deepseek.aexecute = AsyncMock(side_effect=Exception("API Error 1"))
    qwen.aexecute = AsyncMock(side_effect=Exception("API Error 2"))
    rule.aexecute = AsyncMock(return_value=AIMessage(content="Fallback Response"))
    
    state = {"messages": [HumanMessage(content="Hello")]}
    result = await chat_bot(state)
    
    assert result["messages"][0].content == "Fallback Response"
    deepseek.aexecute.assert_called_once()
    qwen.aexecute.assert_called_once()
    rule.aexecute.assert_called_once()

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
