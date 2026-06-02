"""
Thoth's Gap Analyzer — Identifies Knowledge Gaps

Scans the knowledge graph, vault, and research queue to identify topics
that need more research. Uses multiple strategies:

1. Graph topology analysis — finds isolated nodes, weakly connected clusters
2. Vault coverage analysis — identifies topics with sparse or missing notes
3. Research queue analysis — finds stale or neglected topics
4. Cross-reference analysis — finds topics that reference each other but lack depth
5. Trending topic detection — identifies topics that appear frequently but aren't researched
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.thoth.gap_analyzer")


@dataclass
class KnowledgeGap:
    """An identified knowledge gap."""
    topic: str
    reason: str  # Why this is a gap
    severity: str  # "critical", "high", "medium", "low"
    evidence: list[str] = field(default_factory=list)  # What data supports this gap
    suggested_queries: list[str] = field(default_factory=list)
    related_topics: list[str] = field(default_factory=list)
    priority_score: float = 0.0  # Computed priority 0-1


class GapAnalyzer:
    """
    Analyzes the Helos knowledge ecosystem to find gaps.

    Uses the knowledge graph, vault structure, and research queue
    to build a comprehensive picture of what's known and what's missing.
    """

    def __init__(self, vault_path: str | None = None):
        self._vault_path = Path(vault_path or "C:/Ilium/helos/vault/")
        self._graph = None

    def _get_graph(self):
        """Lazy-load the knowledge graph."""
        if self._graph is None:
            from helos.knowledge.graph import knowledge_graph
            self._graph = knowledge_graph
        return self._graph

    def analyze(self) -> list[KnowledgeGap]:
        """Run full gap analysis across all strategies."""
        gaps = []

        # Strategy 1: Graph topology gaps
        gaps.extend(self._analyze_graph_topology())

        # Strategy 2: Vault coverage gaps
        gaps.extend(self._analyze_vault_coverage())

        # Strategy 3: Isolated research notes
        gaps.extend(self._analyze_isolated_notes())

        # Strategy 4: Stale research topics
        gaps.extend(self._analyze_stale_topics())

        # Strategy 5: Under-researched high-value topics
        gaps.extend(self._analyze_unresearched_topics())

        # Deduplicate and score
        gaps = self._deduplicate_gaps(gaps)
        gaps = self._score_gaps(gaps)
        gaps.sort(key=lambda g: -g.priority_score)

        logger.info(f"Gap analysis complete: {len(gaps)} gaps identified")
        return gaps

    def _analyze_graph_topology(self) -> list[KnowledgeGap]:
        """Find gaps in the knowledge graph topology."""
        gaps = []
        graph = self._get_graph()

        try:
            nodes = graph.all_nodes()
            if not nodes:
                return [KnowledgeGap(
                    topic="Knowledge Graph",
                    reason="Knowledge graph is empty — no concepts recorded yet",
                    severity="critical",
                    suggested_queries=["Establish core knowledge graph with key concepts"],
                    priority_score=0.9,
                )]

            # Find isolated nodes (no edges)
            node_ids = {n["id"] for n in nodes}
            connected = set()
            for node in nodes:
                if node.get("neighbors"):
                    connected.update(node["neighbors"])
                if node.get("predecessors"):
                    connected.update(node["predecessors"])

            isolated = node_ids - connected
            if isolated:
                sample = list(isolated)[:5]
                gaps.append(KnowledgeGap(
                    topic="Isolated Knowledge Nodes",
                    reason=f"{len(isolated)} nodes in the knowledge graph have no connections",
                    severity="high" if len(isolated) > 10 else "medium",
                    evidence=[f"Isolated: {n}" for n in sample],
                    suggested_queries=[
                        "Review isolated nodes and create connections",
                        "Research relationships between disconnected topics",
                    ],
                    related_topics=list(isolated)[:10],
                    priority_score=0.7 if len(isolated) > 10 else 0.4,
                ))

            # Find weakly connected topics (1-2 edges only)
            weak = []
            for node in nodes:
                n = node.get("neighbors") or []
                p = node.get("predecessors") or []
                edge_count = len(n) + len(p)
                if edge_count <= 2 and node.get("type") == "concept":
                    weak.append((node["id"], edge_count))

            if len(weak) > 5:
                gaps.append(KnowledgeGap(
                    topic="Weakly Connected Concepts",
                    reason=f"{len(weak)} concept nodes have 2 or fewer connections",
                    severity="medium",
                    evidence=[f"{name} ({count} edges)" for name, count in weak[:5]],
                    suggested_queries=[
                        "Deepen connections for weakly linked concepts",
                        "Research papers on knowledge graph density",
                    ],
                    priority_score=0.5,
                ))

        except Exception as e:
            logger.warning(f"Graph topology analysis failed: {e}")

        return gaps

    def _analyze_vault_coverage(self) -> list[KnowledgeGap]:
        """Find topics that should have vault notes but don't."""
        gaps = []
        vault = self._vault_path

        try:
            # Check for key system component documentation
            expected_dirs = {
                "Systems": "System component documentation",
                "Architecture": "Architecture decision records",
                "Thoth": "Thoth's research notes",
                "Research": "Research findings",
                "Agents": "Agent documentation",
                "Knowledge": "Knowledge base entries",
            }

            for dir_name, description in expected_dirs.items():
                dir_path = vault / dir_name
                if not dir_path.exists():
                    gaps.append(KnowledgeGap(
                        topic=dir_name,
                        reason=f"Missing directory: {dir_name}/ — {description}",
                        severity="high" if dir_name in ("Systems", "Architecture") else "medium",
                        suggested_queries=[f"Create {dir_name}/ directory structure", f"Research best practices for {description}"],
                        priority_score=0.8 if dir_name in ("Systems", "Architecture") else 0.4,
                    ))
                else:
                    files = list(dir_path.rglob("*.md"))
                    if not files:
                        gaps.append(KnowledgeGap(
                            topic=dir_name,
                            reason=f"Directory {dir_name}/ exists but has no markdown files",
                            severity="medium",
                            suggested_queries=[f"Research content for {dir_name}/"],
                            priority_score=0.3,
                        ))

        except Exception as e:
            logger.warning(f"Vault coverage analysis failed: {e}")

        return gaps

    def _analyze_isolated_notes(self) -> list[KnowledgeGap]:
        """Find research notes that aren't connected to the knowledge graph."""
        gaps = []

        try:
            research_dir = self._vault_path / "Research"
            if not research_dir.exists():
                return gaps

            notes = list(research_dir.rglob("*.md"))
            graph = self._get_graph()

            for note_path in notes:
                note_name = note_path.stem
                # Check if this note has a corresponding graph node
                related_nodes = graph.search(note_name.replace("_", " "))
                if not related_nodes:
                    gaps.append(KnowledgeGap(
                        topic=note_name,
                        reason="Research note exists but has no knowledge graph node",
                        severity="low",
                        suggested_queries=[f"Add knowledge graph node for {note_name}"],
                        priority_score=0.2,
                    ))

        except Exception as e:
            logger.warning(f"Isolated notes analysis failed: {e}")

        return gaps

    def _analyze_stale_topics(self) -> list[KnowledgeGap]:
        """Find research topics that haven't been updated recently."""
        gaps = []
        queue_path = self._vault_path / "Systems/Thoth/research-queue.json"

        try:
            if queue_path.exists():
                data = json.loads(queue_path.read_text(encoding="utf-8"))
                for item in data.get("topics", []):
                    last = item.get("last_researched")
                    if last:
                        last_dt = datetime.fromisoformat(last.replace("Z", "+00:00"))
                        days_since = (datetime.now(timezone.utc) - last_dt).days
                        if days_since > 7 and item.get("status") != "completed":
                            gaps.append(KnowledgeGap(
                                topic=item["topic"],
                                reason=f"Not researched in {days_since} days (status: {item.get('status', 'unknown')})",
                                severity="high" if days_since > 14 else "medium",
                                suggested_queries=item.get("search_queries", [item["topic"]]),
                                priority_score=min(0.9, 0.3 + (days_since * 0.02)),
                            ))
        except Exception as e:
            logger.warning(f"Stale topics analysis failed: {e}")

        return gaps

    def _analyze_unresearched_topics(self) -> list[KnowledgeGap]:
        """Find topics that appear frequently in the vault but lack dedicated research."""
        gaps = []

        try:
            # Scan all vault notes for frequently mentioned but unresearched topics
            all_notes = list(self._vault_path.rglob("*.md"))
            mention_count: dict[str, int] = {}

            # Look for Obsidian-style links [[topic]]
            import re
            link_pattern = re.compile(r'\[\[([^\]]+)\]\]')

            for note_path in all_notes:
                try:
                    text = note_path.read_text(encoding="utf-8", errors="replace")
                    for match in link_pattern.finditer(text):
                        topic = match.group(1).strip()
                        if len(topic) > 3:
                            mention_count[topic] = mention_count.get(topic, 0) + 1
                except Exception:
                    continue

            # Topics mentioned 3+ times but with no dedicated research note
            for topic, count in sorted(mention_count.items(), key=lambda x: -x[1]):
                if count >= 3:
                    # Check if there's a research note for it
                    safe_name = re.sub(r'[^a-zA-Z0-9]+', '_', topic).strip('_').lower()
                    has_research = any(
                        safe_name in str(n.stem).lower()
                        for n in (self._vault_path / "Research").rglob("*.md")
                    )
                    if not has_research:
                        gaps.append(KnowledgeGap(
                            topic=topic,
                            reason=f"Mentioned {count} times in vault but has no dedicated research note",
                            severity="medium" if count >= 5 else "low",
                            suggested_queries=[f"State of the art in {topic}", f"Best practices for {topic}"],
                            priority_score=min(0.7, 0.2 + (count * 0.05)),
                        ))

        except Exception as e:
            logger.warning(f"Unresearched topics analysis failed: {e}")

        return gaps

    def _deduplicate_gaps(self, gaps: list[KnowledgeGap]) -> list[KnowledgeGap]:
        """Remove duplicate gaps, keeping the highest-scored version."""
        seen = {}
        for gap in gaps:
            key = gap.topic.lower().strip()
            if key not in seen or gap.priority_score > seen[key].priority_score:
                seen[key] = gap
        return list(seen.values())

    def _score_gaps(self, gaps: list[KnowledgeGap]) -> list[KnowledgeGap]:
        """Compute final priority scores for all gaps."""
        severity_weights = {"critical": 1.0, "high": 0.8, "medium": 0.5, "low": 0.2}
        for gap in gaps:
            base = severity_weights.get(gap.severity, 0.3)
            evidence_bonus = min(0.2, len(gap.evidence) * 0.05)
            gap.priority_score = min(1.0, base + evidence_bonus)
        return gaps

    def format_report(self, gaps: list[KnowledgeGap]) -> str:
        """Format gap analysis as a readable report."""
        lines = [
            f"# Thoth Gap Analysis Report — {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
            "",
            f"**Total Gaps Identified:** {len(gaps)}",
            "",
            "---",
            "",
        ]

        # Group by severity
        for severity in ["critical", "high", "medium", "low"]:
            sev_gaps = [g for g in gaps if g.severity == severity]
            if sev_gaps:
                lines.append(f"## {severity.upper()} ({len(sev_gaps)})")
                lines.append("")
                for gap in sev_gaps[:10]:
                    lines.append(f"### {gap.topic}")
                    lines.append(f"**Score:** {gap.priority_score:.2f}")
                    lines.append(f"**Reason:** {gap.reason}")
                    if gap.suggested_queries:
                        lines.append("**Suggested Research Queries:**")
                        for q in gap.suggested_queries:
                            lines.append(f"- {q}")
                    lines.append("")

        return "\n".join(lines)
