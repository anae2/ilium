#!/usr/bin/env python3
"""
Research Report Writer — Deep synthesis reports for Helos Obsidian vault.

Produces rich, structured markdown reports with:
- YAML frontmatter (tags, aliases, date, source count, report type)
- Executive summary (3-5 paragraphs, human-readable)
- Thematic sections with harvested implementation details
- Cross-references as [[wikilinks]] for Obsidian graph integration
- Source bibliography with full URLs
- Actionable items with priority ratings
- Future exploration map linked to related research
- Obsidian-compatible callouts and tags

Reports are written to C:\\Ilium\\helos\\vault\\Research\\ and indexed into ChromaDB.
"""

from __future__ import annotations

import hashlib
import logging
import re
import textwrap
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.research.report_writer")

REPORTS_DIR = Path("C:/Ilium/helos/vault/Research")
HELEN_OBSIDIAN = Path("C:/Users/Illum/Documents/Obsidian Vault")


class ReportType(Enum):
    DEEP_RESEARCH = "deep-research"
    HARVEST = "harvest"           # implementation detail harvesting
    COMPARATIVE = "comparable"    # project comparison synthesis
    TECHNICAL = "technical"       # technical deep-dive
    SURVEY = "survey"             # landscape survey


class Priority(Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


@dataclass
class SourceRef:
    """A single research source."""
    url: str
    title: str = ""
    snippet: str = ""
    accessed: str = ""
    relevance: float = 0.5

    def __post_init__(self):
        if not self.accessed:
            self.accessed = datetime.now(timezone.utc).strftime("%Y-%m-%d")


@dataclass
class ActionableItem:
    """An actionable insight from research."""
    text: str
    priority: Priority = Priority.MEDIUM
    category: str = "general"
    effort: str = "medium"  # low / medium / high


@dataclass
class FutureAvenue:
    """A future research direction."""
    title: str
    description: str
    related_topics: list[str] = field(default_factory=list)
    priority: Priority = Priority.MEDIUM


@dataclass
class ResearchReport:
    """Complete research report data model."""
    title: str
    query: str
    report_type: ReportType
    date: str = ""
    tags: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)
    related_reports: list[str] = field(default_factory=list)  # [[wikilinks]]
    executive_summary: str = ""
    sections: list[tuple[str, str]] = field(default_factory=list)  # [(heading, content)]
    key_findings: list[str] = field(default_factory=list)
    implementation_details: list[tuple[str, str, str]] = field(default_factory=list)  # [(title, detail, source)]
    sources: list[SourceRef] = field(default_factory=list)
    actionable_items: list[ActionableItem] = field(default_factory=list)
    future_avenues: list[FutureAvenue] = field(default_factory=list)
    obsidian_callouts: list[tuple[str, str]] = field(default_factory=list)  # [(type, content)]
    passes: int = 1
    total_sources: int = 0
    elapsed_seconds: float = 0.0
    errors: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.date:
            self.date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if not self.tags:
            self.tags = self._auto_tags()

    def _auto_tags(self) -> list[str]:
        base = ["research", "helos"]
        type_tags = {
            ReportType.DEEP_RESEARCH: ["deep-research"],
            ReportType.HARVEST: ["harvest", "implementation"],
            ReportType.COMPARATIVE: ["comparison", "survey"],
            ReportType.TECHNICAL: ["technical", "architecture"],
            ReportType.SURVEY: ["survey", "landscape"],
        }
        base.extend(type_tags.get(self.report_type, []))
        # Extract topic tags from query
        topic_words = [w.lower() for w in self.query.split() if len(w) > 4]
        base.extend(topic_words[:3])
        return list(dict.fromkeys(base))  # dedupe preserving order


