"""Self-improvement engine for Helos.

Scans research findings for patterns that map to actionable system
improvements — config changes, new tool registrations, code patches,
or vault note templates — and applies them.

Patterns are registered as ``ImprovementPattern`` instances.  The engine
matches research text against pattern topics and invokes the handler to
produce the improvement.

Usage:
    from helos.research.self_improve import SelfImprovementEngine
    engine = SelfImprovementEngine()
    results = engine.scan_and_apply(research_summary, research_tags)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

logger = logging.getLogger("helos.research.self_improve")

IMPROVEMENT_LOG = "System/Improvement Log.md"


@dataclass
class ImprovementPattern:
    """A pattern that maps research topics to system improvements."""

    name: str
    description: str
    match_topics: list[str]  # substrings to match in tags/summary
    handler: Callable[[dict], dict[str, Any]]
    """Handler receives {'summary': str, 'tags': list[str], 'query': str}
       and returns {'applied': bool, 'description': str, 'changes': list[str]}"""


class SelfImprovementEngine:
    """Scans research and applies matched improvement patterns."""

    def __init__(self):
        self._patterns: list[ImprovementPattern] = []
        self._register_defaults()

    def register(self, pattern: ImprovementPattern):
        self._patterns.append(pattern)

    def scan_and_apply(
        self,
        summary: str,
        tags: list[str],
        query: str = "",
    ) -> list[dict]:
        """Scan research and apply all matching patterns."""
        results = []
        context = {
            "summary": summary,
            "tags": tags,
            "query": query,
        }

        for pattern in self._patterns:
            match = any(
                topic.lower() in summary.lower()
                or any(topic.lower() in t.lower() for t in tags)
                for topic in pattern.match_topics
            )
            if not match:
                continue

            try:
                result = pattern.handler(context)
                if result.get("applied"):
                    results.append({
                        "pattern": pattern.name,
                        "description": result.get("description", ""),
                        "changes": result.get("changes", []),
                    })
                    logger.info("Self-improvement applied: %s", pattern.name)
            except Exception as e:
                logger.warning("Self-improvement pattern '%s' failed: %s",
                               pattern.name, e)

        if results:
            self._log_improvements(results, query)

        return results

    def _log_improvements(self, results: list[dict], query: str):
        """Write improvement log entry to vault."""
        from helos.knowledge.obsidian import ObsidianBridge

        lines = [
            f"## {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "",
            f"**Source Research**: {query}",
            "",
            "### Improvements Applied",
        ]
        for r in results:
            lines.append(f"- **{r['pattern']}**: {r['description']}")
            for change in r.get("changes", []):
                lines.append(f"  - {change}")

        bridge = ObsidianBridge()
        existing = bridge.read_note(IMPROVEMENT_LOG)
        body = ""
        if existing:
            body = existing.rstrip() + "\n\n" + "\n".join(lines) + "\n"
        else:
            body = (
                "# Improvement Log\n\n"
                "Auto-generated log of self-improvements applied to Helos.\n\n"
                + "\n".join(lines) + "\n"
            )
        bridge.write_note(IMPROVEMENT_LOG, body)

    # ------------------------------------------------------------------
    # Default patterns
    # ------------------------------------------------------------------

    def _register_defaults(self):
        self.register(ImprovementPattern(
            name="obsidian-plugin-registration",
            description="Register discovered Obsidian plugins in Helos config",
            match_topics=["obsidian plugin", "obsidian integration",
                          "plugin integration", "obsidian community plugin"],
            handler=_pattern_obsidian_plugin,
        ))

        self.register(ImprovementPattern(
            name="memory-architecture-enhancement",
            description="Suggest memory tier or retrieval improvements",
            match_topics=["memory architecture", "memory system",
                          "retrieval", "rag", "vector store",
                          "knowledge graph storage"],
            handler=_pattern_memory_enhancement,
        ))

        self.register(ImprovementPattern(
            name="pipeline-optimization",
            description="Optimize research pipeline based on findings",
            match_topics=["pipeline", "research pipeline", "workflow",
                          "orchestration", "automation"],
            handler=_pattern_pipeline_optimization,
        ))

        self.register(ImprovementPattern(
            name="vault-template-creation",
            description="Create new vault templates based on research patterns",
            match_topics=["template", "note-taking", "knowledge management",
                          "pkm", "personal knowledge"],
            handler=_pattern_vault_template,
        ))

        self.register(ImprovementPattern(
            name="agent-capability-enhancement",
            description="Add new capabilities to agent profiles based on research",
            match_topics=["agent capability", "agent skill", "tool use",
                          "agent framework", "multi-agent"],
            handler=_pattern_agent_capability,
        ))


# ------------------------------------------------------------------
# Pattern handlers
# ------------------------------------------------------------------


def _pattern_obsidian_plugin(context: dict) -> dict:
    """Detect Obsidian plugin names in research and log them for review."""
    summary = context.get("summary", "")
    import re

    plugin_patterns = re.findall(
        r"(?:Obsidian|plugin)[\s\-:]*([A-Z][a-zA-Z0-9\s\-]{3,40})",
        summary,
    )
    if not plugin_patterns:
        return {"applied": False}

    return {
        "applied": True,
        "description": f"Identified {len(plugin_patterns)} Obsidian plugin(s) for review",
        "changes": [f"Plugin candidate: {p.strip()}" for p in plugin_patterns[:5]],
    }


def _pattern_memory_enhancement(context: dict) -> dict:
    """Analyze memory research and log enhancement suggestions."""
    summary = context.get("summary", "")
    suggestions = []

    if "chromadb" in summary.lower() or "vector" in summary.lower():
        suggestions.append("Consider adding hybrid search (vector + keyword) to memory tiers")
    if "graph" in summary.lower():
        suggestions.append("Evaluate knowledge graph integration with ChromaDB for long-term memory")
    if "tier" in summary.lower() or "hierarchical" in summary.lower():
        suggestions.append("Review memory tier eviction policies against research findings")

    if not suggestions:
        return {"applied": False}

    return {
        "applied": True,
        "description": "Memory architecture enhancement suggestions generated",
        "changes": suggestions,
    }


def _pattern_pipeline_optimization(context: dict) -> dict:
    """Identify pipeline optimizations from research."""
    summary = context.get("summary", "")
    changes = []

    if "parallel" in summary.lower():
        changes.append("Consider parallel execution for independent pipeline phases")
    if "cache" in summary.lower():
        changes.append("Add result caching to avoid redundant web searches")
    if "rate limit" in summary.lower():
        changes.append("Implement adaptive rate limiting for web scraping")

    if not changes:
        return {"applied": False}

    return {
        "applied": True,
        "description": "Pipeline optimization opportunities identified",
        "changes": changes,
    }


def _pattern_vault_template(context: dict) -> dict:
    """Create vault templates based on research about knowledge management."""
    summary = context.get("summary", "")
    tags = context.get("tags", [])
    changes = []

    template_topics = {
        "meeting": "Meeting Note",
        "project": "Project Note",
        "concept": "Concept Note",
        "person": "Person Note",
        "book": "Book Note",
        "daily": "Daily Note",
    }

    for key, name in template_topics.items():
        if key in summary.lower() or key in " ".join(tags).lower():
            changes.append(f"Consider creating '{name}' template in vault/Templates/")

    if not changes:
        return {"applied": False}

    return {
        "applied": True,
        "description": f"{len(changes)} vault template suggestions",
        "changes": changes,
    }


def _pattern_agent_capability(context: dict) -> dict:
    """Identify new agent capabilities from research."""
    summary = context.get("summary", "")
    changes = []

    capability_map = {
        "web scraping": "web-scraping",
        "api integration": "api-integration",
        "data analysis": "data-analysis",
        "visualization": "data-visualization",
        "code generation": "code-generation",
        "testing": "automated-testing",
        "monitoring": "system-monitoring",
        "scheduling": "task-scheduling",
    }

    for key, cap in capability_map.items():
        if key in summary.lower():
            changes.append(f"Register new capability '{cap}' for relevant agents")

    if not changes:
        return {"applied": False}

    return {
        "applied": True,
        "description": f"{len(changes)} new agent capability suggestions",
        "changes": changes,
    }


# Singleton
engine = SelfImprovementEngine()
