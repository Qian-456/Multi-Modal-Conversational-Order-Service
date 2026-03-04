import time
import functools
import logging
import asyncio
from typing import Dict, Optional
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError

from .config import settings
from .logger import logger

class CircuitBreakerOpenException(Exception):
    """Exception raised when the circuit breaker is open."""
    pass

class CircuitBreaker:
    """
    A simple Circuit Breaker implementation.
    States: CLOSED, OPEN, HALF_OPEN.
    """
    def __init__(self, failure_threshold=3, recovery_timeout=30, half_open_sample_count=1):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_sample_count = half_open_sample_count
        self.failure_count = 0
        self.last_failure_time = 0
        self.state = "CLOSED"  
        self.half_open_success_count = 0 # Track successes in HALF_OPEN

    def record_failure(self):
        """Record a failure and update state."""
        self.last_failure_time = time.time()
        
        if self.state == "HALF_OPEN":
            # If failed in HALF_OPEN, immediately revert to OPEN and restart timer
            self.state = "OPEN"
            self.half_open_success_count = 0
            logger.warning("Circuit Breaker request failed in HALF_OPEN state. Reverting to OPEN.")
            return

        self.failure_count += 1
        if self.failure_count >= self.failure_threshold:
            self.state = "OPEN"
            logger.warning(f"Circuit Breaker opened after {self.failure_count} failures.")

    def record_success(self):
        """Record a success and reset state."""
        if self.state == "HALF_OPEN":
            self.half_open_success_count += 1
            if self.half_open_success_count >= self.half_open_sample_count:
                self.failure_count = 0
                self.state = "CLOSED"
                self.half_open_success_count = 0
                logger.info("Circuit Breaker closed after successful probe(s).")
            else:
                logger.info(f"Circuit Breaker HALF_OPEN success {self.half_open_success_count}/{self.half_open_sample_count}")
        elif self.state == "CLOSED":
            # Reset failure count in CLOSED state to prevent drift
            self.failure_count = 0

    def allow_request(self):
        """Check if a request is allowed."""
        if self.state == "CLOSED":
            return True
        
        if self.state == "OPEN":
            # Check if recovery timeout has passed
            if time.time() - self.last_failure_time <= self.recovery_timeout:
                return False
            
            # Timeout passed, transition to HALF_OPEN
            self.state = "HALF_OPEN"
            self.half_open_success_count = 0
            logger.info("Circuit Breaker entering HALF_OPEN state.")
            return True
        
        # HALF_OPEN state logic
        if self.state == "HALF_OPEN":
            # Allow requests to probe service availability
            return True 
        
        return False

    def call(self, func, *args, **kwargs):
        """Execute the function if allowed."""
        if not self.allow_request():
            raise CircuitBreakerOpenException("Circuit breaker is OPEN.")
        
        try:
            result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise e

    async def acall(self, func, *args, **kwargs):
        """Async execute the function if allowed."""
        if not self.allow_request():
            raise CircuitBreakerOpenException("Circuit breaker is OPEN.")
        
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = func(*args, **kwargs)
            self.record_success()
            return result
        except Exception as e:
            self.record_failure()
            raise e

class ResilienceManager:
    """
    Singleton manager for CircuitBreaker instances.
    Maintains a registry of circuit breakers keyed by name.
    """
    _instance = None
    _breakers: Dict[str, CircuitBreaker] = {}

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ResilienceManager, cls).__new__(cls)
            cls._breakers = {}
        return cls._instance

    @classmethod
    def get_or_create_circuit_breaker(cls, name: str, **kwargs) -> CircuitBreaker:
        """
        Get an existing circuit breaker by name or create a new one.
        
        Args:
            name: Unique identifier for the circuit breaker (e.g., strategy name)
            **kwargs: Configuration arguments passed to CircuitBreaker constructor
                     if a new instance is created.
        """
        if name not in cls._breakers:
            cls._breakers[name] = CircuitBreaker(**kwargs)
            logger.info(f"Created new CircuitBreaker for '{name}'")
        return cls._breakers[name]

    @classmethod
    def reset(cls, name: Optional[str] = None):
        """
        Reset circuit breakers.
        
        Args:
            name: If provided, only reset/remove the specific breaker.
                  If None, clear all breakers.
        """
        if name:
            if name in cls._breakers:
                del cls._breakers[name]
        else:
            cls._breakers.clear()

def with_retry(max_retries=3, base_delay=1, backoff_factor=2):
    """
    Decorator for retrying a function with exponential backoff.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            delay = base_delay
            
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        sleep_time = delay
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {sleep_time}s...")
                        time.sleep(sleep_time)
                        delay *= backoff_factor
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed.")
            
            if last_exception:
                raise last_exception
        return wrapper
    return decorator

def with_aretry(max_retries=3, base_delay=1, backoff_factor=2):
    """
    Async Decorator for retrying a function with exponential backoff.
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            last_exception = None
            delay = base_delay
            
            for attempt in range(max_retries + 1):
                try:
                    return await func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_retries:
                        sleep_time = delay
                        logger.warning(f"Attempt {attempt + 1} failed: {e}. Retrying in {sleep_time}s...")
                        await asyncio.sleep(sleep_time)
                        delay *= backoff_factor
                    else:
                        logger.error(f"All {max_retries + 1} attempts failed.")
            
            if last_exception:
                raise last_exception
        return wrapper
    return decorator

def with_timeout(seconds=10):
    """
    Decorator for adding a timeout to a function call.
    Uses ThreadPoolExecutor to run the function in a separate thread.
    """
    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(func, *args, **kwargs)
                try:
                    return future.result(timeout=seconds)
                except FuturesTimeoutError:
                    raise TimeoutError(f"Function call timed out after {seconds} seconds.")
        return wrapper
    return decorator

def with_atimeout(seconds=10):
    """
    Async Decorator for adding a timeout to a function call.
    Uses asyncio.wait_for.
    """
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                raise TimeoutError(f"Function call timed out after {seconds} seconds.")
        return wrapper
    return decorator
