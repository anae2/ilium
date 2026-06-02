"""
Circuit Breaker for Helos Memory Tiers.

Provides fault tolerance for ChromaDB-backed memory operations.
When ChromaDB is unavailable, falls back to in-memory cache
instead of cascading the failure.

Implements the Circuit Breaker pattern with three states:
- CLOSED: Normal operation, requests pass through
- OPEN: Failure threshold exceeded, requests get fallback
- HALF_OPEN: Recovery timeout elapsed, testing if service is back
"""

from __future__ import annotations

import logging
import time
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger("helos.memory.circuit_breaker")


class CircuitState(Enum):
    CLOSED = "closed"
    OPEN = "open"
    HALF_OPEN = "half-open"


class CircuitBreaker:
    """
    A circuit breaker wrapper for external service calls.
    
    Usage:
        cb = CircuitBreaker(failure_threshold=3, recovery_timeout=30)
        
        result = cb.call(
            func=chromadb_search,
            fallback=memory_cache_search,
            query="search text",
            limit=10
        )
    """

    def __init__(
        self,
        name: str = "default",
        failure_threshold: int = 3,
        recovery_timeout: float = 30.0,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._failures: int = 0
        self._last_failure_time: Optional[float] = None
        self._state: CircuitState = CircuitState.CLOSED

    @property
    def state(self) -> CircuitState:
        """Current state of the circuit breaker."""
        if self._state == CircuitState.OPEN:
            # Check if recovery timeout has elapsed
            if self._last_failure_time and (
                time.monotonic() - self._last_failure_time > self.recovery_timeout
            ):
                self._state = CircuitState.HALF_OPEN
                logger.info(
                    "circuit_breaker[%s]: OPEN → HALF_OPEN (recovery timeout elapsed)",
                    self.name,
                )
        return self._state

    @property
    def failures(self) -> int:
        """Consecutive failure count."""
        return self._failures

    def call(
        self,
        func: Callable,
        fallback: Callable,
        *args: Any,
        **kwargs: Any,
    ) -> Any:
        """
        Call func(*args, **kwargs). If it fails, call fallback(*args, **kwargs)
        instead. After failure_threshold consecutive failures, the circuit opens
        and all calls go directly to fallback until recovery_timeout elapses.
        """
        current_state = self.state  # Triggers state transition check

        if current_state == CircuitState.OPEN:
            logger.debug(
                "circuit_breaker[%s]: OPEN — using fallback", self.name
            )
            return fallback(*args, **kwargs)

        try:
            result = func(*args, **kwargs)
            # Success in half-open state → close the circuit
            if current_state == CircuitState.HALF_OPEN:
                logger.info(
                    "circuit_breaker[%s]: HALF_OPEN → CLOSED (recovery confirmed)",
                    self.name,
                )
                self._state = CircuitState.CLOSED
                self._failures = 0
            return result

        except Exception as exc:
            self._failures += 1
            self._last_failure_time = time.monotonic()

            if self._failures >= self.failure_threshold:
                self._state = CircuitState.OPEN
                logger.warning(
                    "circuit_breaker[%s]: CLOSED → OPEN after %d failures: %s",
                    self.name,
                    self._failures,
                    exc,
                )
            else:
                logger.debug(
                    "circuit_breaker[%s]: failure %d/%d: %s",
                    self.name,
                    self._failures,
                    self.failure_threshold,
                    exc,
                )

            return fallback(*args, **kwargs)

    def reset(self):
        """Manually reset the circuit breaker to closed state."""
        self._state = CircuitState.CLOSED
        self._failures = 0
        self._last_failure_time = None
        logger.info("circuit_breaker[%s]: manually reset to CLOSED", self.name)

    def health(self) -> dict[str, Any]:
        """Return health status for monitoring."""
        return {
            "name": self.name,
            "state": self.state.value,
            "failures": self._failures,
            "failure_threshold": self.failure_threshold,
            "recovery_timeout": self.recovery_timeout,
            "last_failure": self._last_failure_time,
        }


# ── Global circuit breakers for memory tiers ──────────────────────────

_long_term_breaker = CircuitBreaker(
    name="memory_long_term",
    failure_threshold=3,
    recovery_timeout=60.0,
)

_reflective_breaker = CircuitBreaker(
    name="memory_reflective",
    failure_threshold=3,
    recovery_timeout=60.0,
)


def long_term_breaker() -> CircuitBreaker:
    """Get the global circuit breaker for long-term memory."""
    return _long_term_breaker


def reflective_breaker() -> CircuitBreaker:
    """Get the global circuit breaker for reflective memory."""
    return _reflective_breaker
