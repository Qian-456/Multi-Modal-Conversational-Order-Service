from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from nodes import chat_bot, tool_node
from state import AgentState
import sqlite3
import aiosqlite

async def create_graph(db_path="checkpoints.db"):
    """
    Create and compile the LangGraph workflow with async checkpointer.
    """
    builder = StateGraph(AgentState)
    
    # Add nodes
    builder.add_node("chat_bot", chat_bot)
    builder.add_node("tools", tool_node)
    
    # Define edges
    def route_tools(state):
        messages = state['messages']
        last_message = messages[-1]
        if last_message.tool_calls:
            return "tools"
        return END
    
    builder.add_conditional_edges("chat_bot", route_tools, {"tools": "tools", END: END})
    builder.add_edge("tools", "chat_bot")
    
    builder.set_entry_point("chat_bot")
    
    # Setup async checkpointer
    conn = await aiosqlite.connect(db_path)
    memory = AsyncSqliteSaver(conn)
    
    graph = builder.compile(checkpointer=memory)
    return graph, conn
