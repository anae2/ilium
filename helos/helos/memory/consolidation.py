"""
Memory Consolidation Engine.

Promotes memories across tiers and extracts insights.
Triggered periodically (cron) or on-demand.

Three consolidation strategies:
    1. Promote: Working → Short → Long (Graphiti)
    2. Dedup: Remove redundant entries across tiers
    3. Insight: Extract patterns from accumulated memories → Reflective tier
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

logger = logging.getLogger("helos.memory.consolidation")


class ConsolidationEngine:
    """
    Consolidates memories across tiers.

    Uses MemoryModule for actual storage — this engine handles the
    policy of what to promote, deduplicate, and extract.
    """

    def __init__(self, memory_module=None):
        self.mem = memory_module

    async def consolidate(self, tier: str = "all") -> dict:
        """
        Run consolidation.

        Args:
            tier: "all", "working", "short", "long", or "reflective"

        Returns:
            Stats dict with counts of promoted, deduped, insights
        """
        if self.mem is None:
            logger.warning("ConsolidationEngine: no MemoryModule set")
            return {"error": "no_memory_module"}

        stats = {
            "promoted_short_to_long": 0,
            "promoted_working_to_short": 0,
            "insights_extracted": 0,
            "errors": 0,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            result = await self.mem.consolidate()
            stats.update(result)
        except Exception as e:
            logger.error(f"Consolidation failed: {e}")
            stats["errors"] += 1

        return stats

    async def promote_recent(self, limit: int = 50) -> int:
        """
        Explicitly promote recent short-term memories to Graphiti long-tier.
        Useful after intensive research sessions.
        """
        if self.mem is None:
            return 0

        recent_entries = self.mem.short_term.entries()[-limit:]
        promoted = 0

        for entry in recent_entries:
            if len(entry.content) < 30:
                continue
            try:
                # Direct store to Graphiti (bypass working tier)
                result = await self.mem.store_long(
                    content=entry.content,
                    source=entry.source,
                    tags=entry.tags,
                )
                if result:
                    promoted += 1
            except Exception as e:
                logger.debug(f"Promote failed for entry {entry.id}: {e}")

        if promoted:
            logger.info(f"Promoted {promoted} short-term entries to Graphiti")
        return promoted

    async def extract_insights(self) -> list[str]:
        """
        Extract insights from accumulated memories and store in reflective tier.
        Simple heuristic: find frequently occurring topics/sources.
        """
        if self.mem is None:
            return []

        working_entries = self.mem.working.entries()
        short_entries = self.mem.short_term.entries()

        # Count source frequencies
        source_counts: dict[str, int] = {}
        for entry in working_entries + short_entries:
            src = entry.source
            source_counts[src] = source_counts.get(src, 0) + 1

        insights = []
        for src, count in sorted(source_counts.items(), key=lambda x: -x[1])[:5]:
            if count >= 3:
                insight = (
                    f"Source '{src}' produced {count} memory entries in recent sessions. "
                    f"This source is highly active."
                )
                insights.append(insight)
                try:
                    await self.mem.store_reflective(
                        content=insight,
                        source="consolidation_engine",
                        tags=["insight", "source_activity"],
                    )
                except Exception:
                    pass

        return insights
