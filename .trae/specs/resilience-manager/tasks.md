# Tasks
- [x] Task 1: Create ResilienceManager in `common_core/resilience.py`.
  - [x] SubTask 1.1: Define `ResilienceManager` class with a registry (dict) of circuit breakers.
  - [x] SubTask 1.2: Implement `get_or_create_circuit_breaker(name, **kwargs)` method.
  - [x] SubTask 1.3: Implement `reset(name=None)` method for clearing/resetting breakers (useful for testing).
- [x] Task 2: Update LLMStrategy to use ResilienceManager.
  - [x] SubTask 2.1: Update `LLMStrategy.__init__` in `nodes/strategies.py` to use `ResilienceManager.get_or_create_circuit_breaker(self.name, ...)`.
- [x] Task 3: Update and Add Tests.
  - [x] SubTask 3.1: Add `TestResilienceManager` in `tests/test_resilience.py` to verify singleton behavior and registry persistence.
  - [x] SubTask 3.2: Verify that repeated calls to `LLMStrategy` reuse the same breaker state.
