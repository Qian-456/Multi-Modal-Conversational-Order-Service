import logging
from typing import List, Dict, Any, Optional
from langchain_core.messages import BaseMessage, AIMessage
from langchain_core.runnables import RunnableConfig
from langgraph.prebuilt import ToolNode
from tools import query_order
from .strategies import DeepSeekStrategy, QwenFlashStrategy, RuleBasedStrategy

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Define tools
tools = [query_order]
tool_node = ToolNode(tools)

async def chat_bot(state: Dict[str, Any], config: Optional[RunnableConfig] = None) -> Dict[str, List[BaseMessage]]:
    """
    Async Chat bot node that invokes the LLM using a resilient strategy pattern.
    It iterates through a list of strategies (Primary -> Backup -> Fallback).
    
    Args:
        state: The current state of the graph.
        config: The RunnableConfig containing callbacks for streaming.
    """
    # Initialize strategies
    # In a production app, these might be singletons or injected
    strategies = [
        DeepSeekStrategy(),   # Primary: DeepSeek
        QwenFlashStrategy(),  # Backup: Qwen-3.5-Flash
        RuleBasedStrategy()   # Fallback: Static response
    ]
    
    messages = state.get('messages', [])
    
    for strategy in strategies:
        try:
            logger.info(f"Attempting strategy: {strategy.name}")
            # Use async execute and pass config
            response = await strategy.aexecute(messages, tools=tools, config=config)
            
            if response:
                logger.info(f"Strategy {strategy.name} succeeded.")
                return {"messages": [response]}
                
        except Exception as e:
            logger.warning(f"Strategy {strategy.name} failed with error: {e}")
            # Continue to the next strategy
            continue
            
    # This part should theoretically be unreachable because RuleBasedStrategy shouldn't fail
    # But as a final safety net:
    return {"messages": [AIMessage(content="I apologize, but all my connection attempts failed. Please check your network or try again later.")]}
