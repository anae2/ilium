"""
Memory Integration Layer — bridges all research systems to the MemoryModule.

Enables:
  - Automatic memory storage for every source discovery, scrape, and study action
  - Timestamps on all memory entries (enables Graphiti time-travel)
  - Event emission from research operations → MemoryModule event bus
  - Study progress tracking as memory episodes
  - Source library state snapshots in Graphiti

Usage:
    from helos.research.memory_integration import ResearchMemoryBridge

    bridge = ResearchMemoryBridge()
    await bridge.initialize()

    # Now all research operations automatically emit memory events
    # Can be called from any research mode handler
"""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.research.memory_integration")


class ResearchMemoryBridge:
    """
    Bridges research operations to MemoryModule.

    All store calls include timestamps for Graphiti time-travel.
    Sources are stored as both memory entries (fast recall) and
    Graphiti episodes (semantic search + timeline).
    """

    def __init__(self, memory_module=None, graphiti_client=None, event_bridge=None):
        self._mem = memory_module
        self._graphiti = graphiti_client
        self._event_bridge = event_bridge
        self._session_id = str(uuid.uuid4())[:8]
        self._enabled = True

    async def initialize(self):
        """Initialize connections to MemoryModule and Graphiti."""
        if self._mem is None:
            try:
                from helos.memory.module import get_memory_module
                self._mem = get_memory_module()
            except Exception as e:
                logger.debug("MemoryModule not available: %s", e)
                self._enabled = False

        if self._graphiti is None:
            try:
                from helos.knowledge.graphiti_client import get_graphiti_client
                self._graphiti = get_graphiti_client()
                # Test connection
                if hasattr(self._graphiti, 'initialize'):
                    await self._graphiti.initialize()
            except Exception as e:
                logger.debug("Graphiti not available: %s", e)
                self._graphiti = None

        logger.info(
            "ResearchMemoryBridge initialized: memory=%s, graphiti=%s, session=%s",
            "ok" if self._mem else "offline",
            "ok" if self._graphiti else "offline",
            self._session_id,
        )
        return self._enabled

    # ── Source Lifecycle Events ────────────────────────────────────────

    async def on_source_discovered(self, url: str, title: str, quality: dict,
                                    topic: str = "general"):
        """Called when a new source is discovered."""
        now = datetime.now(timezone.utc)
        content = f"Source discovered: {title or url[:80]} (quality: {quality.get('composite', 0):.2f}, tier: {quality.get('tier', 'D')})"
        tags = ["source", "discovered", topic]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content,
                    tier="working",
                    source="source_library",
                    tags=tags,
                    metadata={
                        "url": url,
                        "quality": quality,
                        "topic": topic,
                        "timestamp": now.isoformat(),
                        "session_id": self._session_id,
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (discovered): %s", e)

        # Graphiti for time-travel
        if self._graphiti and self._enabled:
            try:
                await self._graphiti.remember(
                    content=content,
                    source="source_library",
                    source_description=f"Source discovered: {url[:80]}",
                    reference_time=now,
                )
            except Exception as e:
                logger.debug("Graphiti store failed (discovered): %s", e)

    async def on_source_scraped(self, source_id: int, url: str, title: str,
                                 content_length: int):
        """Called when source content is successfully scraped."""
        now = datetime.now(timezone.utc)
        content = f"Source scraped: {title or url[:80]} ({content_length} chars)"
        tags = ["source", "scraped"]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="short", source="source_library",
                    tags=tags, metadata={
                        "source_id": source_id, "url": url,
                        "content_length": content_length,
                        "timestamp": now.isoformat(),
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (scraped): %s", e)

    async def on_source_studied(self, source_id: int, url: str, title: str,
                                 study_status: str, notes: str = ""):
        """Called when study progress is updated on a source."""
        now = datetime.now(timezone.utc)
        content = f"Source study update: {title or url[:80]} — status={study_status}"
        if notes:
            content += f" | note: {notes[:100]}"
        tags = ["source", "study", study_status]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="long", source="source_library",
                    tags=tags, metadata={
                        "source_id": source_id, "url": url,
                        "study_status": study_status,
                        "notes": notes,
                        "timestamp": now.isoformat(),
                        "session_id": self._session_id,
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (studied): %s", e)

        # Graphiti for study timeline
        if self._graphiti and self._enabled:
            try:
                await self._graphiti.remember(
                    content=content,
                    source="source_library:study",
                    source_description=f"Study progress: {title or url[:60]} → {study_status}",
                    reference_time=now,
                )
            except Exception as e:
                logger.debug("Graphiti store failed (studied): %s", e)

    async def on_source_incorporated(self, source_id: int, url: str, title: str,
                                      note_path: str):
        """Called when a source is fully incorporated into vault/knowledge."""
        now = datetime.now(timezone.utc)
        content = f"Source incorporated: {title or url[:80]} → {note_path}"
        tags = ["source", "incorporated"]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="reflective", source="source_library",
                    tags=tags, metadata={
                        "source_id": source_id, "url": url,
                        "note_path": note_path,
                        "timestamp": now.isoformat(),
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (incorporated): %s", e)

        if self._graphiti and self._enabled:
            try:
                await self._graphiti.remember(
                    content=content,
                    source="source_library:incorporated",
                    source_description=f"Incorporated: {title or url[:60]}",
                    reference_time=now,
                )
            except Exception as e:
                logger.debug("Graphiti store failed (incorporated): %s", e)

    async def on_study_session_start(self, topic: str, source_count: int):
        """Called when a study session begins."""
        now = datetime.now(timezone.utc)
        content = f"Study session started: {topic} ({source_count} sources)"
        tags = ["study", "session_start", topic]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="working", source="source_library",
                    tags=tags, metadata={
                        "topic": topic, "source_count": source_count,
                        "session_id": self._session_id,
                        "timestamp": now.isoformat(),
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (session_start): %s", e)

    async def on_study_session_end(self, topic: str, sources_studied: int,
                                    summary: str = ""):
        """Called when a study session ends."""
        now = datetime.now(timezone.utc)
        content = f"Study session ended: {topic} ({sources_studied} sources studied)"
        if summary:
            content += f" | {summary[:100]}"
        tags = ["study", "session_end", topic]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="long", source="source_library",
                    tags=tags, metadata={
                        "topic": topic, "sources_studied": sources_studied,
                        "session_id": self._session_id,
                        "summary": summary,
                        "timestamp": now.isoformat(),
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (session_end): %s", e)

        if self._graphiti and self._enabled:
            try:
                await self._graphiti.remember(
                    content=content,
                    source="source_library:session",
                    source_description=f"Session {self._session_id}: {sources_studied} sources in {topic}",
                    reference_time=now,
                )
            except Exception as e:
                logger.debug("Graphiti store failed (session_end): %s", e)

    async def on_library_snapshot(self, topic: str, total: int, by_tier: dict):
        """Called to store a library state snapshot for time-travel."""
        now = datetime.now(timezone.utc)
        content = f"Library snapshot [{topic}]: {total} sources, tiers={by_tier}"
        tags = ["library", "snapshot", topic]

        if self._graphiti and self._enabled:
            try:
                await self._graphiti.remember(
                    content=content,
                    source="source_library:snapshot",
                    source_description=f"Library state: {topic} at {now.isoformat()[:19]}",
                    reference_time=now,
                )
            except Exception as e:
                logger.debug("Graphiti store failed (snapshot): %s", e)

    async def on_collection_created(self, name: str, topic: str):
        """Called when a new source collection is created."""
        now = datetime.now(timezone.utc)
        content = f"Collection created: {name} (topic: {topic})"
        tags = ["collection", "created", topic]

        if self._mem and self._enabled:
            try:
                await self._mem.store(
                    content=content, tier="working", source="source_library",
                    tags=tags, metadata={
                        "name": name, "topic": topic,
                        "timestamp": now.isoformat(),
                    },
                )
            except Exception as e:
                logger.debug("Memory store failed (collection): %s", e)

    # ── Recall / Time-Travel ───────────────────────────────────────────

    async def recall_sources(self, query: str, limit: int = 10) -> list[dict]:
        """Recall previously discovered sources from memory."""
        results = []
        if self._mem and self._enabled:
            try:
                entries = await self._mem.recall(query, limit=limit, tiers=["long", "reflective"])
                for e in entries:
                    if "source" in e.tags or "source" in e.source:
                        results.append({
                            "content": e.content,
                            "timestamp": e.timestamp,
                            "tags": e.tags,
                            "metadata": e.metadata,
                        })
            except Exception as e:
                logger.debug("Memory recall failed: %s", e)

        if self._graphiti and self._enabled:
            try:
                graphiti_results = await self._graphiti.search(
                    query=f"source library {query}", num_results=limit
                )
                for r in graphiti_results or []:
                    results.append({
                        "content": r.get("fact", ""),
                        "timestamp": r.get("valid_at", ""),
                        "source": "graphiti",
                    })
            except Exception as e:
                logger.debug("Graphiti recall failed: %s", e)

        return results

    async def get_study_timeline(self, topic: str, limit: int = 20) -> list[dict]:
        """Get study timeline for time-travel: all study events for a topic."""
        results = []
        if self._graphiti and self._enabled:
            try:
                timeline = await self._graphiti.timeline(
                    start_time=None, end_time=None, num_results=limit
                )
                for t in timeline:
                    fact = t.get("fact", "")
                    if topic.lower() in fact.lower() or "source" in fact.lower():
                        results.append({
                            "fact": fact,
                            "timestamp": t.get("valid_at", ""),
                            "source": t.get("source", ""),
                        })
            except Exception as e:
                logger.debug("Graphiti timeline failed: %s", e)
        return results


# ── Singleton ───────────────────────────────────────────────────────────────

_bridge: ResearchMemoryBridge | None = None


def get_memory_bridge() -> ResearchMemoryBridge:
    global _bridge
    if _bridge is None:
        _bridge = ResearchMemoryBridge()
    return _bridge
