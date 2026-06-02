"""Research-Development Loop.

Orchestrates cycles of:
  1. Research — deep research on a topic, branch on future avenues
  2. Develop — scan findings for self-improvement patterns, apply changes
  3. Reflect — write reflection to vault, log to reflective memory

Each iteration seeds the next from the accumulated findings.
After N iterations, produces a summary report.

Usage:
    from helos.research.loop import ResearchDevLoop
    loop = ResearchDevLoop()
    report = loop.run(starting_query="personal knowledge management systems",
                      iterations=3, branch_depth="quick")
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from helos.research.pipeline import ResearchPipeline
from helos.research.branch import branch_on_avenues
from helos.research.skills import (
    skills,
    _extract_future_exploration,
    _extract_actionable,
)
from helos.research.wiki import (
    ResearchNote,
    format_wiki_page,
    update_wiki_page,
    _slugify,
    _generate_tags,
)
from helos.research.self_improve import engine as self_improve_engine
from helos.knowledge.obsidian import ObsidianBridge

logger = logging.getLogger("helos.research.loop")


@dataclass
class LoopIteration:
    number: int
    query: str
    research_result: dict = field(default_factory=dict)
    branches: list[dict] = field(default_factory=list)
    improvements: list[dict] = field(default_factory=list)
    reflection_path: str = ""
    elapsed: float = 0.0


@dataclass
class LoopReport:
    starting_query: str
    iterations: int
    results: list[LoopIteration] = field(default_factory=list)
    total_elapsed: float = 0.0
    total_sources: int = 0
    total_branches: int = 0
    total_improvements: int = 0
    vault_wiki_path: str = ""

    def to_dict(self) -> dict:
        return {
            "starting_query": self.starting_query,
            "iterations": self.iterations,
            "total_elapsed": round(self.total_elapsed, 2),
            "total_sources": self.total_sources,
            "total_branches": self.total_branches,
            "total_improvements": self.total_improvements,
            "vault_wiki_path": self.vault_wiki_path,
            "iterations": [
                {
                    "num": i.number,
                    "query": i.query[:80],
                    "research_phases": i.research_result.get("phases_completed", 0),
                    "sources": i.research_result.get("sources_found", 0),
                    "branches": len(i.branches),
                    "improvements": len(i.improvements),
                    "elapsed": round(i.elapsed, 2),
                    "reflection": i.reflection_path,
                }
                for i in self.results
            ],
        }


_BRANCH_TOPICS = [
    "memory architectures for AI agents and knowledge retrieval systems",
    "Obsidian plugin ecosystem and community integration patterns",
    "markdown-based knowledge management and bidirectional linking strategies",
    "AI-assisted note-taking and auto-categorization techniques",
    "graph-based knowledge representation for personal knowledge bases",
    "agent memory systems and long-term context retention",
    "embedding-based semantic search for personal knowledge management",
    "federated knowledge management across multiple agent instances",
    "self-improving systems that learn from research feedback loops",
    "integration patterns between knowledge graphs and LLM memory systems",
]


_BRANCH_TOPICS = [
    "memory architectures for AI agents and knowledge retrieval systems",
    "Obsidian plugin ecosystem and community integration patterns",
    "markdown-based knowledge management and bidirectional linking strategies",
    "AI-assisted note-taking and auto-categorization techniques",
    "graph-based knowledge representation for personal knowledge bases",
    "agent memory systems and long-term context retention",
    "embedding-based semantic search for personal knowledge management",
    "federated knowledge management across multiple agent instances",
    "self-improving systems that learn from research feedback loops",
    "integration patterns between knowledge graphs and LLM memory systems",
]


def _next_query(
    starting_query: str,
    future: dict[str, list[str]],
    current_query: str,
    accumulated_summaries: list[str],
    iteration: int,
    relevance_engine: Any = None,
) -> str:
    """Generate the next iteration's query by branching on findings."""
    # 0) PREFER: Use relevance engine if available
    if relevance_engine is not None:
        try:
            rec = relevance_engine.get_top_recommendation(
                exclude_topics=[starting_query, current_query],
                min_score=0.3,
            )
            if rec:
                seed = rec.suggested_queries[0] if rec.suggested_queries else rec.topic
                logger.info("Relevance engine seed: %s (score=%.2f)", seed[:80], rec.combined_score)
                return seed
        except Exception as e:
            logger.warning("Relevance engine get_top_recommendation failed: %s", e)

    # 1) Prefer a concrete avenue from future exploration
    if future:
        top_topic = next(iter(future))
        avenues = future[top_topic]
        if avenues:
            avenue = avenues[0]
            # Remove signal words to get the core research direction
            clean = avenue.strip().rstrip(".")
            for prefix in ["Research ", "Investigate ", "Explore ", "Study ",
                           "Develop ", "Design ", "Benchmark ", "Compare ",
                           "Examine "]:
                if clean.startswith(prefix):
                    clean = clean[len(prefix):]
                    break
            return f"{starting_query}: {clean}"

    # 2) If future has topics with no avenues, use the topic directly
    if future:
        top_topic = next(iter(future))
        return f"{starting_query}: {top_topic}"

    # 3) Fall back to pre-defined branch topics, cycling by iteration
    idx = iteration % len(_BRANCH_TOPICS)
    return f"{starting_query}: {_BRANCH_TOPICS[idx]}"


