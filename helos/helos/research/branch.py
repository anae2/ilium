"""Branching research engine.

After a research pass completes, the branching engine takes the "Future
Exploration" avenues and spawns child research passes on each subtopic.
The parent note links to children via [[wikilinks]], and children
reference the parent via their Backlinks section.

Usage:
    from helos.research.branch import branch_on_avenues
    children = branch_on_avenues(parent_query, future_exploration, depth="quick")
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from helos.research.pipeline import ResearchPipeline
from helos.research.skills import skills
from helos.research.wiki import _slugify

logger = logging.getLogger("helos.research.branch")


def _avenue_to_query(topic: str, avenue: str) -> str:
    """Convert a future exploration avenue into a concrete research query."""
    # Take the avenue text and prefix with the topic
    clean = avenue.strip().rstrip(".")
    if not clean:
        return topic
    # Remove leading "Research", "Investigate", "Explore", "Study", "Develop", "Design", "Benchmark", "Compare", "Examine"
    clean = clean.split(" ", 1)[-1] if clean.split()[0].lower() in {
        "research", "investigate", "explore", "study", "develop", "design",
        "benchmark", "compare", "examine",
    } and " " in clean else clean
    return f"{topic}: {clean}"


def branch_on_avenues(
    parent_query: str,
    future_exploration: dict[str, list[str]],
    parent_slug: str = "",
    depth: str = "quick",
    max_branches: int = 5,
) -> list[dict]:
    """Spawn child research passes from future exploration avenues.

    Each avenue topic becomes a separate research query.  Results include
    the child's vault note path and wiki links for cross-referencing.

    Returns a list of result dicts:
        {topic, query, slug, vault_note, summary, sources, elapsed}
    """
    pipeline = ResearchPipeline()
    children: list[dict] = []

    for topic, avenues in future_exploration.items():
        if len(children) >= max_branches:
            break
        for avenue in avenues[:2]:  # max 2 per topic
            if len(children) >= max_branches:
                break
            query = _avenue_to_query(topic, avenue)
            slug = _slugify(query, 40)
            logger.info("Branching: %s -> %s", parent_query[:40], query[:60])

            try:
                result = pipeline.run(query=query, depth=depth)
                children.append({
                    "topic": topic,
                    "query": query,
                    "slug": slug,
                    "vault_note": result.get("vault_note", ""),
                    "summary": result.get("synthesis_summary", "")[:300],
                    "sources": result.get("sources_found", 0),
                    "elapsed": result.get("elapsed_seconds", 0),
                    "phases": result.get("phases_completed", 0),
                    "errors": result.get("errors", []),
                })
            except Exception as e:
                logger.warning("Branch failed for '%s': %s", query[:60], e)

    return children
