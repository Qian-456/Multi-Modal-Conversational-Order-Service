# Tasks
- [x] Task 1: Create LLMClient abstraction and implementations in `nodes/strategies.py`.
  - [x] SubTask 1.1: Define `LLMClient` abstract base class.
  - [x] SubTask 1.2: Implement `DeepSeekClient`.
  - [x] SubTask 1.3: Implement `QwenClient`.
- [x] Task 2: Refactor Strategies to use Clients.
  - [x] SubTask 2.1: Update `DeepSeekStrategy` to use `DeepSeekClient`.
  - [x] SubTask 2.2: Update `QwenFlashStrategy` to use `QwenClient`.
- [x] Task 3: Update Tests.
  - [x] SubTask 3.1: Update `tests/test_nodes_strategies.py` to mock `LLMClient` instead of direct LLM classes if necessary, or ensure existing tests pass with the new structure.
