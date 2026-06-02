#!/usr/bin/env python3
"""
ResearchRelevanceEngine — Determines what Helos should research next.

Combines three relevance layers:
  1. SYSTEM relevance — What does Helos need to improve itself?
     - Missing components, unimplemented patterns, broken features
     - Architecture gaps, capability deficits, technical debt
  2. HELEN relevance — What would Helen/Helena benefit from?
     - Active interests and projects from profile
     - Stated knowledge gaps and questions
     - Vault activity patterns
  3. GAP relevance — What does the knowledge graph reveal?
     - Isolated nodes, weakly connected clusters
     - Topics mentioned but not researched
     - Stale research needing refresh

Produces scored, prioritized research recommendations with suggested
queries, depth, and expected impact.
"""

from __future__ import annotations

import json
import logging
import re
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.research.relevance")

from helos.thoth.gap_analyzer import GapAnalyzer, KnowledgeGap
from helos.research.helena_profile import get_helena_profile, HelenProfile

RELEVANCE_LOG_PATH = Path("C:/Ilium/helos/vault/System/relevance-engine-state.json")


@dataclass
class ResearchRecommendation:
    """A single research topic recommendation with scoring."""
    topic: str
    suggested_queries: list[str]
    depth: str              # quick / deep / comprehensive
    source: str             # "system", "helena", "gap", "combined"
    system_score: float     # 0–1: how much Helos needs this
    helen_score: float      # 0–1: how relevant to Helen
    gap_score: float        # 0–1: how big the knowledge gap is
    combined_score: float   # 0–1: weighted combination
    reason: str             # Why this topic is recommended
    expected_impact: str    # What would improve if researched
    related_topics: list[str] = field(default_factory=list)
    priority: str = "medium"  # critical / high / medium / low


@dataclass
class RelevanceReport:
    """Full relevance analysis output."""
    timestamp: str
    recommendations: list[ResearchRecommendation]
    system_health: dict
    helen_profile_summary: dict
    gap_summary: dict
    top_priorities: list[str]


# ── Layer 1: System Self-Assessment ──

SYSTEM_CAPABILITIES = {
    # Maps capability name → (description, check_function_name, importance)
    "obsidian_mcp": (
        "Expose vault as MCP resources for agent access",
        "check_obsidian_mcp",
        0.85,
    ),
    "real_time_sync": (
        "Real-time vault file watching instead of periodic scan",
        "check_realtime_sync",
        0.80,
    ),
    "context_compression": (
        "Compress long sessions to fit context windows",
        "check_context_compression",
        0.75,
    ),
    "wiki_link_graph": (
        "Extract [[wikilinks]] into knowledge graph edges",
        "check_wiki_link_graph",
        0.70,
    ),
    "bidirectional_sync": (
        "Vault changes trigger agent actions automatically",
        "check_bidirectional_sync",
        0.80,
    ),
    "harvest_protocol": (
        "Dedicated protocol for implementation harvesting",
        "check_harvest_protocol",
        0.75,
    ),
    "report_writer": (
        "Rich structured research reports with frontmatter",
        "check_report_writer",
        0.70,
    ),
    "self_assessment": (
        "System can evaluate its own capabilities and gaps",
        "check_self_assessment",
        0.85,
    ),
    "relevance_engine": (
        "Relevance scoring for research recommendations",
        "check_relevance_engine",
        0.80,
    ),
    "enhanced_frontmatter": (
        "Parse full Obsidian frontmatter for memory tagging",
        "check_enhanced_frontmatter",
        0.65,
    ),
    "session_context_injection": (
        "Inject past session context before gather phase",
        "check_session_injection",
        0.75,
    ),
    "research_report_recommend": (
        "Auto-recommend what to research next",
        "check_research_recommend",
        0.90,
    ),
    "temporal_memory_decay": (
        "Age-based decay weights on memory retrieval",
        "check_temporal_decay",
        0.55,
    ),
    "multi_source_synthesis": (
        "Synthesis across multiple research passes into unified notes",
        "check_multi_synthesis",
        0.70,
    ),
    "agent_self_enhancement": (
        "Agents can propose and apply self-improvements",
        "check_self_enhancement",
        0.85,
    ),
    "knowledge_graph_visualization": (
        "Visualize knowledge graph in Obsidian or web UI",
        "check_graph_viz",
        0.40,
    ),
    "web_search_advanced": (
        "Advanced search: site:, filetype:, date filters",
        "check_advanced_search",
        0.50,
    ),
    "research_scheduling": (
        "Schedule recurring research on topics at optimal intervals",
        "check_res_scheduling",
        0.60,
    ),
    "vault_template_system": (
        "Automated vault templates for different note types",
        "check_vault_templates",
        0.45,
    ),
    "error_recovery": (
        "Graceful pipeline phase failure with retry/resume",
        "check_error_recovery",
        0.70,
    ),
}


