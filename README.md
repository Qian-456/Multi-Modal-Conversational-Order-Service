# Multi-Modal Conversational Order Service (LangGraph Workflow)

This project implements a conversational order inquiry bot using LangGraph, DashScope (Tongyi Qianwen), and DeepSeek. It features a robust, resilient architecture with stateful workflow, tool execution, session persistence, and advanced error handling strategies.

## Key Features

- **LangGraph Workflow**: Utilizes a graph-based architecture with `AgentState` for managing conversation flow.
- **Multi-LLM Strategy**: Implements a fallback strategy pattern:
  1.  **Primary**: DeepSeek (`deepseek-chat`)
  2.  **Backup**: Qwen (`qwen-flash`) via DashScope
  3.  **Fallback**: Static rule-based response
- **Resilience**: 
  - **Circuit Breaker**: Prevents cascading failures by temporarily disabling failing services.
  - **Retry with Exponential Backoff**: Automatically retries failed API calls.
  - **Timeout Control**: Enforces strict time limits on LLM calls to prevent hanging.
- **Async & Streaming**: Fully asynchronous architecture supporting real-time token streaming for a better user experience.
- **Tool Execution**: Includes a `query_order` tool to fetch order details from a local SQLite database.
- **Session Persistence**: Manages session state using `AsyncSqliteSaver`.

## Architecture

The workflow consists of the following nodes:
1.  **chat_bot**: An async LLM node that processes user input. It uses `ResilienceManager` to handle LLM calls safely and decides whether to call a tool or respond directly.
2.  **tools** (`ToolNode`): Executes the requested tool (e.g., `query_order`) and returns the result to the `chat_bot`.

### Resilience Layer
- **ResilienceManager**: A singleton that manages the lifecycle of `CircuitBreaker` instances, ensuring state persistence across different request cycles.
- **Decorators**: `with_aretry` and `with_atimeout` provide granular control over function execution.

## Setup

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Configuration**:
    - Copy `.env.example` to `.env`.
    - Set your API keys in `.env`:
      ```
      DASHSCOPE_API_KEY=your_qwen_key
      DEEPSEEK_API_KEY=your_deepseek_key
      ```

3.  **Run Tests**:
    ```bash
    pytest
    ```

4.  **Run the Bot**:
    ```bash
    python main.py
    ```

## Database

The project uses a local SQLite database (`orders.db`). The `common_core/database.py` module handles initialization and connection. A helper function `populate_test_data` injects sample orders for testing.
