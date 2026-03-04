import pytest
from unittest.mock import MagicMock, AsyncMock
from langchain_core.messages import HumanMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from nodes.chatbot import chat_bot

@pytest.fixture
def mock_strategies():
    mock_deepseek = MagicMock()
    mock_deepseek.name = "DeepSeek-Primary"
    mock_deepseek.aexecute = AsyncMock()

    mock_qwen = MagicMock()
    mock_qwen.name = "Qwen-Backup"
    mock_qwen.aexecute = AsyncMock()

    mock_rule = MagicMock()
    mock_rule.name = "RuleBased-Fallback"
    mock_rule.aexecute = AsyncMock()

    return [mock_deepseek, mock_qwen, mock_rule]

@pytest.mark.asyncio
async def test_chat_bot_strategies_config(mock_strategies):
    """Test that chat_bot uses strategies from config."""
    state = {"messages": [HumanMessage(content="Hello")]}
    config = RunnableConfig(configurable={"strategies": mock_strategies})
    
    mock_strategies[0].aexecute.return_value = AIMessage(content="DeepSeek Response")

    result = await chat_bot(state, config=config)

    assert result["messages"][0].content == "DeepSeek Response"
    mock_strategies[0].aexecute.assert_called_once()
    mock_strategies[1].aexecute.assert_not_called()

@pytest.mark.asyncio
async def test_chat_bot_missing_strategies_raises_error():
    """Test that chat_bot raises ValueError if strategies are missing in config."""
    state = {"messages": [HumanMessage(content="Hello")]}
    config = RunnableConfig(configurable={})
    
    with pytest.raises(ValueError, match="Strategies not configured"):
        await chat_bot(state, config=config)

@pytest.mark.asyncio
async def test_chat_bot_primary_fail_backup_success(mock_strategies):
    """Test fallback logic using injected strategies."""
    state = {"messages": [HumanMessage(content="Hello")]}
    config = RunnableConfig(configurable={"strategies": mock_strategies})
    
    mock_strategies[0].aexecute.side_effect = Exception("Primary failed")
    mock_strategies[1].aexecute.return_value = AIMessage(content="Backup Response")

    result = await chat_bot(state, config=config)

    assert result["messages"][0].content == "Backup Response"
    mock_strategies[0].aexecute.assert_called_once()
    mock_strategies[1].aexecute.assert_called_once()

@pytest.mark.asyncio
async def test_chat_bot_all_fail(mock_strategies):
    """Test all strategies fail."""
    state = {"messages": [HumanMessage(content="Hello")]}
    config = RunnableConfig(configurable={"strategies": mock_strategies})
    
    mock_strategies[0].aexecute.side_effect = Exception("Primary failed")
    mock_strategies[1].aexecute.side_effect = Exception("Backup failed")
    mock_strategies[2].aexecute.return_value = AIMessage(content="Fallback Response")

    result = await chat_bot(state, config=config)

    assert result["messages"][0].content == "Fallback Response"
    mock_strategies[0].aexecute.assert_called_once()
    mock_strategies[1].aexecute.assert_called_once()
    mock_strategies[2].aexecute.assert_called_once()
