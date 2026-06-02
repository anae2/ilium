"""
Knowledge Loop Wiring — Connects research, learning, encyclopedia, and memory.

This module wires the complete loop:
  Research output → KnowledgePipeline (decompose → Graphiti)
  Graphiti changes → LearningModule (detect new/contradictions)
  Learning events → EncyclopediaAutoUpdater (vault/wiki sync)
  Encyclopedia changes → MemoryModule (long-term recall)
  Memory recall → context for next research cycle

Event Flow:
  research.complete
    → ResearchKnowledgePipeline.ingest_research()
      → Graphiti.remember() [episodes with entities]
      → research_knowledge event published
        → LearningModule.on_knowledge_event()
          → Detects new/deepening/contradiction
          → learning.synthesis_complete published
            → EncyclopediaAutoUpdater.update_from_events()
              → Wiki notes created/updated in vault
              → MOCs updated
              → Links index updated
            → memory.stored [reflective tier]

Usage:
    from helos.knowledge_loop import KnowledgeLoop
    loop = KnowledgeLoop()
    await loop.initialize()    # Wire all callbacks
    # After that, research completion automatically triggers the full loop.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

logger = logging.getLogger("helos.knowledge_loop")


class KnowledgeLoop:
    """
    Orchestrates the complete research → knowledge → learning → encyclopedia loop.

    Initialization wires all the callbacks between modules so that
    research completion automatically flows through the entire pipeline.
    """

    def __init__(self):
        self._initialized = False
        self._stats = {
            "research_ingested": 0,
            "reflections_ingested": 0,
            "breakpoints_processed": 0,
            "learning_events": 0,
            "encyclopedia_updates": 0,
            "total_graphiti_episodes": 0,
        }

    async def initialize(self, event_bridge=None, memory_module=None):
        """
        Wire all callbacks between modules.

        Args:
            event_bridge: EventBridge instance for publishing events
            memory_module: MemoryModule instance for storing reflections
        """
        from helos.research.research_knowledge_pipeline import get_knowledge_pipeline
        from helos.learning import get_learning_module
        from helos.encyclopedia import get_encyclopedia_updater

        self.rkp = get_knowledge_pipeline()
        self.lm = get_learning_module()
        self.ea = get_encyclopedia_updater()

        # Wire memory callback (store learning events in MemoryModule)
        async def memory_cb(**kwargs):
            if memory_module:
                try:
                    await memory_module.store(**kwargs)
                except Exception:
                    pass

        # Wire event callback (publish knowledge events to EventBridge)
        async def event_cb(event_type, data):
            if event_bridge:
                try:
                    event_bridge.publish(event_type, data)
                except Exception:
                    pass

        # Wire vault callback (trigger encyclopedia from learning events)
        async def vault_cb(events, source):
            try:
                result = await self.ea.update_from_events(events)
                self._stats["encyclopedia_updates"] += result.notes_created
            except Exception as e:
                logger.debug("Encyclopedia update from learning failed: %s", e)

        self.rkp.set_callbacks(memory_cb=memory_cb, event_cb=event_cb)
        self.lm.set_callbacks(vault_cb=vault_cb)

        self._event_bridge = event_bridge
        self._memory_module = memory_module
        self._initialized = True

        logger.info("KnowledgeLoop initialized: research → knowledge → learning → encyclopedia")

    async def on_research_complete(self, research_result: dict):
        """
        Called when research pipeline completes.
        Triggers: decompose → Graphiti → learning → encyclopedia.
        """
        if not self._initialized:
            logger.warning("KnowledgeLoop not initialized — skipping")
            return

        # Step 1: Decompose research into knowledge units, store in Graphiti
        ingestion = await self.rkp.ingest_research(research_result)
        self._stats["research_ingested"] += 1
        self._stats["total_graphiti_episodes"] += len(ingestion.episodes_created)

        # Step 2: If learning module has data, trigger synthesis
        if self.lm and ingestion.units_created > 0:
            # Create a learning event from the research
            learning_data = {
                "daimon": research_result.get("daimon", "thoth"),
                "units_count": ingestion.units_created,
                "episodes_count": len(ingestion.episodes_created),
                "domain": ingestion.domain,
            }
            events = await self.lm.on_knowledge_event(
                "knowledge.research_ingested", learning_data
            )
            self._stats["learning_events"] += len(events)

    async def on_reflection(self, reflection_result: dict):
        """Called when Daimon self-reflection completes."""
        if not self._initialized:
            return
        ingestion = await self.rkp.ingest_reflection(reflection_result)
        self._stats["reflections_ingested"] += 1
        if ingestion.units_created > 0:
            events = await self.lm.on_knowledge_event(
                "knowledge.reflection_ingested", ingestion
            )
            self._stats["learning_events"] += len(events)

    async def on_workflow_breakpoint(self, breakpoint: dict):
        """Called at workflow reflection breakpoints."""
        if not self._initialized:
            return
        ingestion = await self.rkp.ingest_workflow_breakpoint(breakpoint)
        self._stats["breakpoints_processed"] += 1
        if ingestion.units_created > 0:
            events = await self.lm.on_knowledge_event(
                "knowledge.workflow_breakpoint", ingestion
            )
            self._stats["learning_events"] += len(events)

    async def on_manual_knowledge(self, subject: str, predicate: str, obj: str,
                                  context: str = "", source: str = "Helen"):
        """Called when Helen provides knowledge manually."""
        if not self._initialized:
            return
        await self.rkp.ingest_manual(subject, predicate, obj, context, source)

    async def full_sync(self):
        """
        Full synchronization pass (run on demand or via cron).
        Reads all Graphiti knowledge and rebuilds encyclopedia.
        """
        if not self._initialized:
            return
        result = await self.ea.full_sync()
        self._stats["encyclopedia_updates"] += result.notes_created
        return result

    async def periodic_synthesis(self):
        """Periodic cross-domain synthesis (run via cron)."""
        if not self._initialized:
            return
        events = await self.lm.synthesize_periodic()
        if events:
            result = await self.ea.update_from_events(events)
            self._stats["learning_events"] += len(events)
            self._stats["encyclopedia_updates"] += result.notes_created

    def get_stats(self) -> dict:
        return dict(self._stats)


# ── Singleton ───────────────────────────────────────────────────────────────

_loop: KnowledgeLoop | None = None


def get_knowledge_loop() -> KnowledgeLoop:
    global _loop
    if _loop is None:
        _loop = KnowledgeLoop()
    return _loop
