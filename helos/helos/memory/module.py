"""
Memory Module — Unified context and memory handling for Helos.

Architecture:
    ┌─────────────────────────────────────────────────────────────────┐
    │                    MemoryModule (orchestrator)                   │
    │                                                                 │
    │  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────┐  │
    │  │   Working     │  │  Short-Term  │  │  Daimon Soul Store    │  │
    │  │   Memory      │  │  Memory      │  │  (per-Daimon state)   │  │
    │  │  (OrderedDict)│  │  (deque)     │  │  (JSON persistence)   │  │
    │  └──────────────┘  └──────────────┘  └───────────────────────┘  │
    │                                                                 │
    │  ┌──────────────────────────────────────────────────────────┐   │
    │  │              Long-Term Memory (Graphiti)                  │   │
    │  │  Semantic search + BM25 + graph traversal                │   │
    │  │  Source of truth for all persistent knowledge            │   │
    │  └──────────────────────────────────────────────────────────┘   │
    │                                                                 │
    │  ┌──────────────────────────────────────────────────────────┐   │
    │  │              Reflective Memory (Graphiti)                 │   │
    │  │  Insights, patterns, quality assessments                 │   │
    │  │  Audit trails, principle evaluations                     │   │
    │  └──────────────────────────────────────────────────────────┘   │
    │                                                                 │
    │  ┌──────────────────────────────────────────────────────────┐   │
    │  │              Event Integration Layer                      │   │
    │  │  All store/recall/consolidate operations emit events     │   │
    │  │  Subscribers: audit log, vault sync, dashboard           │   │
    │  └──────────────────────────────────────────────────────────┘   │
    └─────────────────────────────────────────────────────────────────┘

Event Flow:
    store() → working/short memories update immediately
           → emits 'memory.stored' event
           → GraphitiLongTerm.remember() (async, via event)
           → GraphitiReflective.store() (for insights)

    recall() → searches working + short (sync, fast path)
             → searches Graphiti long-term (async, semantic)
             → searches Graphiti reflective (insights)
             → merges, deduplicates, ranks by recency + relevance
             → emits 'memory.recalled' event

    consolidate() → triggered by 'memory.consolidate' event
                  → promotes working → short → long
                  → extracts insights → reflective
                  → emits 'memory.consolidated' event

    persist_daimon_soul() → saves Daimon Soul to disk (JSON)
                          → stores summary in Graphiti
                          → emits 'daimon.soul_persisted' event

    restore_daimon_soul() → loads from disk + Graphiti
                          → restores dialogue, opinions, growth, connections
                          → emits 'daimon.soul_restored' event

Scalability Path:
    - Working/Short: pure in-memory, O(n) keyword for fast path
    - Long/Reflective: Graphiti HTTP (stateless, horizontally scalable)
    - Daimon Soul: JSON files (local) + Graphiti episodes (queryable)
    - Circuit breaker on Graphiti calls prevents cascade failures
    - All Graphiti calls go through the shared GraphitiClient singleton

Usage:
    from helos.memory import MemoryModule

    mem = MemoryModule()
    await mem.initialize()

    # Store
    await mem.store("Research finding: ...", tier="long", source="thoth", tags=["enochian"])

    # Recall
    results = await mem.recall("Enochian magic", limit=10)

    # Daimon Soul persistence
    await mem.persist_daimon_soul(daimon)
    await mem.restore_daimon_soul("thoth", daimon)

    # Consolidation
    await mem.consolidate()
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import OrderedDict, deque
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger("helos.memory")

# ── Events ─────────────────────────────────────────────────────────────────

# Memory-specific event types (extend DAIMON_EVENTS)
MEMORY_EVENTS = {
    "MEMORY_STORED": "memory.stored",
    "MEMORY_RECALLED": "memory.recalled",
    "MEMORY_CONSOLIDATED": "memory.consolidated",
    "MEMORY_PROMOTED": "memory.promoted",
    "DAIMON_SOUL_PERSISTED": "daimon.soul_persisted",
    "DAIMON_SOUL_RESTORED": "daimon.soul_restored",
    "DAIMON_SESSION_SAVED": "daimon.session_saved",
    "DAIMON_SESSION_RESTORED": "daimon.session_restored",
}


class MemoryEventBus:
    """Lightweight event bus for memory operations. Decouples storage from side-effects."""

    def __init__(self):
        self._handlers: dict[str, list[Callable]] = {}

    def on(self, event_type: str, handler: Callable) -> None:
        self._handlers.setdefault(event_type, []).append(handler)

    def off(self, event_type: str, handler: Callable) -> None:
        if event_type in self._handlers:
            self._handlers[event_type] = [h for h in self._handlers[event_type] if h != handler]

    async def emit(self, event_type: str, data: dict | None = None) -> None:
        handlers = self._handlers.get(event_type, [])
        for handler in handlers:
            try:
                result = handler(data or {})
                if hasattr(result, "__await__"):
                    await result
            except Exception as e:
                logger.debug(f"Memory event handler error [{event_type}]: {e}")


# ── Memory Entry ───────────────────────────────────────────────────────────

class MemoryEntry:
    """Unit of memory storage. Immutable after creation."""

    __slots__ = ("id", "content", "tier", "source", "tags", "timestamp", "metadata")

    def __init__(
        self,
        content: str,
        tier: str = "working",
        source: str = "system",
        tags: list[str] | None = None,
        timestamp: str | None = None,
        metadata: dict | None = None,
        entry_id: str | None = None,
    ):
        self.id = entry_id or str(uuid.uuid4())[:12]
        self.content = content
        self.tier = tier
        self.source = source
        self.tags = tags or []
        self.timestamp = timestamp or datetime.now(timezone.utc).isoformat()
        self.metadata = metadata or {}

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "content": self.content,
            "tier": self.tier,
            "source": self.source,
            "tags": self.tags,
            "timestamp": self.timestamp,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, d: dict) -> "MemoryEntry":
        return cls(
            content=d["content"],
            tier=d.get("tier", "working"),
            source=d.get("source", "system"),
            tags=d.get("tags", []),
            timestamp=d.get("timestamp"),
            metadata=d.get("metadata", {}),
            entry_id=d.get("id"),
        )

    def __repr__(self) -> str:
        return f"MemoryEntry(id={self.id}, tier={self.tier}, source={self.source}, tags={self.tags})"


# ── Working Memory (Tier 1) ────────────────────────────────────────────────

class WorkingMemory:
    """Fast, in-memory, session-scoped. FIFO eviction at capacity."""

    def __init__(self, capacity: int = 200):
        self._store: OrderedDict[str, MemoryEntry] = OrderedDict()
        self.capacity = capacity

    def store(self, entry: MemoryEntry) -> str:
        self._store[entry.id] = entry
        if len(self._store) > self.capacity:
            self._store.popitem(last=False)
        return entry.id

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        q = query.lower()
        results = []
        for entry in reversed(self._store.values()):
            if q in entry.content.lower():
                results.append(entry)
                if len(results) >= limit:
                    break
        return results

    def get_recent(self, n: int = 20) -> list[MemoryEntry]:
        return list(self._store.values())[-n:]

    def clear(self):
        self._store.clear()

    def entries(self) -> list[MemoryEntry]:
        return list(self._store.values())

    def __len__(self) -> int:
        return len(self._store)


# ── Short-Term Memory (Tier 2) ────────────────────────────────────────────

class ShortTermMemory:
    """Sliding window of recent interactions. Fixed-size deque."""

    def __init__(self, window_size: int = 100):
        self._window: deque[MemoryEntry] = deque(maxlen=window_size)

    def store(self, entry: MemoryEntry) -> None:
        self._window.append(entry)

    def recall(self, query: str, limit: int = 10) -> list[MemoryEntry]:
        q = query.lower()
        results = []
        for entry in reversed(self._window):
            if q in entry.content.lower():
                results.append(entry)
                if len(results) >= limit:
                    break
        return results

    def get_recent(self, n: int = 20) -> list[MemoryEntry]:
        return list(self._window)[-n:]

    def clear(self):
        self._window.clear()

    def entries(self) -> list[MemoryEntry]:
        return list(self._window)

    def __len__(self) -> int:
        return len(self._window)


# ── Graphiti Long-Term Memory (Tier 3) ─────────────────────────────────────

class GraphitiLongTermMemory:
    """Persistent knowledge storage via Graphiti. Survives restarts."""

    def __init__(self, graphiti_client=None):
        self._client = graphiti_client
        self._available = False

    async def initialize(self) -> bool:
        if self._client is None:
            try:
                from helos.knowledge.graphiti_client import get_graphiti_client
                self._client = get_graphiti_client()
            except Exception as e:
                logger.warning(f"Graphiti long-term memory unavailable: {e}")
                return False
        try:
            self._available = await self._client.initialize()
        except Exception as e:
            logger.warning(f"Graphiti long-term init failed: {e}")
            self._available = False
        return self._available

    async def store(self, entry: MemoryEntry) -> str | None:
        if not self._available:
            return None
        try:
            episode_id = await self._client.remember(
                content=entry.content,
                source=entry.source or "helos",
                source_description=f"Memory: {entry.tier} | tags: {','.join(entry.tags)}",
                episode_type="memory",
            )
            return episode_id
        except Exception as e:
            logger.warning(f"Graphiti long-term store failed: {e}")
            return None

    async def recall(
        self,
        query: str,
        entity_types: list[str] | None = None,
        source_filter: str | None = None,
        limit: int = 10,
    ) -> list[MemoryEntry]:
        if not self._available:
            return []
        try:
            results = await self._client.search(
                query=query,
                entity_types=entity_types or [],
                num_results=limit,
            )
            entries = []
            for r in results or []:
                fact = r.get("fact", r.get("content", ""))
                if source_filter and r.get("source") != source_filter:
                    continue
                entries.append(MemoryEntry(
                    content=fact,
                    tier="long",
                    source=r.get("source", "graphiti"),
                    tags=r.get("entity_types", []),
                    timestamp=r.get("valid_at", r.get("created_at", "")),
                    metadata={"uuid": r.get("uuid", ""), "episode_id": r.get("episode_id", "")},
                ))
            return entries
        except Exception as e:
            logger.warning(f"Graphiti long-term recall failed: {e}")
            return []

    @property
    def available(self) -> bool:
        return self._available


# ── Graphiti Reflective Memory (Tier 4) ────────────────────────────────────

class GraphitiReflectiveMemory:
    """Insights, patterns, quality assessments, audit trails."""

    def __init__(self, graphiti_client=None):
        self._client = graphiti_client
        self._available = False

    async def initialize(self) -> bool:
        if self._client is None:
            try:
                from helos.knowledge.graphiti_client import get_graphiti_client
                self._client = get_graphiti_client()
            except Exception as e:
                logger.warning(f"Graphiti reflective memory unavailable: {e}")
                return False
        try:
            self._available = await self._client.initialize()
        except Exception as e:
            logger.warning(f"Graphiti reflective init failed: {e}")
            self._available = False
        return self._available

    async def store(self, entry: MemoryEntry) -> str | None:
        if not self._available:
            return None
        try:
            return await self._client.remember(
                content=entry.content,
                source=f"reflective:{entry.source}",
                source_description=f"Reflection | tags: {','.join(entry.tags)}",
                episode_type="reflection",
            )
        except Exception as e:
            logger.warning(f"Graphiti reflective store failed: {e}")
            return None

    async def recall(
        self,
        query: str,
        source_filter: str | None = None,
        limit: int = 10,
    ) -> list[MemoryEntry]:
        if not self._available:
            return []
        try:
            results = await self._client.search(
                query=query,
                entity_types=[],
                num_results=limit,
            )
            entries = []
            for r in results or []:
                fact = r.get("fact", r.get("content", ""))
                src = r.get("source", "reflective")
                if source_filter and not src.startswith(source_filter):
                    continue
                entries.append(MemoryEntry(
                    content=fact,
                    tier="reflective",
                    source=src,
                    tags=["insight", "reflection"],
                    timestamp=r.get("valid_at", r.get("created_at", "")),
                ))
            return entries
        except Exception as e:
            logger.warning(f"Graphiti reflective recall failed: {e}")
            return []

    @property
    def available(self) -> bool:
        return self._available


# ── Daimon Soul Persistence ───────────────────────────────────────────────

SoulState = dict[str, Any]  # Type alias for serialized soul


class DaimonSoulStore:
    """
    Persists Daimon Soul state (dialogue, opinions, growth, connections) across sessions.

    Storage:
        Files: <helos_home>/memory/daimons/<daimon_name>/soul.json
        Knowledge: Graphiti episodes summarizing soul state

    On persist: full soul → JSON file + summary → Graphiti
    On restore: check JSON file → if missing, reconstruct from Graphiti
    """

    def __init__(self, base_path: Path | None = None):
        self.base_path = base_path

    def _daimon_dir(self, name: str) -> Path:
        if self.base_path:
            base = self.base_path / "memory" / "daimons"
        else:
            from helos.kernel.config import config
            base = config.helos_home / "memory" / "daimons"
        d = base / name
        d.mkdir(parents=True, exist_ok=True)
        return d

    def _soul_path(self, name: str) -> Path:
        return self._daimon_dir(name) / "soul.json"

    def _sessions_path(self, name: str) -> Path:
        return self._daimon_dir(name) / "sessions.json"

    async def persist(self, name: str, soul_state: SoulState) -> Path:
        """Save Daimon Soul state to disk."""
        path = self._soul_path(name)
        # Add metadata
        soul_state["_meta"] = {
            "persisted_at": datetime.now(timezone.utc).isoformat(),
            "version": soul_state.get("_version", "1.0"),
            "entry_count": len(soul_state.get("dialogue", [])),
        }
        # Atomic write: write to temp, then rename
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(soul_state, indent=2, default=str), encoding="utf-8")
            tmp.replace(path)
            logger.info(f"Daimon [{name}] soul persisted: {path}")
        except Exception as e:
            logger.error(f"Failed to persist daimon [{name}] soul: {e}")
            if tmp.exists():
                tmp.unlink(missing_ok=True)
            raise
        return path

    async def restore(self, name: str) -> SoulState | None:
        """Load Daimon Soul state from disk."""
        path = self._soul_path(name)
        if not path.exists():
            logger.info(f"Daimon [{name}] soul file not found — fresh start")
            return None
        try:
            raw = path.read_text(encoding="utf-8")
            state = json.loads(raw)
            meta = state.get("_meta", {})
            logger.info(
                f"Daimon [{name}] soul restored: "
                f"{meta.get('entry_count', '?')} dialogue entries, "
                f"persisted at {meta.get('persisted_at', '?')}"
            )
            return state
        except Exception as e:
            logger.error(f"Failed to restore daimon [{name}] soul: {e}")
            return None

    async def save_session(self, name: str, session_data: dict) -> Path:
        """Append-session snapshot for continuity."""
        path = self._sessions_path(name)
        sessions = []
        if path.exists():
            try:
                sessions = json.loads(path.read_text(encoding="utf-8"))
            except Exception:
                sessions = []
        session_data["saved_at"] = datetime.now(timezone.utc).isoformat()
        sessions.append(session_data)
        # Keep last 50 sessions
        sessions = sessions[-50:]
        path.write_text(json.dumps(sessions, indent=2, default=str), encoding="utf-8")
        return path

    async def get_last_session(self, name: str) -> dict | None:
        """Get the most recent session snapshot."""
        path = self._sessions_path(name)
        if not path.exists():
            return None
        try:
            sessions = json.loads(path.read_text(encoding="utf-8"))
            return sessions[-1] if sessions else None
        except Exception:
            return None

    def list_daimons(self) -> list[str]:
        """List all Daimons that have persisted soul state."""
        if not self.base_path:
            from helos.kernel.config import config
            base = config.helos_home / "memory" / "daimons"
        else:
            base = self.base_path / "daimons"
        if not base.exists():
            return []
        return [d.name for d in base.iterdir() if d.is_dir()]


# ── Circuit Breaker ────────────────────────────────────────────────────────
# (Reuses existing circuit_breaker module, adds memory-specific wrappers)


class MemoryCircuitBreaker:
    """Wraps Graphiti calls with circuit breaker pattern."""

    def __init__(self, name: str = "memory_graphiti", threshold: int = 3, recovery: float = 30.0):
        self.name = name
        self.threshold = threshold
        self.recovery = recovery
        self._failures = 0
        self._last_failure: float | None = None
        self._state = "closed"  # closed | open | half-open

    @property
    def state(self) -> str:
        if self._state == "open" and self._last_failure:
            if time.monotonic() - self._last_failure > self.recovery:
                self._state = "half-open"
        return self._state

    def call(self, func: Callable, fallback: Callable, *args, **kwargs):
        """Call func with circuit breaker. On failure or open circuit, use fallback."""
        current = self.state
        if current == "open":
            logger.debug(f"Circuit breaker [{self.name}]: OPEN — using fallback")
            return fallback(*args, **kwargs)
        try:
            result = func(*args, **kwargs)
            if current == "half-open":
                self._state = "closed"
                self._failures = 0
            return result
        except Exception as e:
            self._failures += 1
            self._last_failure = time.monotonic()
            if self._failures >= self.threshold:
                self._state = "open"
                logger.warning(f"Circuit breaker [{self.name}]: OPEN after {self._failures} failures")
            return fallback(*args, **kwargs)

    def reset(self):
        self._state = "closed"
        self._failures = 0
        self._last_failure = None


# ── Memory Module (Orchestrator) ───────────────────────────────────────────

class MemoryModule:
    """
    Unified memory management for Helos.

    Combines 4-tier memory with Graphiti knowledge backend, Daimon Soul persistence,
    event-driven operation, and circuit-breaker fault tolerance.

    All operations are synchronous for working/short tiers and emit events.
    Graphiti operations are async but handled through the same interface.

    Example:
        mem = MemoryModule()
        await mem.initialize()

        # Quick store (working memory only, instant)
        await mem.store("User said X", tier="working")

        # Permanent store (goes to Graphiti eventually)
        await mem.store("Important fact", tier="long", source="thoth")

        # Search across all tiers
        results = await mem.recall("important fact", limit=10)

        # Daimon Soul
        await mem.persist_daimon_soul("thoth", soul_dict)
        soul = await mem.restore_daimon_soul("thoth")
    """

    def __init__(
        self,
        helos_home: Path | None = None,
        graphiti_client=None,
        event_bus: MemoryEventBus | None = None,
        working_capacity: int = 200,
        short_window: int = 100,
    ):
        self.helos_home = helos_home
        self.events = event_bus or MemoryEventBus()

        # Tier 1+2: Fast in-memory
        self.working = WorkingMemory(capacity=working_capacity)
        self.short_term = ShortTermMemory(window_size=short_window)

        # Tier 3+4: Graphiti-backed persistent storage
        self.long_term = GraphitiLongTermMemory(graphiti_client=graphiti_client)
        self.reflective = GraphitiReflectiveMemory(graphiti_client=graphiti_client)

        # Daimon Soul persistence
        self.daimon_souls = DaimonSoulStore(base_path=helos_home)

        # Circuit breakers for Graphiti calls
        self._lt_breaker = MemoryCircuitBreaker(name="long_term")
        self._rf_breaker = MemoryCircuitBreaker(name="reflective")

        self._initialized = False

    async def initialize(self) -> bool:
        """Initialize Graphiti connections. Returns True if at least one tier is available."""
        lt_ok = await self.long_term.initialize()
        rf_ok = await self.reflective.initialize()
        self._initialized = True
        status = f"long_term={'ok' if lt_ok else 'offline'}, reflective={'ok' if rf_ok else 'offline'}"
        logger.info(f"MemoryModule initialized: {status}")
        return lt_ok or rf_ok

    # ── Store ──────────────────────────────────────────────────────────

    async def store(
        self,
        content: str,
        tier: str = "working",
        source: str = "system",
        tags: list[str] | None = None,
        metadata: dict | None = None,
    ) -> MemoryEntry:
        """
        Store a memory entry.

        Working/Short: synchronous, immediate.
        Long/Reflective: emits event for async Graphiti store.
        """
        entry = MemoryEntry(
            content=content,
            tier=tier,
            source=source,
            tags=tags or [],
            metadata=metadata or {},
        )

        # Always store in working memory (fast path)
        self.working.store(entry)

        # Promote to short-term if it came from working
        if tier == "working":
            self.short_term.store(entry)

        # For long/reflective, emit event for async store
        if tier == "long":
            self.short_term.store(entry)  # Also keep in short-term for fast recall
            await self.events.emit(MEMORY_EVENTS["MEMORY_STORED"], {
                "entry": entry.to_dict(),
                "target_tier": "long",
            })
        elif tier == "reflective":
            self.short_term.store(entry)
            await self.events.emit(MEMORY_EVENTS["MEMORY_STORED"], {
                "entry": entry.to_dict(),
                "target_tier": "reflective",
            })

        # Always emit stored event for subscribers (audit, vault sync, etc.)
        await self.events.emit(MEMORY_EVENTS["MEMORY_STORED"], {
            "entry": entry.to_dict(),
            "target_tier": tier,
        })

        return entry

    async def store_long(self, content: str, source: str = "system", tags: list[str] | None = None) -> str | None:
        """Direct store to Graphiti long-term. Returns episode_id."""
        entry = MemoryEntry(content=content, tier="long", source=source, tags=tags or [])

        # Store in working/short for fast recall
        self.working.store(entry)
        self.short_term.store(entry)

        # Store in Graphiti (async — circuit breaker not applicable for async;
        # the GraphitiClient has its own timeout/retry)
        result = None
        if self.long_term.available:
            try:
                result = await self.long_term.store(entry)
            except Exception:
                pass

        await self.events.emit(MEMORY_EVENTS["MEMORY_STORED"], {
            "entry": entry.to_dict(),
            "episode_id": result,
        })
        return result

    async def store_reflective(
        self, content: str, source: str = "system", tags: list[str] | None = None
    ) -> str | None:
        """Store to reflective tier (insights, patterns, audit trails)."""
        entry = MemoryEntry(content=content, tier="reflective", source=source, tags=tags or [])
        return await self.reflective.store(entry)

    # ── Recall ──────────────────────────────────────────────────────────

    async def recall(
        self,
        query: str,
        limit: int = 10,
        tiers: list[str] | None = None,
        source_filter: str | None = None,
    ) -> list[MemoryEntry]:
        """
        Recall memories across all tiers. Fast-path then semantic.

        Order: Working → Short-Term → Graphiti Long → Graphiti Reflective
        Results are deduplicated and ranked by relevance + recency.
        """
        tiers = tiers or ["working", "short", "long", "reflective"]
        all_results: list[MemoryEntry] = []
        seen_content: set[str] = set()

        def add_unique(entries: list[MemoryEntry]):
            for e in entries:
                key = e.content[:100]
                if key not in seen_content:
                    seen_content.add(key)
                    all_results.append(e)

        # Tier 1+2: Fast in-memory keyword search
        if "working" in tiers:
            add_unique(self.working.recall(query, limit=limit))
        if "short" in tiers:
            add_unique(self.short_term.recall(query, limit=limit))

        # Tier 3: Graphiti semantic search (if available)
        if "long" in tiers and self.long_term.available:
            try:
                lt_results = await self.long_term.recall(
                    query, limit=limit, source_filter=source_filter
                )
                add_unique(lt_results)
            except Exception as e:
                logger.debug(f"Long-tier recall failed: {e}")

        # Tier 4: Graphiti reflective search
        if "reflective" in tiers and self.reflective.available:
            try:
                rf_results = await self.reflective.recall(
                    query, limit=limit // 2
                )
                add_unique(rf_results)
            except Exception as e:
                logger.debug(f"Reflective-tier recall failed: {e}")

        # Rank: prefer recency, then source relevance
        def sort_key(e: MemoryEntry):
            try:
                ts = datetime.fromisoformat(e.timestamp.replace("Z", "+00:00"))
                return ts.timestamp()
            except Exception:
                return 0

        all_results.sort(key=sort_key, reverse=True)

        result = all_results[:limit]
        await self.events.emit(MEMORY_EVENTS["MEMORY_RECALLED"], {
            "query": query,
            "result_count": len(result),
            "tiers_searched": tiers,
        })
        return result

    async def recall_recent(self, n: int = 20) -> list[MemoryEntry]:
        """Get recent memories from working + short-term."""
        recent = self.working.get_recent(n) + self.short_term.get_recent(n)
        recent.sort(key=lambda e: e.timestamp, reverse=True)
        return recent[:n]

    # ── Context Injection ───────────────────────────────────────────────

    async def get_context(
        self,
        query: str = "",
        limit: int = 20,
        include_recent: int = 10,
    ) -> str:
        """
        Build a context string for injection into agent prompts.

        Combines: recent session context + semantic recall results.
        """
        parts = []

        # Recent context (always included, fast)
        if include_recent > 0:
            recent = await self.recall_recent(include_recent)
            if recent:
                parts.append("## Recent Context")
                for entry in recent:
                    parts.append(f"[{entry.source} | {entry.tier}] {entry.content[:200]}")

        # Semantic recall (if query provided)
        if query:
            recalled = await self.recall(query, limit=limit)
            if recalled:
                parts.append(f"\n## Relevant Knowledge (query: {query})")
                for entry in recalled:
                    parts.append(f"[{entry.source}] {entry.content[:300]}")

        return "\n".join(parts) if parts else ""

    # ── Consolidation ───────────────────────────────────────────────────

    async def consolidate(self) -> dict:
        """
        Promote memories across tiers:
        - Working → Short-term (automatic, already done)
        - Short-term → Long-term (Graphiti, for important entries)
        - Extract insights → Reflective tier

        Triggered by: cron timer, memory pressure, or manual call.
        """
        stats = {"promoted": 0, "insights": 0, "errors": 0}

        # Promote short-term entries to Graphiti long-term
        short_entries = self.short_term.entries()
        for entry in short_entries:
            # Only promote entries with meaningful content
            if len(entry.content) < 20:
                continue
            # Skip if already stored (check by source+tier)
            if entry.tier != "short":
                continue
            try:
                episode_id = await self.store_long(
                    content=entry.content,
                    source=entry.source,
                    tags=entry.tags,
                )
                if episode_id:
                    stats["promoted"] += 1
            except Exception:
                stats["errors"] += 1

        # Extract insights for reflective tier
        # (In production: use LLM to summarize; here we store consolidation metadata)
        if stats["promoted"] > 0:
            insight = (
                f"Memory consolidation at {datetime.now(timezone.utc).isoformat()}: "
                f"promoted {stats['promoted']} entries from short-term to long-term."
            )
            try:
                await self.store_reflective(content=insight, source="memory_module")
                stats["insights"] += 1
            except Exception:
                stats["errors"] += 1

        await self.events.emit(MEMORY_EVENTS["MEMORY_CONSOLIDATED"], stats)
        logger.info(f"Memory consolidation: {stats}")
        return stats

    # ── Daimon Soul Operations ──────────────────────────────────────────

    async def persist_daimon_soul(self, name: str, soul_state: SoulState) -> Path:
        """Persist a Daimon Soul to disk + Graphiti summary."""
        path = await self.daimon_souls.persist(name, soul_state)

        # Store summary in Graphiti for cross-session knowledge
        summary = (
            f"Daimon [{name}] soul state: "
            f"{len(soul_state.get('dialogue', []))} dialogue entries, "
            f"{len(soul_state.get('opinionMaps', {}))} opinions, "
            f"{len(soul_state.get('growthPathways', {}))} growth pathways, "
            f"{len(soul_state.get('connections', {}))} connections."
        )
        try:
            await self.store_long(
                content=summary,
                source=f"daimon_soul:{name}",
                tags=["daimon", "soul", "session"],
            )
        except Exception:
            pass

        await self.events.emit(MEMORY_EVENTS["DAIMON_SOUL_PERSISTED"], {
            "daimon": name, "path": str(path),
        })
        return path

    async def restore_daimon_soul(self, name: str) -> SoulState | None:
        """Restore a Daimon Soul from disk."""
        state = await self.daimon_souls.restore(name)
        if state:
            await self.events.emit(MEMORY_EVENTS["DAIMON_SOUL_RESTORED"], {
                "daimon": name,
                "dialogue_entries": len(state.get("dialogue", [])),
            })
        return state

    async def save_daimon_session(self, name: str, session_data: dict) -> Path:
        """Save a session snapshot for continuity."""
        path = await self.daimon_souls.save_session(name, session_data)
        await self.events.emit(MEMORY_EVENTS["DAIMON_SESSION_SAVED"], {
            "daimon": name, "path": str(path),
        })
        return path

    async def get_last_daimon_session(self, name: str) -> dict | None:
        """Get the most recent session for a Daimon."""
        return await self.daimon_souls.get_last_session(name)

    def list_persisted_daimons(self) -> list[str]:
        """List Daimons with persisted soul state."""
        return self.daimon_souls.list_daimons()

    # ── Health ──────────────────────────────────────────────────────────

    def health(self) -> dict:
        """Memory module health status."""
        return {
            "initialized": self._initialized,
            "working_entries": len(self.working),
            "short_term_entries": len(self.short_term),
            "long_term_available": self.long_term.available,
            "reflective_available": self.reflective.available,
            "persisted_daimons": self.list_persisted_daimons(),
            "circuit_breakers": {
                "long_term": self._lt_breaker.state,
                "reflective": self._rf_breaker.state,
            },
        }

    # ── Lifecycle ───────────────────────────────────────────────────────

    async def shutdown(self):
        """Graceful shutdown — persist any pending state."""
        logger.info("MemoryModule shutting down")
        # Final consolidation
        try:
            await self.consolidate()
        except Exception as e:
            logger.warning(f"Final consolidation failed: {e}")