class SystemSelfAssessment:
    """Checks Helos's actual codebase to determine capabilities and gaps."""

    def __init__(self, helos_home: str | Path = "C:/Ilium/helos"):
        self.home = Path(helos_home)
        self.research_dir = self.home / "helos" / "research"
        self.results: dict[str, bool] = {}
        self._scan()

    def _scan(self):
        """Scan codebase for capability indicators."""
        self.results = {
            "obsidian_mcp": self._check_obsidian_mcp(),
            "real_time_sync": self._check_realtime_sync(),
            "context_compression": self._check_context_compression(),
            "wiki_link_graph": self._check_wiki_link_graph(),
            "bidirectional_sync": self._check_bidirectional_sync(),
            "harvest_protocol": self._check_harvest_protocol(),
            "report_writer": self._check_report_writer(),
            "self_assessment": self._check_self_assessment(),
            "relevance_engine": True,  # This module itself
            "enhanced_frontmatter": self._check_enhanced_frontmatter(),
            "session_context_injection": self._check_session_injection(),
            "research_report_recommend": True,  # This module itself
            "temporal_memory_decay": self._check_temporal_decay(),
            "multi_source_synthesis": self._check_multi_synthesis(),
            "agent_self_enhancement": self._check_self_enhancement(),
            "knowledge_graph_visualization": self._check_graph_viz(),
            "web_search_advanced": self._check_advanced_search(),
            "research_scheduling": self._check_res_scheduling(),
            "vault_template_system": self._check_vault_templates(),
            "error_recovery": self._check_error_recovery(),
        }
        logger.info("System assessment: %d/%d capabilities present",
                     sum(1 for v in self.results.values() if v),
                     len(self.results))

    def get_missing(self) -> list[tuple[str, str, float]]:
        """Return [(capability, description, importance)] for missing capabilities."""
        missing = []
        for cap, (desc, _, importance) in SYSTEM_CAPABILITIES.items():
            if not self.results.get(cap, False):
                missing.append((cap, desc, importance))
        missing.sort(key=lambda x: -x[2])
        return missing

    def get_health(self) -> dict:
        """Overall system health metrics."""
        total = len(self.results)
        present = sum(1 for v in self.results.values() if v)
        critical_present = sum(
            1 for cap, val in self.results.items()
            if val and SYSTEM_CAPABILITIES.get(cap, ("", "", 0))[2] >= 0.8
        )
        critical_total = sum(
            1 for cap in SYSTEM_CAPABILITIES
            if SYSTEM_CAPABILITIES[cap][2] >= 0.8
        )
        return {
            "total_capabilities": total,
            "present": present,
            "missing": total - present,
            "health_ratio": round(present / max(total, 1), 2),
            "critical_present": critical_present,
            "critical_total": critical_total,
            "critical_ratio": round(critical_present / max(critical_total, 1), 2),
            "missing_critical": [
                cap for cap, (desc, _, imp) in SYSTEM_CAPABILITIES.items()
                if imp >= 0.8 and not self.results.get(cap, False)
            ],
        }

    # Individual check methods — each looks for evidence of the capability

    def _file_contains(self, filepath: Path, *patterns: str) -> bool:
        if not filepath.exists():
            return False
        try:
            text = filepath.read_text(encoding="utf-8", errors="replace")
            return all(p in text for p in patterns)
        except Exception:
            return False

    def _any_file_contains(self, directory: Path, *patterns: str) -> bool:
        if not directory.exists():
            return False
        for f in directory.rglob("*.py"):
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
                if all(p in text for p in patterns):
                    return True
            except Exception:
                continue
        return False

    def _check_obsidian_mcp(self) -> bool:
        return self._any_file_contains(self.research_dir, "mcp", "obsidian", "resource")

    def _check_realtime_sync(self) -> bool:
        return self._any_file_contains(self.research_dir, "watchdog", "Observer", "file_system_event")

    def _check_context_compression(self) -> bool:
        return (self.research_dir / "compression.py").exists()

    def _check_wiki_link_graph(self) -> bool:
        return self._any_file_contains(self.research_dir, "wikilink", "wiki_link", "extract_links")

    def _check_bidirectional_sync(self) -> bool:
        return self._any_file_contains(self.research_dir, "callback", "trigger", "on_change")

    def _check_harvest_protocol(self) -> bool:
        return self._file_contains(self.research_dir / "protocol.py", "HARVEST_PROTOCOL")

    def _check_report_writer(self) -> bool:
        return (self.research_dir / "report_writer.py").exists()

    def _check_self_assessment(self) -> bool:
        return (self.research_dir / "relevance_engine.py").exists()

    def _check_enhanced_frontmatter(self) -> bool:
        return (self.research_dir / "helena_profile.py").exists() or \
               self._any_file_contains(self.research_dir, "NoteFrontmatter", "parse_frontmatter")

    def _check_session_injection(self) -> bool:
        return self._file_contains(
            self.research_dir / "pipeline.py",
            "recall_similar_sessions", "session_context"
        )

    def _check_temporal_decay(self) -> bool:
        return self._any_file_contains(
            self.home / "helos" / "memory",
            "decay", "timestamp", "age", "recency"
        )

    def _check_multi_synthesis(self) -> bool:
        return self._file_contains(self.research_dir / "skills.py", "report_write", "all_points")

    def _check_self_enhancement(self) -> bool:
        return (self.research_dir / "self_improve.py").exists()

    def _check_graph_viz(self) -> bool:
        return self._any_file_contains(self.home / "helos", "graphviz", "networkx.*draw", "visualization")

    def _check_advanced_search(self) -> bool:
        return self._file_contains(self.research_dir / "skills.py", "site:", "filetype:")

    def _check_res_scheduling(self) -> bool:
        return self._any_file_contains(self.research_dir, "schedule", "recurring", "interval", "stale")

    def _check_vault_templates(self) -> bool:
        templates_dir = self.home / "vault" / "Templates"
        return templates_dir.exists() and any(templates_dir.rglob("*.md"))

    def _check_error_recovery(self) -> bool:
        return self._file_contains(
            self.research_dir / "pipeline.py",
            "retry", "except.*phase"
        )


