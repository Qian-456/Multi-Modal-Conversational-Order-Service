from langgraph.graph import StateGraph, END
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from nodes import chat_bot, tool_node
from state import AgentState
import sqlite3
import aiosqlite
from common_core.resilience import ResilienceManager, with_aretry, with_atimeout, CircuitBreakerOpenException
from common_core.database import get_db_service

async def create_graph():
    """
    Create and compile the LangGraph workflow with async checkpointer.
    
    Uses DatabaseService for connection management.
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
    # We use a specific circuit breaker for DB connection in graph setup context
    circuit_breaker = ResilienceManager.get_or_create_circuit_breaker("db-connect")
    
    @with_aretry(max_retries=3, base_delay=1)
    @with_atimeout(seconds=5)
    async def _get_db_connection():
        # Use the central DatabaseService to get the connection
        # This ensures we use the same connection pool/manager
        service = get_db_service()
        return await service.get_connection()

    try:
        conn = await circuit_breaker.acall(_get_db_connection)
    except CircuitBreakerOpenException:
        print("The system database is currently abnormal. Please check its status or try again later.")
        # If DB is down, we can't save state.
        raise

    memory = AsyncSqliteSaver(conn)
    
    graph = builder.compile(checkpointer=memory)
    return graph, conn
