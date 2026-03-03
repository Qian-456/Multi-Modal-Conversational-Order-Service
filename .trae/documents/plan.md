# Plan: Enhance ChatBot with Resilience and Strategies

## Objective

Refactor `nodes.py` into a modular structure and enhance the `chat_bot` node with a resilient strategy pattern.
The new architecture will support:

1. **Multiple Strategies**:

   * **Primary**: `deepseek-chat` (via OpenAI compatible API).

   * **Backup**: `qwen3.5-flash` (via DashScope/Tongyi).

   * **Fallback**: Rule-based static response.
2. **Resilience**: Timeout, Retry with Exponential Backoff, and Circuit Breaker.
3. **Refactoring**: Split `nodes.py` into a `nodes/` directory.

## Steps

### 1. Create Resilience Utilities

Create `common_core/resilience.py`:

* **`CircuitBreaker`**:

  * States: CLOSED, OPEN, HALF\_OPEN.

  * Configurable failure threshold and reset timeout.

* **`with_retry`**:

  * Implements exponential backoff (e.g., 1s, 2s, 4s).

  * Configurable max retries.

* **`with_timeout`**:

  * Raises `TimeoutError` if execution exceeds limit.

### 2. Refactor Nodes Structure

* Create directory `nodes/`.

* Create `nodes/__init__.py`.

* Create `nodes/strategies.py`:

  * Define `LLMStrategy` abstract base class.

  * Implement `DeepSeekStrategy` (Primary).

  * Implement `QwenFlashStrategy` (Backup).

  * Implement `RuleBasedStrategy` (Fallback).

* Create `nodes/chatbot.py`:

  * Implement `chat_bot` node function.

  * Initialize strategies list.

  * Iterate strategies with resilience wrappers.

### 3. Update Graph Definition

* Update `graph.py` to import `chat_bot` and other nodes from the new `nodes/` package.

### 4. Update Configuration

* Update `.env` and `.env.example`:

  * `DEEPSEEK_API_KEY`

  * `DASHSCOPE_API_KEY` (for Qwen)

  * Resilience configs (timeout, max\_retries).

### 5. Testing

* Create tests for resilience utilities.

* Create tests for strategies (mocking API calls).

* Verify end-to-end flow with simulated failures.