# ── Layer 2 + 3 Combined Engine ──

class ResearchRelevanceEngine:
    """
    Combines system needs, Helen's profile, and gap analysis into
    scored research recommendations.
    """

    def __init__(self, helos_home: str | Path = "C:/Ilium/helos"):
        self.home = Path(helos_home)
        self.system = SystemSelfAssessment(helos_home)
        self.gap_analyzer = GapAnalyzer(vault_path=str(self.home / "vault"))
        self.helena = get_helena_profile()

    def analyze(self, max_recommendations: int = 15) -> RelevanceReport:
        """Run full relevance analysis and produce recommendations."""
        recs: list[ResearchRecommendation] = []

        # ── Layer 1: System-driven recommendations ──
        recs.extend(self._recommend_from_system_gaps())

        # ── Layer 2: Helen-driven recommendations ──
        recs.extend(self._recommend_from_helena_profile())

        # ── Layer 3: Gap-driven recommendations ──
        recs.extend(self._recommend_from_knowledge_gaps())

        # ── Cross-layer boost ──
        recs = self._apply_cross_layer_boost(recs)

        # Sort by combined score
        recs.sort(key=lambda r: -r.combined_score)

        # Deduplicate by topic
        seen_topics: dict[str, ResearchRecommendation] = {}
        for rec in recs:
            key = rec.topic.lower().strip()
            if key not in seen_topics or rec.combined_score > seen_topics[key].combined_score:
                seen_topics[key] = rec
        recs = list(seen_topics.values())
        recs.sort(key=lambda r: -r.combined_score)

        # Assign priority labels
        for rec in recs:
            if rec.combined_score >= 0.75:
                rec.priority = "critical"
            elif rec.combined_score >= 0.55:
                rec.priority = "high"
            elif rec.combined_score >= 0.35:
                rec.priority = "medium"
            else:
                rec.priority = "low"

        health = self.system.get_health()
        gaps = self.gap_analyzer.analyze()

        report = RelevanceReport(
            timestamp=datetime.now(timezone.utc).isoformat(),
            recommendations=recs[:max_recommendations],
            system_health=health,
            helen_profile_summary={
                "interests": [i.name for i in self.helena.interests],
                "active_projects": self.helena.active_projects,
                "top_interest": max(self.helena.interests, key=lambda x: x.weight).name if self.helena.interests else "none",
            },
            gap_summary={
                "total_gaps": len(gaps),
                "critical": len([g for g in gaps if g.severity == "critical"]),
                "high": len([g for g in gaps if g.severity == "high"]),
            },
            top_priorities=[
                r.topic for r in recs[:5]
            ],
        )

        self._save_state(report)
        return report

    def _recommend_from_system_gaps(self) -> list[ResearchRecommendation]:
        """Generate recommendations from missing system capabilities."""
        recs = []
        missing = self.system.get_missing()

        for cap_name, desc, importance in missing:
            # Build suggested queries
            queries = self._capability_to_queries(cap_name)

            rec = ResearchRecommendation(
                topic=f"System: {desc}",
                suggested_queries=queries,
                depth="comprehensive" if importance >= 0.8 else "deep",
                source="system",
                system_score=importance,
                helen_score=self.helena.score_topic(desc),
                gap_score=0.5,  # moderate by default
                combined_score=0.0,  # computed below
                reason=f"Missing system capability (importance: {importance:.0%}): {desc}",
                expected_impact=f"Helos gains '{cap_name}' capability, improving {self._capability_impact(cap_name)}",
                related_topics=self._capability_related_topics(cap_name),
            )
            recs.append(rec)

        return recs

    def _recommend_from_helena_profile(self) -> list[ResearchRecommendation]:
        """Generate recommendations based on Helen's interest profile, with optional interactive clarification."""
        recs = []

        for interest in self.helena.interests:
            if interest.weight < 0.4:
                continue  # Skip low-interest topics

            # Skip if recently and thoroughly researched
            if interest.last_active:
                try:
                    last = datetime.fromisoformat(interest.last_active)
                    days_since = (datetime.now(timezone.utc) - last).days
                    if days_since < 3:
                        continue  # Researched recently
                except Exception:
                    pass

            topic = f"Interest: {interest.name}"
            queries = [
                f"Latest developments in {interest.name} 2026",
                f"{interest.name} best practices and patterns",
                f"{interest.name} implementation techniques",
            ]
            # Add keyword-specific queries
            if interest.keywords:
                queries.append(f"{' '.join(interest.keywords[:3])} state of the art")

            depth = self.helena.best_depth(interest.name)

            # Interactive ask: refine Helen's weight if uncertainty
            refined_weight = self._interactive_helena_score(interest.name, interest.weight)

            rec = ResearchRecommendation(
                topic=topic,
                suggested_queries=queries,
                depth=depth,
                source="helena",
                system_score=0.4,  # moderate system value
                helen_score=refined_weight,
                gap_score=0.5,
                combined_score=0.0,
                reason=f"Helen's active interest (weight: {refined_weight:.0%}): {interest.name}",
                expected_impact=f"Deepens Helen's knowledge in {interest.name} and may yield improvements for {', '.join(interest.keywords[:2])}",
                related_topics=[k for k in interest.keywords[:5]],
            )
            recs.append(rec)

        return recs

    def _interactive_helena_score(self, topic: str, fallback: float) -> float:
        """Ask Helen to rate the importance of a topic (0‑1). If parsing fails, return fallback."""
        try:
            # Pose a concise question; Helen is terse, so ask for a numeric rating.
            question = f"On a scale 0‑1, how important is '{topic}' to you right now? Respond with the number only."
            cmd = ["python", "-m", "helos.cortex", "persona", "speak", "--text", question]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
            answer = result.stdout.strip()
            # Extract a float from the answer (e.g., "0.7", "0.85", "0,9")
            match = re.search(r"([0-9]+[\.,]?[0-9]*)", answer)
            if match:
                val = match.group(1).replace(",", ".")
                rating = float(val)
                # Clamp to [0,1]
                return max(0.0, min(1.0, rating))
        except Exception as e:
            logger.warning("Interactive Helen rating failed for %s: %s", topic, e)
        return fallback


    def _recommend_from_knowledge_gaps(self) -> list[ResearchRecommendation]:
        """Generate recommendations from Thoth's gap analysis."""
        recs = []
        gaps = self.gap_analyzer.analyze()

        for gap in gaps:
            # Convert gap severity to score
            severity_scores = {"critical": 1.0, "high": 0.75, "medium": 0.5, "low": 0.25}
            gap_score = severity_scores.get(gap.severity, 0.3)

            rec = ResearchRecommendation(
                topic=f"Gap: {gap.topic}",
                suggested_queries=gap.suggested_queries or [f"Research {gap.topic}"],
                depth="deep" if gap.severity in ("critical", "high") else "medium",
                source="gap",
                system_score=gap.priority_score * 0.7,
                helen_score=self.helena.score_topic(gap.topic),
                gap_score=gap_score,
                combined_score=0.0,
                reason=f"Knowledge gap ({gap.severity}): {gap.reason}",
                expected_impact=f"Closes knowledge gap in '{gap.topic}', improving {len(gap.related_topics)} related areas",
                related_topics=gap.related_topics[:5],
            )
            recs.append(rec)

        return recs

    def _apply_cross_layer_boost(self, recs: list[ResearchRecommendation]) -> list[ResearchRecommendation]:
        """
        Boost scores for topics that appear in multiple layers.
        A topic that's both a system gap AND a Helen interest is highest priority.
        """
        # Group by normalized topic
        from collections import defaultdict
        topic_groups: dict[str, list[ResearchRecommendation]] = defaultdict(list)
        for rec in recs:
            key = re.sub(r"^(system:|interest:|gap:)\s*", "", rec.topic.lower().strip())
            topic_groups[key].append(rec)

        for key, group in topic_groups.items():
            if len(group) > 1:
                # Cross-layer boost: combine best scores from each
                best_system = max(r.system_score for r in group)
                best_helena = max(r.helen_score for r in group)
                best_gap = max(r.gap_score for r in group)
                sources = set(r.source for r in group)

                boost = 0.0
                if "system" in sources and "helena" in sources:
                    boost += 0.15
                if "system" in sources and "gap" in sources:
                    boost += 0.10
                if "helena" in sources and "gap" in sources:
                    boost += 0.10
                if len(sources) >= 3:
                    boost += 0.10

                for rec in group:
                    rec.combined_score = min(1.0, (
                        best_system * 0.35 +
                        best_helena * 0.35 +
                        best_gap * 0.20 +
                        boost
                    ))
                    if len(group) > 1:
                        rec.source = "combined"
                        rec.reason += f" [cross-layer: {', '.join(sources)}]"
            else:
                rec = group[0]
                rec.combined_score = min(1.0, (
                    rec.system_score * 0.35 +
                    rec.helen_score * 0.35 +
                    rec.gap_score * 0.20 +
                    0.10  # base
                ))

        return recs

    def _capability_to_queries(self, cap_name: str) -> list[str]:
        """Map capability names to research queries."""
        query_map = {
            "obsidian_mcp": [
                "Model Context Protocol Obsidian vault integration 2026",
                "MCP server obsidian resources best practices",
            ],
            "real_time_sync": [
                "watchdog Python file system observer Obsidian vault",
                "real-time file watcher sync Obsidian agent memory",
            ],
            "context_compression": [
                "LLM context window compression techniques 2026",
                "compact verbatim context reduction research agent",
            ],
            "wiki_link_graph": [
                "Obsidian wiki-link knowledge graph extraction",
                "NetworkX wiki-link analysis semantic graph",
            ],
            "bidirectional_sync": [
                "Obsidian vault change trigger agent callback pattern",
                "event-driven agent vault sync architecture",
            ],
            "harvest_protocol": [
                "research harvesting implementation patterns code analysis",
                "systematic code pattern extraction research methodology",
            ],
            "report_writer": [
                "structured research report generation Obsidian markdown",
                "automated research synthesis report writing LLM",
            ],
            "self_assessment": [
                "AI agent self-assessment capability audit",
                "autonomous system gap analysis techniques",
            ],
            "relevance_engine": [
                "research topic relevance scoring multi-factor",
                "personalized research recommendation engine AI",
            ],
            "enhanced_frontmatter": [
                "Obsidian YAML frontmatter parsing knowledge management",
                "structured metadata extraction Obsidian notes",
            ],
            "research_report_recommend": [
                "AI agent research topic recommendation system",
                "autonomous research planning knowledge gaps",
            ],
            "temporal_memory_decay": [
                "memory decay temporal weighting retrieval",
                "time-based relevance decay knowledge systems AI",
            ],
            "multi_source_synthesis": [
                "multi-source research synthesis LLM techniques",
                "combining multiple research passes unified notes",
            ],
            "agent_self_enhancement": [
                "LLM agent self-improvement code modification",
                "autonomous agent capability enhancement patterns",
            ],
            "error_recovery": [
                "agent pipeline error recovery retry patterns",
                "resumable workflow agent fault tolerance",
            ],
        }
        return query_map.get(cap_name, [f"Best practices for {cap_name}", f"Implementing {cap_name} in agent systems"])

    def _capability_impact(self, cap_name: str) -> str:
        impact_map = {
            "obsidian_mcp": "interoperability with Claude, Cursor, and other MCP clients",
            "real_time_sync": "knowledge freshness and agent responsiveness",
            "context_compression": "ability to research longer topics without context overflow",
            "wiki_link_graph": "knowledge discovery and relationship mapping",
            "bidirectional_sync": "self-cultivating feedback loops",
            "harvest_protocol": "structured implementation pattern extraction",
            "report_writer": "research output quality and actionability",
            "self_assessment": "autonomous system improvement",
            "relevance_engine": "research targeting efficiency",
            "enhanced_frontmatter": "memory retrieval precision",
            "research_report_recommend": "proactive knowledge gap filling",
        }
        return impact_map.get(cap_name, "overall system capability")

    def _capability_related_topics(self, cap_name: str) -> list[str]:
        topic_map = {
            "obsidian_mcp": ["MCP", "Claude", "interoperability", "resources"],
            "real_time_sync": ["watchdog", "file system", "sync", "latency"],
            "context_compression": ["context window", "LLM", "compression", "summarization"],
            "wiki_link_graph": ["knowledge graph", "wikilink", "Obsidian", "network"],
            "bidirectional_sync": ["events", "callbacks", "triggers", "feedback"],
            "report_writer": ["markdown", "frontmatter", "Obsidian", "synthesis"],
            "agent_self_enhancement": ["self-improvement", "patterns", "automation"],
        }
        return topic_map.get(cap_name, [])

    def _save_state(self, report: RelevanceReport):
        """Persist relevance analysis state."""
        state = {
            "timestamp": report.timestamp,
            "top_priorities": report.top_priorities,
            "system_health": report.system_health,
            "gap_summary": report.gap_summary,
            "recommendations": [
                {
                    "topic": r.topic,
                    "score": round(r.combined_score, 3),
                    "priority": r.priority,
                    "depth": r.depth,
                    "source": r.source,
                    "queries": r.suggested_queries[:2],
                }
                for r in report.recommendations[:10]
            ],
        }
        log_path = RELEVANCE_LOG_PATH
        log_path.parent.mkdir(parents=True, exist_ok=True)
        log_path.write_text(json.dumps(state, indent=2), encoding="utf-8")

    def get_top_recommendation(
        self,
        exclude_topics: list[str] | None = None,
        min_score: float = 0.3,
        source_filter: str | None = None,
    ) -> ResearchRecommendation | None:
        """Get the single highest-scored recommendation after running analysis."""
        report = self.analyze(max_recommendations=20)
        for rec in report.recommendations:
            if rec.combined_score < min_score:
                continue
            if exclude_topics:
                topic_lower = rec.topic.lower()
                if any(ex.lower() in topic_lower for ex in exclude_topics):
                    continue
            if source_filter and rec.source != source_filter:
                continue
            return rec
        return None

    # ── Formatting ──

    def format_report(self, report: RelevanceReport) -> str:
        """Format relevance analysis as readable markdown for vault."""
        lines = [
            f"# Research Relevance Analysis — {report.timestamp[:19]}",
            "",
            f"**System Health:** {report.system_health['present']}/{report.system_health['total_capabilities']} capabilities "
            f"({report.system_health['health_ratio']:.0%}) | "
            f"Critical: {report.system_health['critical_present']}/{report.system_health['critical_total']}",
            "",
            f"**Knowledge Gaps:** {report.gap_summary['total_gaps']} total "
            f"({report.gap_summary['critical']} critical, {report.gap_summary['high']} high)",
            "",
            f"**Helen's Top Interest:** {report.helen_profile_summary.get('top_interest', 'N/A')}",
            "",
            "---",
            "",
        ]

        # Group by priority
        for priority in ["critical", "high", "medium", "low"]:
            prio_recs = [r for r in report.recommendations if r.priority == priority]
            if not prio_recs:
                continue
            lines.append(f"## {priority.upper()} ({len(prio_recs)})")
            lines.append("")
            for i, rec in enumerate(prio_recs, 1):
                lines.append(f"### {i}. {rec.topic}")
                lines.append(f"**Combined Score:** {rec.combined_score:.2f} "
                              f"(system={rec.system_score:.2f}, "
                              f"helen={rec.helen_score:.2f}, "
                              f"gap={rec.gap_score:.2f})")
                lines.append(f"**Reason:** {rec.reason}")
                lines.append(f"**Expected Impact:** {rec.expected_impact}")
                lines.append(f"**Depth:** {rec.depth} | **Source:** {rec.source}")
                lines.append("")
                lines.append("**Queries:**")
                for q in rec.suggested_queries[:3]:
                    lines.append(f"- {q}")
                if rec.related_topics:
                    lines.append("")
                    links = " ".join(f"[[{t}]]" for t in rec.related_topics[:5])
                    lines.append(f"**Related:** {links}")
                lines.append("")

        return "\n".join(lines)


