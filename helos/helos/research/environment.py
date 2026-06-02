"""ResearchEnvironment — topic-scoped research context.

A ResearchEnvironment bundles everything known about a topic:
  - All past research notes for that topic
  - All incorporated sources (to avoid re-examining)
  - Key points and executive summaries accumulated so far
  - Current state of knowledge

Before fresh research, the environment filters out already-incorporated
URLs so that each pass explores genuinely new ground.

Usage:
    env = ResearchEnvironment("memory-systems")
    context = env.get_context()
    new_urls = env.filter_new(["https://...", ...])
    env.add_findings(synthesis_dict, note_path="Research/memory.md")
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from helos.research.source_index import get_source_index

logger = logging.getLogger("helos.research.environment")


@dataclass
class EnvironmentContext:
    """Summary of everything known about a topic for prompt context."""

    topic: str
    total_sources_incorporated: int = 0
    total_sources_unincorporated: int = 0
    past_notes: list[dict] = field(default_factory=list)
    incorporated_urls: list[str] = field(default_factory=list)
    key_points: list[str] = field(default_factory=list)
    executive_summaries: list[str] = field(default_factory=list)
    last_active: str = ""

    def to_prompt(self) -> str:
        """Render as context string for an LLM or research pipeline."""
        lines = [
            f"## Research Environment: {self.topic}",
            "",
            f"Sources incorporated: {self.total_sources_incorporated}",
            f"Sources pending: {self.total_sources_unincorporated}",
            f"Past research passes: {len(self.past_notes)}",
            f"Last activity: {self.last_active or 'never'}",
            "",
        ]
        if self.executive_summaries:
            lines.append("### Accumulated Knowledge")
            for s in self.executive_summaries[-5:]:
                lines.append(f"- {s[:300]}")
            lines.append("")
        if self.key_points:
            lines.append("### Established Key Points")
            for p in self.key_points[-10:]:
                lines.append(f"- {p}")
            lines.append("")
        if self.incorporated_urls:
            lines.append("### Already Incorporated Sources")
            for u in self.incorporated_urls[-10:]:
                lines.append(f"- {u}")
            lines.append("")
        return "\n".join(lines)


class ResearchEnvironment:
    """Topic-scoped research context with dedup and state tracking."""

    def __init__(self, topic: str):
        self.topic = topic
        self._index = get_source_index()
        self._past_notes: list[dict] = []
        self._refresh()

    # ── public API ───────────────────────────────────────────────────

    def get_context(self) -> EnvironmentContext:
        """Get the full context for this topic."""
        ctx = EnvironmentContext(topic=self.topic)
        summary = self._index.get_topic_summary(self.topic)
        ctx.total_sources_incorporated = summary["incorporated"]
        ctx.total_sources_unincorporated = summary["unincorporated"]
        ctx.last_active = summary["last_active"]
        ctx.incorporated_urls = summary["urls"]
        ctx.past_notes = self._past_notes

        # Extract key points and summaries from past vault notes
        for note in self._past_notes:
            ctx.key_points.extend(self._extract_key_points(note.get("body", "")))
            ex_summary = self._extract_executive_summary(note.get("body", ""))
            if ex_summary:
                ctx.executive_summaries.append(ex_summary)

        # Also from the source index metadata
        sources = self._index.get_by_topic(self.topic)
        for s in sources:
            if s["status"] == "incorporated":
                meta = self._parse_metadata(s.get("metadata", "{}"))
                if meta.get("key_points"):
                    ctx.key_points.extend(meta["key_points"])

        return ctx

    def filter_new(self, urls: list[str]) -> list[str]:
        """Return only URLs not yet incorporated for this topic."""
        incorporated = self._index.get_incorporated_urls(self.topic)
        return [u for u in urls if u not in incorporated]

    def filter_web_results(self, results: list[dict]) -> list[dict]:
        """Filter web search results to only new, unincorporated URLs."""
        incorporated = self._index.get_incorporated_urls(self.topic)
        filtered = []
        skipped = 0
        for r in results:
            url = r.get("url", "")
            if url not in incorporated:
                filtered.append(r)
            else:
                skipped += 1
        if skipped:
            logger.info("Environment '%s' filtered %d already-incorporated URLs",
                        self.topic, skipped)
        return filtered

    def add_findings(self, synthesis: dict, note_path: str = ""):
        """Register new findings from a research pass."""
        if not synthesis:
            return

        # Register sources
        sources = synthesis.get("sources", [])
        for src in sources:
            self._index.register(
                url=src,
                title=synthesis.get("query", "")[:200],
                topic=self.topic,
                note_path=note_path,
            )

        # Register key points as metadata on incorporated sources
        key_points = synthesis.get("key_points", [])
        meta = {"key_points": key_points[:10], "summary": synthesis.get("summary", "")[:500]}
        for src in sources:
            h = self._index._url_hash(src) if hasattr(self._index, '_url_hash') else ""
            if h:
                existing = self._index._conn.execute(
                    "SELECT id FROM sources WHERE url_hash = ?", (h,)
                ).fetchone()
                if existing:
                    with self._index._conn:
                        self._index._conn.execute(
                            "UPDATE sources SET metadata = ?, status = 'incorporated', "
                            "note_path = ? WHERE id = ?",
                            (self._dump_metadata(meta), note_path, existing["id"]),
                        )

        self._refresh()

    # ── internal ─────────────────────────────────────────────────────

    def _refresh(self):
        """Scan vault for research notes matching this topic."""
        from helos.knowledge.obsidian import ObsidianBridge
        bridge = ObsidianBridge()

        notes = bridge.list_notes("Research")
        self._past_notes = []
        for n in notes:
            body = n.read_text(encoding="utf-8")
            if self.topic.lower() in body.lower()[:500]:
                self._past_notes.append({
                    "path": str(n.relative_to(bridge.vault_path)),
                    "name": n.stem,
                    "body": body[:5000],
                })

    @staticmethod
    def _extract_key_points(body: str) -> list[str]:
        block = re.search(r"## Key Points[ \t]*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
        if not block:
            return []
        return re.findall(r"^- (.+)", block.group(1), re.MULTILINE)

    @staticmethod
    def _extract_executive_summary(body: str) -> str:
        block = re.search(r"## Executive Summary[ \t]*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
        if not block:
            block = re.search(r"## Overview[ \t]*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
        return block.group(1).strip()[:500] if block else ""

    @staticmethod
    def _parse_metadata(raw: str) -> dict:
        try:
            import json
            return json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            return {}

    @staticmethod
    def _dump_metadata(data: dict) -> str:
        import json
        return json.dumps(data, ensure_ascii=False)
