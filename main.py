import os
import uuid
import asyncio
from graph import create_graph
from langchain_core.messages import HumanMessage
from dotenv import load_dotenv
from common_core.database import init_db, populate_test_data

# Load env
load_dotenv()

async def main():
    print("Initializing Order Bot...")
    # Init DB and populate with test data
    init_db()
    populate_test_data()
    
    # Create graph
    conn = None
    try:
        app, conn = await create_graph()
    except Exception as e:
        print(f"Error creating graph: {e}")
        return

    # Session ID
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}
    
    print(f"Session started. Thread ID: {thread_id}")
    print("Type 'quit' or 'exit' to stop.")
    
    while True:
        try:
            user_input = input("\nUser: ")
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
            
            # Print final state messages for debugging
            state = await app.aget_state(config)
            print("\n--- Final Messages State ---")
            for msg in state.values.get("messages", []):
                print(f"[{msg.type}]: {msg.content}")
                if hasattr(msg, 'tool_calls') and msg.tool_calls:
                    print(f"  Tool Calls: {msg.tool_calls}")
            print("----------------------------\n")


            
        except Exception as e:
            print(f"Error during execution: {e}")
            if "DASHSCOPE_API_KEY" not in os.environ:
                 print("Please set DASHSCOPE_API_KEY in .env file.")

    if conn:
        await conn.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("see you next time!")
    except RuntimeError as e:
        if str(e) == "Event loop is closed":
            pass
        else:
            raise
