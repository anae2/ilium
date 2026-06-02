"""MemoryHarness — session-scoped memory context for the research pipeline.

Bridges the research pipeline into Helos's tiered memory system:
  - **Working Memory**: current session state — query, profile, in-flight results
  - **Episodic Buffer**: ordered trace of every pipeline phase execution
  - **Semantic Store**: extracted facts pushed to long-term (ChromaDB) memory
  - **Procedural Log**: what filtering strategies worked, learned over time

The pipeline reads session context from the harness before each phase
and writes results back after, making each research pass self-aware and
accumulative across sessions.

Usage:
    harness = MemoryHarness()
    harness.begin_session("memory architecture survey", profile)
    harness.record_event("gather", {"sources": 6, "filtered": 2})
    context = harness.get_session_context()  # prompt-ready
    harness.close_session()
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from helos.memory.base import MemoryEntry
from helos.memory.working import WorkingMemory
from helos.memory.long_term import LongTermMemory
from helos.memory.short_term import ShortTermMemory
from helos.kernel.config import config

logger = logging.getLogger("helos.research.memory_harness")

# ── data model ───────────────────────────────────────────────────────


@dataclass
class Episode:
    """A single pipeline phase execution record."""

    phase: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    inputs: dict = field(default_factory=dict)
    outputs: dict = field(default_factory=dict)
    elapsed: float = 0.0
    success: bool = True
    notes: str = ""

    def to_dict(self) -> dict:
        return {
            "phase": self.phase,
            "timestamp": self.timestamp,
            "elapsed": round(self.elapsed, 3),
            "success": self.success,
            "inputs_summary": {k: str(v)[:80] for k, v in self.inputs.items()},
            "outputs_summary": {k: str(v)[:80] for k, v in self.outputs.items()},
            "notes": self.notes,
        }


@dataclass
class SessionState:
    """Everything the pipeline knows about the current session."""

    session_id: str = ""
    query: str = ""
    topic: str = ""
    depth: str = "quick"
    relevance_profile: Any = None
    start_time: float = 0.0
    phase_count: int = 0
    total_sources_gathered: int = 0
    total_sources_filtered: int = 0
    total_sources_scraped: int = 0
    last_phase: str = ""
    errors: list[str] = field(default_factory=list)

    def to_prompt(self) -> str:
        lines = [
            f"## Session Context",
            f"Session: {self.session_id[:8]}",
            f"Query: {self.query}",
            f"Topic: {self.topic}",
            f"Depth: {self.depth}",
            f"Phases completed: {self.phase_count}",
            f"Sources gathered: {self.total_sources_gathered}",
            f"Sources filtered: {self.total_sources_filtered}",
            f"Sources scraped: {self.total_sources_scraped}",
            f"Last phase: {self.last_phase}",
        ]
        if self.errors:
            lines.append(f"Errors: {'; '.join(self.errors[-3:])}")
        return "\n".join(lines)


# ── MemoryHarness ────────────────────────────────────────────────────


class MemoryHarness:
    """Bridges the research pipeline into Helos's tiered memory system.

    Usage inside the pipeline::

        ctx.harness.record_event("gather", {"raw_count": len(results)})
        ctx.harness.state.total_sources_gathered = len(results)
    """

    def __init__(self):
        self.session_id: str = ""
        self.state: SessionState = SessionState()
        self._episodes: list[Episode] = []
        self._working = WorkingMemory(capacity=200)
        self._short = ShortTermMemory(window_size=100)
        self._long = LongTermMemory(config)
        self._active = False

    # ── session lifecycle ────────────────────────────────────────────

    def begin_session(self, query: str, topic: str = "general",
                      depth: str = "quick",
                      relevance_profile: Any = None) -> str:
        """Start a new research session. Returns session_id."""
        self.session_id = uuid.uuid4().hex[:16]
        self.state = SessionState(
            session_id=self.session_id,
            query=query,
            topic=topic,
            depth=depth,
            relevance_profile=relevance_profile,
            start_time=time.time(),
        )
        self._episodes = []
        self._working.clear()
        self._active = True

        # Store session start in working memory
        self._working.store(MemoryEntry(
            content=f"Session started: {query[:100]}",
            tier="working",
            tags=["session", "research", topic],
            metadata={"session_id": self.session_id, "query": query, "topic": topic},
        ))

        logger.info("Session %s begun — query: %s, topic: %s",
                    self.session_id[:8], query[:60], topic)
        return self.session_id

    def close_session(self) -> dict[str, Any]:
        """Finalize the session. Consolidates to long-term memory."""
        if not self._active:
            return {"status": "not_active"}

        elapsed = time.time() - self.state.start_time

        # Consolidation report
        report = {
            "session_id": self.session_id,
            "query": self.state.query,
            "topic": self.state.topic,
            "episodes": len(self._episodes),
            "elapsed": round(elapsed, 2),
            "sources_gathered": self.state.total_sources_gathered,
            "sources_filtered": self.state.total_sources_filtered,
            "sources_scraped": self.state.total_sources_scraped,
            "errors": len(self.state.errors),
        }

        # Push summary to short-term memory
        self._short.store(MemoryEntry(
            content=json.dumps(report),
            tier="short_term",
            tags=["research", "session", self.state.topic, self.state.query[:30]],
            metadata={"session_id": self.session_id},
        ))

        # Push to long-term (ChromaDB) for cross-session retrieval
        summary = (
            f"Research session on '{self.state.query}' (topic: {self.state.topic}): "
            f"{self.state.total_sources_gathered} sources gathered, "
            f"{self.state.total_sources_filtered} filtered, "
            f"{self.state.total_sources_scraped} scraped, "
            f"{len(self._episodes)} phases in {elapsed:.1f}s."
        )
        self._long.store(MemoryEntry(
            content=summary,
            tier="long_term",
            tags=["research", "session", self.state.topic],
            metadata={"session_id": self.session_id, "report": report},
        ))

        self._active = False
        logger.info("Session %s closed — %.1fs, %d phases",
                    self.session_id[:8], elapsed, len(self._episodes))
        return report

    # ── episode recording ────────────────────────────────────────────

    def record_event(self, phase: str, inputs: dict | None = None,
                     outputs: dict | None = None, elapsed: float = 0.0,
                     success: bool = True, notes: str = "") -> Episode:
        """Record a pipeline phase execution episode."""
        ep = Episode(
            phase=phase,
            inputs=inputs or {},
            outputs=outputs or {},
            elapsed=elapsed,
            success=success,
            notes=notes,
        )
        self._episodes.append(ep)
        self.state.phase_count = len(self._episodes)
        self.state.last_phase = phase

        # Store in working memory for real-time access
        self._working.store(MemoryEntry(
            content=f"Phase '{phase}': {notes or 'completed'}",
            tier="working",
            tags=["research", "phase", phase, self.state.topic],
            metadata={"session_id": self.session_id, "phase": phase, "success": success},
        ))

        return ep

    # ── context retrieval ────────────────────────────────────────────

    def get_session_context(self) -> str:
        """Get a prompt-ready summary of the current session state."""
        parts = [self.state.to_prompt()]

        # Recent episodes
        if self._episodes:
            parts.append("\n## Recent Pipeline Activity")
            for ep in self._episodes[-5:]:
                status = "[ok]" if ep.success else "[fail]"
                parts.append(f"  {status} {ep.phase} ({ep.elapsed:.1f}s) — {ep.notes}")

        # Working memory recall
        working = self._working.recall(self.state.query, limit=5)
        if working:
            parts.append(f"\n## Working Memory ({len(working)} items)")
            for w in working[-3:]:
                parts.append(f"  {w.content[:120]}")

        # Cross-session recall from long-term memory
        similar = self._long.recall(self.state.query, limit=3)
        if similar:
            parts.append(f"\n## Related Past Sessions ({len(similar)})")
            for s in similar:
                parts.append(f"  {s.content[:150]}")

        return "\n".join(parts)

    def get_episode_log(self, limit: int = 20) -> list[dict]:
        """Get the episode trace."""
        return [ep.to_dict() for ep in self._episodes[-limit:]]

    def recall_similar_sessions(self, query: str, limit: int = 5) -> list[dict]:
        """Retrieve past sessions similar to a query."""
        entries = self._long.recall(query, limit=limit)
        return [
            {"content": e.content[:200], "tags": e.tags, "timestamp": e.timestamp}
            for e in entries
        ]

    # ── utilities ────────────────────────────────────────────────────

    @property
    def active(self) -> bool:
        return self._active

    @property
    def episode_count(self) -> int:
        return len(self._episodes)
