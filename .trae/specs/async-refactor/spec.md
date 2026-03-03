# Async Refactor Spec

## Why
Currently, the system uses synchronous LLM calls (`invoke`) wrapped in `ThreadPoolExecutor` for timeout control. This thread isolation breaks LangChain's context propagation, causing `astream_events` in the main loop to miss streaming token events. To support true streaming and proper context handling, the entire call stack needs to be migrated to Python's `async`/`await` pattern.

## What Changes
- **Resilience Utilities**:
    - Update `common_core/resilience.py`:
        - `CircuitBreaker.call` -> `acall` (async).
        - `with_retry` -> `with_aretry` (async).
        - `with_timeout` -> `with_atimeout` (using `asyncio.wait_for`).
- **LLM Clients**:
    - Update `nodes/strategies.py`:
        - `LLMClient.generate` -> `agenerate`.
        - `DeepSeekClient` and `QwenClient` to use `llm.ainvoke` (asynchronous invoke).
- **Strategies**:
    - Update `nodes/strategies.py`:
        - `LLMStrategy.execute` -> `aexecute`.
        - `LLMStrategy.invoke` -> `ainvoke`.
- **Nodes**:
    - Update `nodes/chatbot.py`:
        - `chat_bot` function -> `async def chat_bot`.
        - Use `await strategy.aexecute(...)`.

## Impact
- **Affected files**: 
    - `common_core/resilience.py`
    - `nodes/strategies.py`
    - `nodes/chatbot.py`
    - `tests/test_resilience.py`
    - `tests/test_nodes_strategies.py`
- **Breaking Changes**: All internal interfaces will become asynchronous. This is compatible with LangGraph (which supports async nodes), but requires ensuring `main.py`'s graph execution is properly awaited (it already uses `astream_events`, so it should be fine).

## ADDED Requirements
### Requirement: Async Resilience
The system SHALL provide async versions of resilience decorators (`with_aretry`, `with_atimeout`) that use native `asyncio` features instead of threading.

### Requirement: Async LLM Invocation
All LLM interactions SHALL use `ainvoke` to preserve LangChain callbacks and context for streaming.

## MODIFIED Requirements
### Requirement: ChatBot Execution
The `chat_bot` node SHALL be an `async` function and await strategy execution.
