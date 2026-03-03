# Refactor LLM Client Abstraction

## Why
Currently, `LLMStrategy` subclasses directly instantiate concrete LLM implementations (e.g., `ChatDeepSeek`, `ChatTongyi`). This violates the Dependency Inversion Principle (DIP). Changing the underlying model implementation requires changing the strategy logic. By introducing an `LLMClient` abstraction, strategies can depend on an interface, making it easier to swap or mock LLM providers without altering strategy code.

## What Changes
- Create `LLMClient` abstract base class with a `generate(messages, tools=None)` method.
- Implement `DeepSeekClient` inheriting from `LLMClient`.
- Implement `QwenClient` inheriting from `LLMClient`.
- Refactor `DeepSeekStrategy` to use `DeepSeekClient`.
- Refactor `QwenFlashStrategy` to use `QwenClient`.
- `RuleBasedStrategy` remains unchanged as it doesn't use an external LLM.

## Impact
- Affected files: `nodes/strategies.py`
- Affected tests: `tests/test_nodes_strategies.py`

## ADDED Requirements
### Requirement: LLMClient Interface
The system SHALL provide an abstract `LLMClient` class with a `generate` method.

### Requirement: Concrete Clients
The system SHALL provide `DeepSeekClient` and `QwenClient` implementations that wrap the respective LangChain chat models.

## MODIFIED Requirements
### Requirement: Strategy Implementation
`DeepSeekStrategy` and `QwenFlashStrategy` SHALL use their respective clients to generate responses instead of direct instantiation.