# ── Convenience: single entry point ──

def get_relevance_engine(helos_home: str | Path = "C:/Ilium/helos") -> ResearchRelevanceEngine:
    """Get or create the relevance engine singleton."""
    return ResearchRelevanceEngine(helos_home)

def analyze_and_recommend(max: int = 10) -> RelevanceReport:
    """Quick entry point: run analysis, return report."""
    engine = get_relevance_engine()
    return engine.analyze(max_recommendations=max)

def get_top_recommendation(
    exclude_topics: list[str] | None = None,
    min_score: float = 0.3,
    source_filter: str | None = None,
) -> ResearchRecommendation | None:
    """Get the single highest-scored recommendation."""
    engine = get_relevance_engine()
    report = engine.analyze(max_recommendations=20)
    for rec in report.recommendations:
        if rec.combined_score < min_score:
            continue
        if exclude_topics:
            topic_lower = rec.topic.lower()
            if any(ex.lower() in topic_lower for ex in exclude_topics):
                continue
        if source_filter and rec.source != source_filter:
            continue
        return rec
    return None

def format_top_recommendations(n: int = 5) -> str:
    """Format top N recommendations as readable text."""
    engine = get_relevance_engine()
    report = engine.analyze(max_recommendations=n)
    lines = ["# Top Research Recommendations", ""]
    for i, rec in enumerate(report.recommendations[:n], 1):
        lines.append(f"**{i}. {rec.topic}** (score: {rec.combined_score:.2f}, {rec.priority})")
        lines.append(f"   Query: {rec.suggested_queries[0] if rec.suggested_queries else 'N/A'}")
        lines.append(f"   Why: {rec.reason[:100]}")
        lines.append("")
    return "\n".join(lines)
