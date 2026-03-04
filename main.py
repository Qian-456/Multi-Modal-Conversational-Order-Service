import os
import uuid
import asyncio
import sys
from aioconsole import ainput
from graph import create_graph
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
from common_core.database import get_db_service
from common_core.service_container import create_strategies, get_service_manager
from common_core.logger import logger

# Load env
load_dotenv()

async def main():
    logger.info("Initializing Order Bot...")
    # Init DB and populate with test data
    db_service = get_db_service()
    await db_service.init_db()
    await db_service.populate_test_data()
    
    # Initialize strategies
    strategies = create_strategies()
    
    # Create graph
    try:
        app, _ = await create_graph()
    except Exception as e:
        logger.error(f"Error creating graph: {e}")
        return

    # Session ID
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id, "strategies": strategies}}
    
    logger.info(f"Session started. Thread ID: {thread_id}")
    print("Type 'quit' or 'exit' to stop.")
    
    try:
        while True:
            try:
                # Use ainput for non-blocking input
                user_input = await ainput("\nUser: ")
            except EOFError:
                break

            if user_input.lower() in ["quit", "exit"]:
                break
                
            # Add user message to state
            inputs = {"messages": [HumanMessage(content=user_input)]}
            
            try:
                # Token Streaming Logic
                last_node = None
                
                async for event in app.astream_events(inputs, config=config, version="v1"):
                    kind = event["event"]
                    
                    # Chat Model Stream
                    if kind == "on_chat_model_start":
                        print()
                        print("Bot: ", end="", flush=True)
                    
                    elif kind == "on_chat_model_stream":
                        content = event["data"]["chunk"].content
                        if content:
                            print(content, end="", flush=True)
                    
                    elif kind == "on_chat_model_end":
                        print()
                            
                    # Tool Start
                    elif kind == "on_tool_start":
                        print() 
                        print(f"Bot (Tool Call): {event['name']}")

                    # Tool End
                    elif kind == "on_tool_end":
                        print()
                        
                        # Check if output is a dict and has 'content', or just string
                        output = event['data'].get('output')
                        if output:
                            if hasattr(output, 'content'):
                                print(f"Bot (Tool Output): {output.content}")
                            else:
                                print(f"Bot (Tool Output): {output}")
                        print() # Extra newline after tool output

                    # Node Transitions (to handle blank lines between distinct messages)
                    elif kind == "on_chain_end":
                        if event["name"] == "LangGraph":
                            print()
                
            except asyncio.CancelledError:
                print("\nOperation cancelled.")
                break
            except Exception as e:
                logger.error(f"Error during execution: {e}")
                if "DASHSCOPE_API_KEY" not in os.environ:
                     logger.error("Please set DASHSCOPE_API_KEY in .env file.")
    finally:
        # Graceful shutdown
        service_manager = get_service_manager()
        await service_manager.shutdown_services()
        
        # Shutdown DB service (closes connection)
        await db_service.shutdown()
        # conn is managed by db_service, so no need to close it manually

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nSee you next time!")
    except RuntimeError as e:
        if str(e) == "Event loop is closed":
            pass
        else:
            raise
