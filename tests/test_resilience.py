import pytest
import time
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from common_core.resilience import CircuitBreaker, ResilienceManager, with_retry, with_timeout, with_aretry, with_atimeout, CircuitBreakerOpenException

# ... existing tests ...
class TestCircuitBreaker:
    def test_initial_state_closed(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=1)
        assert cb.state == "CLOSED"

    def test_open_state_after_failures(self):
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=1)
        
        # Simulate failures
        cb.record_failure()
        assert cb.state == "CLOSED"
        
        cb.record_failure()
        assert cb.state == "OPEN"

    def test_circuit_breaker_blocks_execution(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=10)
        cb.record_failure()
        assert cb.state == "OPEN"
        
        with pytest.raises(CircuitBreakerOpenException):
            cb.call(lambda: "success")

    def test_recovery_timeout(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1)
        cb.record_failure()
        assert cb.state == "OPEN"
        
        time.sleep(0.2)
        # Should allow one call (HALF-OPEN)
        result = cb.call(lambda: "success")
        assert result == "success"
        assert cb.state == "CLOSED"

    def test_half_open_sample_count(self):
        # Configure to require 2 successes in HALF_OPEN
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.1, half_open_sample_count=2)
        cb.record_failure()
        assert cb.state == "OPEN"
        
        time.sleep(0.2)
        
        # 1st success: Still HALF_OPEN
        cb.call(lambda: "success")
        assert cb.state == "HALF_OPEN"
        assert cb.half_open_success_count == 1
        
        # 2nd success: CLOSED
        cb.call(lambda: "success")
        assert cb.state == "CLOSED"
        assert cb.half_open_success_count == 0

    def test_failure_in_half_open_resets_timer(self):
        cb = CircuitBreaker(failure_threshold=1, recovery_timeout=0.5)
        cb.record_failure()
        assert cb.state == "OPEN"
        
        time.sleep(0.6)
        
        # Enter HALF_OPEN but fail
        try:
            cb.call(lambda: (_ for _ in ()).throw(Exception("fail")))
        except Exception:
            pass
            
        assert cb.state == "OPEN"
        
        # Immediate retry should fail because timer reset
        assert cb.allow_request() is False
        
        # Wait again and succeed
        time.sleep(0.6)
        cb.call(lambda: "success")
        assert cb.state == "CLOSED"

    def test_independent_instances(self):
        cb1 = CircuitBreaker(failure_threshold=1)
        cb2 = CircuitBreaker(failure_threshold=1)
        
        cb1.record_failure()
        assert cb1.state == "OPEN"
        assert cb2.state == "CLOSED"

    @pytest.mark.asyncio
    async def test_acall_success(self):
        cb = CircuitBreaker(failure_threshold=1)
        async def async_success():
            return "success"
        
        result = await cb.acall(async_success)
        assert result == "success"
        assert cb.state == "CLOSED"

    @pytest.mark.asyncio
    async def test_acall_failure(self):
        cb = CircuitBreaker(failure_threshold=1)
        async def async_fail():
            raise ValueError("fail")
        
        with pytest.raises(ValueError):
            await cb.acall(async_fail)
        
        assert cb.state == "OPEN"

class TestResilienceManager:
    def setup_method(self):
        ResilienceManager.reset()

    def teardown_method(self):
        ResilienceManager.reset()

    def test_singleton_behavior(self):
        cb1 = ResilienceManager.get_or_create_circuit_breaker("test_strategy")
        cb2 = ResilienceManager.get_or_create_circuit_breaker("test_strategy")
        
        assert cb1 is cb2
        
    def test_persistence_across_calls(self):
        cb1 = ResilienceManager.get_or_create_circuit_breaker("persist_test", failure_threshold=1)
        cb1.record_failure()
        assert cb1.state == "OPEN"
        
        # Retrieve again, should still be OPEN
        cb2 = ResilienceManager.get_or_create_circuit_breaker("persist_test")
        assert cb2.state == "OPEN"
        assert cb2 is cb1

    def test_separate_breakers_for_different_names(self):
        cb1 = ResilienceManager.get_or_create_circuit_breaker("strategy_A")
        cb2 = ResilienceManager.get_or_create_circuit_breaker("strategy_B")
        
        assert cb1 is not cb2
        
        cb1.record_failure()
        # Assume threshold is default 3, so not open yet, but failure count increased
        assert cb1.failure_count == 1
        assert cb2.failure_count == 0

class TestRetry:
    def test_retry_success(self):
        mock_func = MagicMock(return_value="success")
        decorated = with_retry(max_retries=3)(mock_func)
        assert decorated() == "success"
        assert mock_func.call_count == 1

    def test_retry_failure_then_success(self):
        mock_func = MagicMock(side_effect=[ValueError("fail"), "success"])
        decorated = with_retry(max_retries=3, base_delay=0.1)(mock_func)
        assert decorated() == "success"
        assert mock_func.call_count == 2

    def test_retry_max_retries_exceeded(self):
        mock_func = MagicMock(side_effect=ValueError("fail"))
        decorated = with_retry(max_retries=2, base_delay=0.1)(mock_func)
        with pytest.raises(ValueError):
            decorated()
        assert mock_func.call_count == 3  # Initial + 2 retries

class TestAsyncRetry:
    @pytest.mark.asyncio
    async def test_aretry_success(self):
        mock_func = AsyncMock(return_value="success")
        decorated = with_aretry(max_retries=3)(mock_func)
        assert await decorated() == "success"
        assert mock_func.call_count == 1

    @pytest.mark.asyncio
    async def test_aretry_failure_then_success(self):
        mock_func = AsyncMock(side_effect=[ValueError("fail"), "success"])
        decorated = with_aretry(max_retries=3, base_delay=0.01)(mock_func)
        assert await decorated() == "success"
        assert mock_func.call_count == 2

class TestTimeout:
    def test_timeout_exceeded(self):
        def slow_func():
            time.sleep(0.2)
            return "done"
            
        decorated = with_timeout(seconds=0.1)(slow_func)
        with pytest.raises(TimeoutError):
            decorated()

    def test_timeout_not_exceeded(self):
        def fast_func():
            return "done"
            
        decorated = with_timeout(seconds=1.0)(fast_func)
        assert decorated() == "done"

class TestAsyncTimeout:
    @pytest.mark.asyncio
    async def test_atimeout_exceeded(self):
        async def slow_func():
            await asyncio.sleep(0.2)
            return "done"
            
        decorated = with_atimeout(seconds=0.1)(slow_func)
        with pytest.raises(TimeoutError):
            await decorated()

    @pytest.mark.asyncio
    async def test_atimeout_not_exceeded(self):
        async def fast_func():
            return "done"
            
        decorated = with_atimeout(seconds=1.0)(fast_func)
        assert await decorated() == "done"
