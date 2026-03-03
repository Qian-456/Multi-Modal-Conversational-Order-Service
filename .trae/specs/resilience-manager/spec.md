# Resilience Manager Spec

## Why
Currently, `CircuitBreaker` instances are created within the `LLMStrategy` instances. Since `LLMStrategy` instances are re-initialized on every `chat_bot` node execution (as they are local variables in the function), the circuit breaker state is lost between requests. This prevents the circuit breaker from effectively tracking failures across multiple user interactions.

## What Changes
- Create a `ResilienceManager` singleton class in `common_core/resilience.py`.
- `ResilienceManager` will maintain a registry of `CircuitBreaker` instances keyed by strategy name.
- Update `LLMStrategy` to retrieve its `CircuitBreaker` from `ResilienceManager` instead of creating a new one.
- Ensure `ResilienceManager` provides a way to get or create a circuit breaker with specific configurations.

## Impact
- Affected files: `common_core/resilience.py`, `nodes/strategies.py`
- Affected tests: `tests/test_resilience.py`, `tests/test_nodes_strategies.py`

## ADDED Requirements
### Requirement: ResilienceManager Singleton
The system SHALL provide a `ResilienceManager` class that acts as a singleton (or module-level registry) to store `CircuitBreaker` instances.

### Requirement: Get or Create Logic
The `ResilienceManager` SHALL provide a method `get_circuit_breaker(name, config)` that returns an existing breaker if it exists for the given name, or creates and stores a new one if it doesn't.

## MODIFIED Requirements
### Requirement: Strategy Circuit Breaker Lifecycle
`LLMStrategy` SHALL obtain its `CircuitBreaker` instance from `ResilienceManager` using its unique strategy name. This ensures the circuit breaker persists across multiple instantiations of the strategy class.
