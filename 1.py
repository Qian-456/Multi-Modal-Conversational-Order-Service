import asyncio
from typing_extensions import TypedDict, Annotated
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langchain_community.chat_models import ChatTongyi
from langchain_core.messages import HumanMessage, AIMessage


# 状态定义（messages 累积）
class State(TypedDict):
    messages: Annotated[list, "add_messages"]  # reducer 追加消息

# 简单 agent graph
def llm_node(state):
    model = ChatTongyi(model_name="qwen-flash", streaming=True)  # 启用 token 流
    return {"messages": [model.invoke(state["messages"])]}

graph = StateGraph(State)
graph.add_edge(START, "llm")
graph.add_node("llm", llm_node)
graph.add_edge("llm", END)

# 编译（带 checkpointer）
checkpointer = MemorySaver()
app = graph.compile(checkpointer=checkpointer)

async def stream_demo():
    config = {"configurable": {"thread_id": "demo-thread"}}  # 持久化线程

    print("=== astream_events Demo (v1) ===")
    inputs = {"messages": [HumanMessage(content="解释 LangGraph 流式事件")]}

    # 流事件：实时 tokens + 元数据
    async for event in app.astream_events(inputs, config=config, version="v1"):
        # 过滤事件类型
        if event["event"] == "on_chat_model_start":
            print(f"🚀 开始: {event['name']}")
        elif event["event"] == "on_chat_model_stream":
            chunk = event["data"]["chunk"]
            print(f"{chunk.content}", end="", flush=True)
        elif event["event"] == "on_chat_model_end":
            output = event['data'].get('output')
            if output and hasattr(output, 'content'):
                print(f"\n✅ 结束: {output.content[:50]}...")
            else:
                print(f"\n✅ 结束: {output}")
        elif event["event"] == "on_chain_end":
            print(f"\n🔗 链结束: {event['name']}")


    # print("\n=== 对比：基本 astream (状态更新) ===")
    # # 基本流：节点级更新
    # async for chunk in app.astream(inputs, config, stream_mode="updates"):
    #     for node, update in chunk.items():
    #         print(f"节点 {node}: {update}")

asyncio.run(stream_demo())