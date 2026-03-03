# Enhance Circuit Breaker Logic

## Why
Current `CircuitBreaker` implementation lacks fine-grained control over the `HALF_OPEN` state. It implicitly allows one request, but doesn't strictly enforce a configurable number of test requests. Additionally, while `LLMStrategy` instances have their own circuit breakers, we need to ensure that the configuration explicitly supports independent failure counting and that a failure in the `HALF_OPEN` state correctly resets the recovery timer.

## What Changes
- Add `half_open_sample_count` parameter to `CircuitBreaker` (default 1).
- Update `CircuitBreaker.allow_request` and `call` logic to respect this sample count in `HALF_OPEN` state.
- Ensure that if a request fails in `HALF_OPEN` state, the circuit breaker reverts to `OPEN` and resets the `last_failure_time` to restart the recovery timeout.
- Verify that `LLMStrategy` instantiates independent `CircuitBreaker` objects (already doing so, but will add tests to confirm isolation).

## Impact
- Affected files: `common_core/resilience.py`
- Affected tests: `tests/test_resilience.py`

## ADDED Requirements
### Requirement: Half-Open Sample Count
The `CircuitBreaker` SHALL accept a `half_open_sample_count` configuration (default 1) that determines how many requests are allowed in `HALF_OPEN` state to test recovery.

### Requirement: Recovery Reset on Failure
If a request fails while in `HALF_OPEN` state, the `CircuitBreaker` SHALL immediately revert to `OPEN` state and update `last_failure_time` to current time, effectively restarting the recovery timeout.

## MODIFIED Requirements
### Requirement: Allow Request Logic
`allow_request` SHALL return `True` only if state is `CLOSED` or (`OPEN` and timeout passed) or (`HALF_OPEN` and sample count not exceeded).
