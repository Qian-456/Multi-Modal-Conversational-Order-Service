import pytest
from unittest.mock import MagicMock, patch, AsyncMock
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from state import AgentState
from common_core.database import init_db, insert_test_order
import os
import asyncio

from graph import create_graph

@pytest.mark.asyncio
async def test_graph_flow_tool_call():
    # Setup DB
    db_file = "orders.db"
    if os.path.exists(db_file):
        os.remove(db_file)
    init_db(db_file)
    insert_test_order(db_file, "123", "shipped", "apple")

    # Mock Strategy
    mock_strategy = MagicMock()
    mock_strategy.name = "MockDeepSeek"
    
    # First response: Tool Call
    tool_call_msg = AIMessage(content="", tool_calls=[{"name": "query_order", "args": {"order_id": "123"}, "id": "call_1"}])
    # Second response: Final Answer
    final_msg = AIMessage(content="Order is shipped.")
    
    # The aexecute method is called by chat_bot (async)
    mock_strategy.aexecute = AsyncMock(side_effect=[tool_call_msg, final_msg])

    app, conn = await create_graph(db_path=":memory:")
    
    inputs = {"messages": [HumanMessage(content="Check order 123")]}
    # Inject mock strategy into config
    config = {"configurable": {"thread_id": "test_thread", "strategies": [mock_strategy]}}
    
    result = await app.ainvoke(inputs, config=config)
    
    messages = result["messages"]
    # Check flow
    assert len(messages) >= 4
    assert isinstance(messages[1], AIMessage)
    assert messages[1].tool_calls[0]["name"] == "query_order"
    assert isinstance(messages[2], ToolMessage)
    assert "shipped" in messages[2].content
    assert messages[-1].content == "Order is shipped."
    
    await conn.close()
    
    # Clean up
    if os.path.exists(db_file):
        os.remove(db_file)

@pytest.mark.asyncio
async def test_graph_flow_direct_answer():
    # Mock Strategy
    mock_strategy = MagicMock()
    mock_strategy.name = "MockDeepSeek"
    # Mock async execute
    mock_strategy.aexecute = AsyncMock(return_value=AIMessage(content="Hello there!"))

    app, conn = await create_graph(db_path=":memory:")
    inputs = {"messages": [HumanMessage(content="Hi")]}
    # Inject mock strategy into config
    config = {"configurable": {"thread_id": "test_thread_2", "strategies": [mock_strategy]}}
    
    result = await app.ainvoke(inputs, config=config)
    
    messages = result["messages"]
    assert len(messages) == 2
    assert messages[-1].content == "Hello there!"
    
    await conn.close()
