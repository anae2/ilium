"""ResearchLifecycle — top-level manager for the research lifecycle.

Orchestrates:
  - Archiving old research to keep the active set current
  - Culling empty/stale research notes
  - Maintaining topic environments with deduplicated source indexes
  - Running fresh research that only explores genuinely new sources

Usage:
    from helos.research.lifecycle import lifecycle

    # Archive everything older than 30 days
    report = lifecycle.archive_stale(cutoff_days=30)

    # Prepare environment context for a query
    ctx = lifecycle.prepare("personal knowledge management")
    context_str = ctx.to_prompt()

    # Run research with dedup — skips already-incorporated URLs
    result = lifecycle.research(
        query="PKM systems 2026",
        topic="knowledge-management",
        depth="quick",
    )
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from helos.research.archiver import ResearchArchiver
from helos.research.environment import ResearchEnvironment, EnvironmentContext
from helos.research.memory_harness import MemoryHarness
from helos.research.pipeline import ResearchPipeline
from helos.research.source_index import get_source_index

logger = logging.getLogger("helos.research.lifecycle")


class ResearchLifecycle:
    """Coordinator for the full research lifecycle."""

    def __init__(self):
        self.archiver = ResearchArchiver()
        self._pipeline = ResearchPipeline()
        self._index = get_source_index()
        self._env_cache: dict[str, ResearchEnvironment] = {}
        self._harness: MemoryHarness | None = None

    # ── archival ────────────────────────────────────────────────────

    def archive_stale(self, cutoff_days: int = 30,
                      dry_run: bool = False) -> dict[str, Any]:
        """Run full archival policy: cull empty, archive old, mark stale."""
        report = self.archiver.run_policy(cutoff_days=cutoff_days, dry_run=dry_run)
        logger.info(
            "Archive policy: %d culled, %d archived, %d sources marked (%s)",
            report["total_culled"],
            report["total_archived"],
            report["sources_marked_archived"],
            "dry run" if dry_run else "executed",
        )
        return report

    def cull_empty(self, dry_run: bool = False) -> list[dict]:
        """Cull research notes with no findings."""
        return self.archiver.quarantine_empty(dry_run=dry_run)

    def summarize(self, note_path: str) -> str:
        """Generate an archival summary for a specific note."""
        from helos.kernel.config import config
        full = config.vault_path / note_path
        if not full.exists():
            return f"Note not found: {note_path}"
        return self.archiver.summarize_note(full)

    def list_stale(self, cutoff_days: int = 30) -> list[dict]:
        """List notes that would be archived."""
        return self.archiver.list_stale(cutoff_days)

    def list_empty(self) -> list[Path]:
        """List empty research notes."""
        return self.archiver.list_empty()

    # ── environment ──────────────────────────────────────────────────

    def environment(self, topic: str) -> ResearchEnvironment:
        """Get (or create) a research environment for a topic."""
        if topic not in self._env_cache:
            self._env_cache[topic] = ResearchEnvironment(topic)
        return self._env_cache[topic]

    def prepare(self, topic: str) -> EnvironmentContext:
        """Prepare environment context for a topic."""
        env = self.environment(topic)
        return env.get_context()

    def context_prompt(self, topic: str) -> str:
        """Get a prompt-ready context string for a topic."""
        ctx = self.prepare(topic)
        return ctx.to_prompt()

    # ── harness / session management ──────────────────────────────

    @property
    def harness(self) -> MemoryHarness:
        if self._harness is None:
            self._harness = MemoryHarness()
        return self._harness

    def start_session(self, query: str, topic: str = "general",
                      depth: str = "quick",
                      relevance_profile: Any = None) -> str:
        """Explicitly start a research session. Returns session_id."""
        return self.harness.begin_session(
            query=query, topic=topic, depth=depth,
            relevance_profile=relevance_profile,
        )

    def end_session(self) -> dict:
        """Explicitly end the current research session."""
        if self._harness and self._harness.active:
            r = self._harness.close_session()
            self._harness = None
            return r
        return {"status": "not_active"}

    def session_context(self) -> str:
        """Get prompt-ready context from active session."""
        if self._harness and self._harness.active:
            return self._harness.get_session_context()
        return "No active session."

    # ── research with dedup ─────────────────────────────────────────

    def research(self, query: str, topic: str = "general",
                 depth: str = "quick",
                 relevance_profile: Any | None = None,
                 session_id: str | None = None) -> dict[str, Any]:
        """Run research, with optional environment dedup and relevance filtering.

        Args:
            query: Research question.
            topic: Topic for environment dedup.
            depth: ``"quick"`` or ``"deep"``.
            relevance_profile: Optional ``RelevanceProfile`` — scores and
                 filters results against task/project/helos/helen layers.
            session_id: Optional harness session ID. If provided, attaches
                 to an existing session rather than auto-managing.
        """
        env = self.environment(topic)

        # Attach to harness — if session_id given, verify it; else auto-manage
        harness = None
        auto_close = False
        if session_id:
            if self._harness and self._harness.active and self._harness.session_id == session_id:
                harness = self._harness
        else:
            harness = self.harness
            if not harness.active:
                harness.begin_session(query=query, topic=topic,
                                      depth=depth,
                                      relevance_profile=relevance_profile)
                auto_close = True

        result = self._pipeline.run(
            query=query, depth=depth, env=env,
            relevance_profile=relevance_profile,
            harness=harness,
        )

        # Register new sources in the environment's index
        src_urls = result.get("sources", [])
        if src_urls:
            synthesis = {
                "query": query,
                "summary": result.get("synthesis_summary", ""),
                "key_points": [],
                "sources": src_urls,
            }
            note_path = result.get("vault_note", "")
            env.add_findings(synthesis, note_path=note_path)

        # Build dedup report
        context = env.get_context()
        result["topic"] = topic
        result["dedup"] = {
            "topic": topic,
            "skipped_this_pass": result.get("dedup_skipped", 0),
            "total_incorporated": context.total_sources_incorporated,
            "total_unincorporated": context.total_sources_unincorporated,
        }
        result["environment"] = {
            "topic": topic,
            "total_incorporated": context.total_sources_incorporated,
            "total_unincorporated": context.total_sources_unincorporated,
        }
        if harness:
            result["session_id"] = harness.session_id
            result["episodes"] = harness.episode_count

        if auto_close:
            self.end_session()

        return result

    def rd_loop(self, query: str, topic: str = "general",
                iterations: int = 3, depth: str = "quick") -> dict[str, Any]:
        """Run the research-development loop within a topic environment."""
        from helos.research.loop import ResearchDevLoop
        loop = ResearchDevLoop()
        report = loop.run(starting_query=query, iterations=iterations,
                          branch_depth=depth)

        # Register all findings in the environment
        env = self.environment(topic)
        for it in report.results:
            synth = {
                "query": it.query,
                "summary": it.research_result.get("synthesis_summary", ""),
                "key_points": [],
                "sources": [],
            }
            note_path = it.research_result.get("vault_note", "")
            env.add_findings(synth, note_path=note_path)

        return report.to_dict()

    # ── topic management ─────────────────────────────────────────────

    def list_topics(self) -> list[dict]:
        """List all topics tracked in the source index."""
        return self._index.list_topics()

    def topic_summary(self, topic: str) -> dict:
        """Get detailed summary of a topic's research state."""
        return self._index.get_topic_summary(topic)

    def source_stats(self) -> dict:
        """Global source index statistics."""
        return self._index.stats()

    # ── utility ──────────────────────────────────────────────────────

    def deduplicate_search(self, results: list[dict],
                           topic: str = "general") -> list[dict]:
        """Filter search results to exclude already-incorporated sources."""
        env = self.environment(topic)
        return env.filter_web_results(results)

    def show_environment(self, topic: str) -> str:
        """Pretty-print the environment context for a topic."""
        ctx = self.prepare(topic)
        return ctx.to_prompt()


lifecycle = ResearchLifecycle()