class ReportWriter:
    """Writes ResearchReport objects to Obsidian-compatible markdown files."""

    def __init__(self, vault_path: str | Path = REPORTS_DIR):
        self.vault_path = Path(vault_path)
        self.vault_path.mkdir(parents=True, exist_ok=True)

    def write(self, report: ResearchReport) -> Path:
        """Render and write a research report. Returns the file path."""
        slug = self._slugify(report.title)
        filename = f"{slug}.md"
        filepath = self.vault_path / filename

        content = self._render(report)
        filepath.write_text(content, encoding="utf-8")
        logger.info("Report written: %s (%d bytes)", filepath, len(content))

        # Also write to Helena's Obsidian vault
        helen_path = HELEN_OBSIDIAN / "Research"
        helen_path.mkdir(parents=True, exist_ok=True)
        helen_filepath = helen_path / filename
        helen_filepath.write_text(content, encoding="utf-8")
        logger.info("Report mirrored to Helena's vault: %s", helen_filepath)

        return filepath

    def _render(self, r: ResearchReport) -> str:
        parts: list[str] = []

        # ── YAML Frontmatter ──
        parts.append("---")
        parts.append(f'title: "{r.title}"')
        parts.append(f"date: {r.date}")
        parts.append(f"type: {r.report_type.value}")
        parts.append(f"tags: [{', '.join(r.tags)}]")
        if r.aliases:
            parts.append(f"aliases: [{', '.join(r.aliases)}]")
        parts.append(f"passes: {r.passes}")
        parts.append(f"total_sources: {r.total_sources}")
        if r.related_reports:
            parts.append(f"related: [{', '.join(r.related_reports)}]")
        parts.append("---")
        parts.append("")

        # ── Title & Overview ──
        parts.append(f"# {r.title}")
        parts.append("")
        parts.append(f"> Research query: *{r.query}*  ")
        parts.append(f"> Generated: {r.date} | Passes: {r.passes} | Sources: {r.total_sources}")
        parts.append("")

        # ── Obsidian Callouts (if any) ──
        if r.obsidian_callouts:
            for ctype, ccontent in r.obsidian_callouts:
                parts.append(f"> [!{ctype}]")
                for line in ccontent.split("\n"):
                    parts.append(f"> {line}")
                parts.append("")

        # ── Executive Summary ──
        parts.append("## Executive Summary")
        parts.append("")
        parts.append(r.executive_summary)
        parts.append("")

        # ── Key Findings ──
        if r.key_findings:
            parts.append("## Key Findings")
            parts.append("")
            for i, finding in enumerate(r.key_findings, 1):
                parts.append(f"{i}. {finding}")
            parts.append("")

        # ── Main Sections ──
        for heading, content in r.sections:
            parts.append(f"## {heading}")
            parts.append("")
            parts.append(content)
            parts.append("")

        # ── Implementation Details (harvested code/patterns) ──
        if r.implementation_details:
            parts.append("## Harvested Implementation Details")
            parts.append("")
            for title, detail, source in r.implementation_details:
                parts.append(f"### {title}")
                parts.append("")
                parts.append(detail)
                if source:
                    parts.append("")
                    parts.append(f"*Source: {source}*")
                parts.append("")

        # ── Actionable Items ──
        if r.actionable_items:
            parts.append("## Actionable Items")
            parts.append("")
            parts.append("| Priority | Category | Item | Effort |")
            parts.append("|----------|----------|------|--------|")
            for item in sorted(r.actionable_items, key=lambda x: list(Priority).index(x.priority)):
                parts.append(f"| {item.priority.value} | {item.category} | {item.text} | {item.effort} |")
            parts.append("")

        # ── Future Exploration ──
        if r.future_avenues:
            parts.append("## Future Exploration")
            parts.append("")
            for avenue in r.future_avenues:
                parts.append(f"### {avenue.title}")
                parts.append("")
                parts.append(avenue.description)
                if avenue.related_topics:
                    parts.append("")
                    links = " ".join(f"[[{t}]]" for t in avenue.related_topics)
                    parts.append(f"Related: {links}")
                parts.append("")

        # ── Related Reports (wikilinks) ──
        if r.related_reports:
            parts.append("## Related Research")
            parts.append("")
            for rel in r.related_reports:
                parts.append(f"- [[{rel}]]")
            parts.append("")

        # ── Sources Bibliography ──
        if r.sources:
            parts.append("## Sources")
            parts.append("")
            for i, src in enumerate(r.sources, 1):
                title = src.title or src.url[:80]
                parts.append(f"{i}. [{title}]({src.url})")
                if src.snippet:
                    snippet = src.snippet[:200].replace("\n", " ")
                    parts.append(f"   > {snippet}")
                parts.append(f"   *Accessed: {src.accessed} | Relevance: {src.relevance:.1f}*")
                parts.append("")

        # ── Metadata Footer ──
        parts.append("---")
        parts.append("")
        parts.append(f"*Report generated by Thoth Research Engine*  ")
        parts.append(f"*Helos Research Report System v1.0*  ")
        parts.append(f"*Elapsed: {r.elapsed_seconds:.1f}s | Errors: {len(r.errors)}*")

        return "\n".join(parts)

    @staticmethod
    def _slugify(title: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9\s-]", "", title.lower())
        slug = re.sub(r"\s+", "-", slug.strip())
        slug = re.sub(r"-+", "-", slug)
        return slug[:80].strip("-")


# ── Convenience: write from a pipeline result dict ──

def write_report_from_pipeline(
    result: dict,
    report_type: ReportType = ReportType.DEEP_RESEARCH,
    synthesis_notes: str = "",
    extra_sections: list[tuple[str, str]] | None = None,
    actionable: list[ActionableItem] | None = None,
    future: list[FutureAvenue] | None = None,
    callouts: list[tuple[str, str]] | None = None,
) -> Path:
    """Create a report from a ResearchPipeline result dict + analyst synthesis."""
    query = result.get("query", "Untitled")
    sources = result.get("sources", [])
    summary = result.get("synthesis_summary", "")

    report = ResearchReport(
        title=f"Research: {query[:60]}",
        query=query,
        report_type=report_type,
        total_sources=len(sources),
        elapsed_seconds=result.get("elapsed_seconds", 0),
        errors=result.get("errors", []),
        executive_summary=synthesis_notes or summary,
        sources=[
            SourceRef(url=s, relevance=0.7) for s in sources
        ],
    )

    if extra_sections:
        report.sections = extra_sections

    if actionable:
        report.actionable_items = actionable

    if future:
        report.future_avenues = future

    if callouts:
        report.obsidian_callouts = callouts

    writer = ReportWriter()
    return writer.write(report)