class ResearchDevLoop:
    """Orchestrate iterative R&D cycles with branching and self-improvement."""

    def __init__(self):
        self._pipeline = ResearchPipeline()

    def run(
        self,
        starting_query: str,
        iterations: int = 3,
        branch_depth: str = "quick",
        use_relevance_engine: bool = True,
    ) -> LoopReport:
        report = LoopReport(
            starting_query=starting_query,
            iterations=iterations,
        )
        pipeline_start = time.time()
        current_query = starting_query
        accumulated_summaries: list[str] = []
        accumulated_points: list[str] = []
        all_branches: list[dict] = []
        all_improvements: list[dict] = []
        previous_future: dict[str, list[str]] = {}

        # Optionally inject the relevance engine for query seeding
        relevance_engine = None
        if use_relevance_engine:
            try:
                from helos.research.relevance_engine import get_relevance_engine
                relevance_engine = get_relevance_engine()
                logger.info("Relevance engine injected into R&D loop")
            except Exception as e:
                logger.warning("Relevance engine not available: %s", e)

        for i in range(iterations):
            logger.info("=" * 50)
            logger.info("R&D Iteration %d/%d: %s", i + 1, iterations, current_query[:80])
            logger.info("=" * 50)

            iter_start = time.time()
            iteration = LoopIteration(number=i + 1, query=current_query)

            # ── Phase 1: Research ─────────────────────────────────
            result = self._pipeline.run(query=current_query, depth="deep")
            iteration.research_result = result
            summary = result.get("synthesis_summary", "")
            points = []  # we'll get from the vault note later

            accumulated_summaries.append(summary)
            sources_found = result.get("sources_found", 0)
            report.total_sources += sources_found

            # Extract key points from search result snippets
            from helos.research.skills import _synthesize
            raw_key_points = [
                f"Found {sources_found} sources on: {current_query[:60]}",
            ]
            for pt in raw_key_points:
                if pt not in accumulated_points:
                    accumulated_points.append(pt)

            # ── Phase 2: Branch on future avenues ──────────────────
            # Build future exploration from ALL accumulated summaries
            if accumulated_summaries:
                future = _extract_future_exploration(
                    accumulated_summaries, accumulated_points
                )
            else:
                future = previous_future
            previous_future = future

            children = branch_on_avenues(
                parent_query=current_query,
                future_exploration=future,
                depth=branch_depth,
                max_branches=4,
            )
            iteration.branches = children
            all_branches.extend(children)
            report.total_branches += len(children)

            # Accumulate child data for next iteration
            for c in children:
                if c.get("summary"):
                    accumulated_summaries.append(c["summary"])
                    accumulated_points.append(f"Branch: {c['query'][:80]}")

            # ── Phase 3: Self-improvement ──────────────────────────
            tags = _generate_tags(current_query, list(future.keys()))
            improvements = self_improve_engine.scan_and_apply(
                summary=summary,
                tags=tags,
                query=current_query,
            )
            iteration.improvements = improvements
            all_improvements.extend(improvements)
            report.total_improvements += len(improvements)

            # ── Phase 4: Write wiki vault note ────────────────────
            slug = _slugify(current_query, 40)
            wiki_path = f"Research/{slug}.md"
            bridge = ObsidianBridge()
            existing = bridge.read_note(wiki_path)

            # Build backlinks from branches
            backlinks = []
            for c in children:
                child_slug = c.get("slug", "")
                if child_slug:
                    backlinks.append(f"[[research/{child_slug}]]")

            # Build pass data for wiki
            pass_data = {
                "pass_num": i + 1,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "summary": summary,
                "key_points": accumulated_points[:10] if accumulated_points else [],
                "sources": [],
                "total_sources": sources_found,
            }

            if existing:
                body = update_wiki_page(
                    existing_body=existing,
                    new_pass=pass_data,
                    query=current_query,
                    slug=slug,
                    future_exploration=future,
                    backlinks=backlinks,
                )
            else:
                # First write
                # Extract key_points from result (we don't have them directly)
                key_points = accumulated_points[:15] if accumulated_points else []

                note = ResearchNote(
                    title=f"Research: {current_query[:60]}",
                    slug=slug,
                    query=current_query,
                    tags=_generate_tags(current_query, list(future.keys())),
                    aliases=[slug],
                    passes=[pass_data],
                    backlinks=backlinks,
                    future_exploration=future,
                    executive_summary=summary,
                    key_points=key_points,
                    actionable=_extract_actionable(accumulated_summaries),
                    created=datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    updated=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
                )
                body = format_wiki_page(note)

            bridge.write_note(wiki_path, body)
            if not report.vault_wiki_path:
                report.vault_wiki_path = wiki_path

            # ── Phase 5: Reflect ───────────────────────────────────
            reflection = self._write_reflection(iteration, i)
            iteration.reflection_path = reflection

            iteration.elapsed = time.time() - iter_start
            report.results.append(iteration)

            # ── Seed next query ────────────────────────────────────
            if i < iterations - 1:
                # Next query: always branch onto a new angle
                next_query = _next_query(starting_query, future, current_query,
                                         accumulated_summaries, i,
                                         relevance_engine=relevance_engine)
                current_query = next_query[:120]
                logger.info("Next iteration query: %s", current_query[:80])

        report.total_elapsed = time.time() - pipeline_start

        # Write final summary
        self._write_final_report(report)

        return report

    def _write_reflection(self, iteration: LoopIteration, idx: int) -> str:
        """Write iteration reflection to vault."""
        from helos.memory.base import MemoryEntry
        from helos.memory.reflective import ReflectiveMemory
        from helos.kernel.config import config

        lines = [
            f"# R&D Iteration {iteration.number} Reflection",
            "",
            f"**Query**: {iteration.query}",
            f"**Completed**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            f"**Elapsed**: {round(iteration.elapsed, 2)}s",
            "",
            "## Research",
            f"- Phases completed: {iteration.research_result.get('phases_completed', 0)}",
            f"- Sources found: {iteration.research_result.get('sources_found', 0)}",
            "",
            "## Branches",
        ]
        for b in iteration.branches:
            lines.append(f"- **{b.get('topic', '?')}**: {b.get('query', '')[:60]} → {b.get('vault_note', '')}")
        lines += ["", "## Improvements"]
        for imp in iteration.improvements:
            lines.append(f"- **{imp.get('pattern', '?')}**: {imp.get('description', '')}")
        lines += ["", "## Next", "- Seed for next iteration: `{query}`".format(
            query=iteration.query[:80])]

        body = "\n".join(lines)

        # Write to vault
        from helos.knowledge.obsidian import ObsidianBridge
        bridge = ObsidianBridge()
        date_str = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        path = f"Reflections/rd_iteration_{iteration.number}_{date_str}.md"
        bridge.write_note(path, body)

        # Also store in reflective memory
        memory = ReflectiveMemory(config)
        memory.store(MemoryEntry(
            content=body[:500],
            tier="reflective",
            tags=["research-development", "loop", f"iteration-{iteration.number}"],
        ))

        return path

    def _write_final_report(self, report: LoopReport):
        """Write the overall R&D loop summary to vault."""
        lines = [
            "# R&D Loop Summary",
            "",
            f"**Starting Query**: {report.starting_query}",
            f"**Iterations**: {report.iterations}",
            f"**Total Elapsed**: {round(report.total_elapsed, 2)}s",
            f"**Total Sources**: {report.total_sources}",
            f"**Total Branches**: {report.total_branches}",
            f"**Total Improvements**: {report.total_improvements}",
            f"**Main Wiki Page**: [[{report.vault_wiki_path.replace('.md', '')}]]",
            "",
            "## Iteration Summary",
        ]
        for it in report.results:
            lines += [
                "",
                f"### Iteration {it.number}: {it.query[:80]}",
                f"- Research: {it.research_result.get('phases_completed', 0)} phases, "
                f"{it.research_result.get('sources_found', 0)} sources",
                f"- Branches: {len(it.branches)}",
                f"- Improvements: {len(it.improvements)}",
                f"- Elapsed: {round(it.elapsed, 2)}s",
                f"- Reflection: [[{it.reflection_path.replace('.md', '')}]]",
            ]

        lines += ["", "## All Branches"]
        for b in report.results:
            for child in b.branches:
                lines.append(f"- **{child.get('topic', '?')}**: [[research/{child.get('slug', '')}]]")
                lines.append(f"  - Query: {child.get('query', '')[:80]}")
                lines.append(f"  - Sources: {child.get('sources', 0)}")

        lines += ["", "## All Improvements"]
        for b in report.results:
            for imp in b.improvements:
                lines.append(f"- **{imp.get('pattern', '?')}**: {imp.get('description', '')}")

        body = "\n".join(lines)
        from helos.knowledge.obsidian import ObsidianBridge
        bridge = ObsidianBridge()
        date_str = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        bridge.write_note(f"Research/rd_loop_summary_{date_str}.md", body)
