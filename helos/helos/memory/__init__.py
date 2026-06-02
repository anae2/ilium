"""
Memory Module — Unified context and memory handling for Helos.

Exports:
    MemoryModule     — Main orchestrator (4 tiers + Graphiti + Daimon Soul)
    MemoryEntry      — Unit of memory storage
    MemoryEventBus   — Event system for memory operations
    DaimonSoulStore  — Per-Daimon persistence (JSON + Graphiti)
    MemoryCircuitBreaker — Fault tolerance for Graphiti calls

Tier Architecture:
    Working    — OrderedDict, capacity-bound, session-scoped (~200 entries)
    Short-Term — deque, sliding window (~100 entries)
    Long-Term  — Graphiti knowledge graph (semantic + BM25 + graph)
    Reflective — Graphiti knowledge graph (insights, patterns, audits)

Usage:
    from helos.memory import MemoryModule

    mem = MemoryModule()
    await mem.initialize()

    await mem.store("fact", tier="long", source="thoth")
    results = await mem.recall("fact", limit=10)
    context = await mem.get_context("query", limit=20)

    # Daimon Soul persistence
    await mem.persist_daimon_soul("thoth", soul_state)
    soul = await mem.restore_daimon_soul("thoth")
"""

from helos.memory.base import MemoryEntry
from helos.memory.working import WorkingMemory
from helos.memory.short_term import ShortTermMemory
from helos.memory.long_term import LongTermMemory
from helos.memory.reflective import ReflectiveMemory
from helos.memory.consolidation import ConsolidationEngine
from helos.memory.circuit_breaker import CircuitBreaker, long_term_breaker, reflective_breaker
from helos.memory.module import (
    MemoryModule,
    MemoryEventBus,
    DaimonSoulStore,
    MemoryCircuitBreaker,
    MEMORY_EVENTS,
)
from helos.memory.daimon_memory import DaimonMemoryIntegration

__all__ = [
    # New unified module
    "MemoryModule",
    "MemoryEntry",
    "MemoryEventBus",
    "DaimonSoulStore",
    "MemoryCircuitBreaker",
    "MEMORY_EVENTS",
    "DaimonMemoryIntegration",
    # Legacy tiers (backward compatible)
    "WorkingMemory",
    "ShortTermMemory",
    "LongTermMemory",
    "ReflectiveMemory",
    "ConsolidationEngine",
    "CircuitBreaker",
    "long_term_breaker",
    "reflective_breaker",
]

# Module-level singleton
_module: MemoryModule | None = None


def get_memory_module(**kwargs) -> MemoryModule:
    """Get or create the module-level MemoryModule singleton."""
    global _module
    if _module is None:
        _module = MemoryModule(**kwargs)
    return _module
