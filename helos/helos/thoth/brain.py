"""
Thoth's Brain — The Central Knowledge Management Orchestrator

Manages the full research lifecycle: gap detection → question formulation →
research execution → synthesis → storage → cross-referencing → self-improvement.
"""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.thoth.brain")


class ThothBrain:
    """
    Thoth's central knowledge management orchestrator.
    """

    def __init__(self, vault_path: str | None = None):
        from helos.thoth import ResearchQueue
        from helos.thoth.gap_analyzer import GapAnalyzer

        self._vault_path = Path(vault_path or "C:/Ilium/helos/vault/")
        self._queue = ResearchQueue()
        self._gap_analyzer = GapAnalyzer(str(self._vault_path))
        self._cycle_count = 0
        self._total_sources = 0
        self._total_notes = 0

    @property
    def queue(self) -> ResearchQueue:
        return self._queue

    # ── Status ──────────────────────────────────────────────────────────

    def status(self) -> dict[str, Any]:
        """Get comprehensive status of Thoth's knowledge system."""
        coverage = self._queue.get_coverage_report()
        maturity = self._queue.get_maturity_report()

        research_notes = 0
        research_dir = self._vault_path / "Research"
        if research_dir.exists():
            research_notes = len(list(research_dir.rglob("*.md")))

        kg_nodes = 0
        kg_edges = 0
        try:
            from helos.knowledge.graph import knowledge_graph
            kg_nodes = len(knowledge_graph)
            kg_edges = knowledge_graph._graph.number_of_edges()
        except Exception:
            pass

        try:
            gaps = self._gap_analyzer.analyze()
            critical_gaps = sum(1 for g in gaps if g.severity == "critical")
            high_gaps = sum(1 for g in gaps if g.severity == "high")
        except Exception:
            gaps = []
            critical_gaps = 0
            high_gaps = 0

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "cycles_completed": self._cycle_count,
            "total_sources_researched": self._total_sources,
            "total_vault_notes": self._total_notes,
            "queue": coverage,
            "maturity_distribution": maturity,
            "research_notes_in_vault": research_notes,
            "knowledge_graph": {"nodes": kg_nodes, "edges": kg_edges},
            "gaps": {"total": len(gaps), "critical": critical_gaps, "high": high_gaps},
            "health": self._compute_health_score(coverage, gaps, kg_nodes),
        }

    def _compute_health_score(self, coverage: dict, gaps: list, kg_nodes: int) -> str:
        score = 100
        failed = coverage.get("by_status", {}).get("failed", 0)
        total = coverage.get("total_topics", 0)
        if total > 0:
            score -= int((failed / total) * 30)
        score -= min(30, len(gaps) * 2)
        if score >= 80:
            return "thriving"
        elif score >= 60:
            return "healthy"
        elif score >= 40:
            return "developing"
        else:
            return "nascent"

    # ── Gap Analysis ────────────────────────────────────────────────────

    def analyze_gaps(self) -> list:
        """Run gap analysis."""
        return self._gap_analyzer.analyze()

    def seed_queue_from_gaps(self, max_gaps: int = 10) -> int:
        """Seed queue from identified gaps."""
        from helos.thoth import ResearchPriority
        gaps = self.analyze_gaps()
        added = 0
        severity_map = {
            "critical": ResearchPriority.CRITICAL,
            "high": ResearchPriority.HIGH,
            "medium": ResearchPriority.MEDIUM,
            "low": ResearchPriority.LOW,
        }
        for gap in gaps[:max_gaps]:
            priority = severity_map.get(gap.severity, ResearchPriority.MEDIUM)
            result = self._queue.add_topic(
                topic=gap.topic,
                question=gap.suggested_queries[0] if gap.suggested_queries else f"Research: {gap.topic}",
                priority=priority,
                tags=["auto-detected", f"gap-{gap.severity}"],
                search_queries=gap.suggested_queries,
            )
            if result:
                added += 1
        return added

    # ── Research Execution ──────────────────────────────────────────────

    def research_topic(self, topic_id: str, depth: str = "deep") -> dict[str, Any]:
        """Research a specific topic using the full pipeline."""
        from helos.thoth import ResearchStatus, KnowledgeMaturity

        topic = self._queue._queue.get(topic_id)
        if not topic:
            return {"error": f"Topic not found: {topic_id}"}

        logger.info(f"Thoth researching: {topic.topic} (depth={depth})")
        start_time = time.time()
        self._queue.update_topic(topic_id, status=ResearchStatus.IN_PROGRESS)

        result = {
            "topic_id": topic_id,
            "topic": topic.topic,
            "depth": depth,
            "started_at": datetime.now(timezone.utc).isoformat(),
            "phases": {},
            "errors": [],
        }

        try:
            # Search
            search_results = self._execute_search(topic.topic, depth)
            result["phases"]["search"] = {"results_found": len(search_results)}

            # Scrape
            urls = [r["url"] for r in search_results if r.get("url")]
            scraped = self._execute_scrape(urls[:8])
            result["phases"]["scrape"] = {"pages_scraped": len(scraped)}

            # Synthesize
            synthesis = self._synthesize_findings(topic.topic, search_results, scraped)
            result["phases"]["synthesis"] = {
                "key_points": len(synthesis.get("key_points", [])),
            }

            # Store
            vault_path = self._store_in_vault(topic, synthesis)
            result["phases"]["storage"] = {"vault_path": str(vault_path) if vault_path else ""}

            # Update topic
            key_findings = synthesis.get("key_points", [])[:10]
            maturity = KnowledgeMaturity.DEVELOPING
            if len(scraped) > 5:
                maturity = KnowledgeMaturity.ESTABLISHED

            self._queue.complete_topic(topic_id, findings=key_findings,
                                        vault_path=str(vault_path) if vault_path else "")
            self._queue.update_topic(topic_id, maturity=maturity,
                                      source_count=topic.source_count + len(scraped))

            self._total_sources += len(scraped)
            self._total_notes += 1
            result["status"] = "completed"
            result["key_findings"] = key_findings

        except Exception as e:
            logger.error(f"Research failed: {e}")
            result["status"] = "failed"
            result["errors"].append(str(e))
            self._queue.update_topic(topic_id, status=ResearchStatus.FAILED)

        result["completed_at"] = datetime.now(timezone.utc).isoformat()
        result["duration_seconds"] = round(time.time() - start_time, 1)
        return result

    def _execute_search(self, query: str, depth: str) -> list:
        from helos.research.skills import skills
        num = {"quick": 6, "deep": 12, "minimal": 3, "comprehensive": 15, "focused": 8}.get(depth, 8)
        try:
            return skills.call("web_search", query=query, num_results=num)
        except Exception as e:
            logger.warning(f"Search failed: {e}")
            return []

    def _execute_scrape(self, urls: list) -> list:
        from helos.research.skills import skills
        try:
            return skills.call("web_scrape", urls=urls)
        except Exception as e:
            logger.warning(f"Scrape failed: {e}")
            return []

    def _synthesize_findings(self, query: str, search_results: list, scraped: list) -> dict:
        """Synthesize research findings using the synthesis engine."""
        from helos.thoth.synthesizer import synthesize_research, format_synthesis_result
        depth = "deep" if len(scraped) > 3 else "quick"
        try:
            # Prepare synthesis context
            prep = synthesize_research(query=query, search_results=search_results, scraped=scraped, depth=depth)
            # Use the research skills bridge for the actual LLM call
            from helos.research.skills import skills
            llm_result = skills.call(
                "synthesize",
                findings=[{"content": prep["prompt"], "title": "Research Synthesis", "url": "synthesis"}],
                query=query,
            )
            if isinstance(llm_result, dict):
                return format_synthesis_result(
                    json.dumps(llm_result) if llm_result.get("summary") else "",
                    query, search_results, scraped
                )
            return format_synthesis_result(str(llm_result), query, search_results, scraped)
        except Exception as e:
            logger.warning(f"LLM synthesis failed: {e}")
            from helos.research.skills import skills
            findings = list(scraped) if scraped else list(search_results)
            try:
                return skills.call("synthesize", findings=findings, query=query)
            except Exception:
                return {"query": query, "summary": f"Research on {query}", "key_points": [], "sources": [], "total_sources": 0, "actionable_items": [], "future_avenues": []}

    def _store_in_vault(self, topic, synthesis) -> Path | None:
        try:
            from helos.knowledge.obsidian import ObsidianBridge
            bridge = ObsidianBridge()
            slug = "".join(c if c.isalnum() else "_" for c in topic.topic[:40]).strip("_").lower()
            filename = f"Research/{slug}.md"
            content = self._format_research_note(topic, synthesis)
            # frontmatter already in content
            path = bridge.write_note(filename, content)
            logger.info(f"Thoth wrote research note: {path}")
            return path
        except Exception as e:
            logger.warning(f"Vault storage failed: {e}")
            return None

    def _format_research_note(self, topic, synthesis) -> str:
        """Format research note with Obsidian frontmatter and rich structure."""
        now = datetime.now(timezone.utc)
        date_str = now.strftime("%Y-%m-%d %H:%M UTC")
        iso_date = now.isoformat()

        # Build frontmatter
        tags = list(set(topic.tags + ["research", "thoth", f"maturity-{topic.maturity.value}"]))
        frontmatter = {
            "title": topic.topic,
            "date": iso_date,
            "tags": tags,
            "status": topic.status.value,
            "maturity": topic.maturity.value,
            "sources": synthesis.get("total_sources", 0),
            "research_count": topic.research_count + 1,
            "thoth_id": topic.id,
        }

        lines = [
            "---",
            f"title: {frontmatter['title']}",
            f"date: {frontmatter['date']}",
            f"tags: [{', '.join(tags)}]",
            f"status: {frontmatter['status']}",
            f"maturity: {frontmatter['maturity']}",
            f"sources: {frontmatter['sources']}",
            f"research_count: {frontmatter['research_count']}",
            f"thoth_id: {frontmatter['thoth_id']}",
            "---",
            "",
            f"# {topic.topic}",
            "",
            f"> Researched: {date_str} | Depth: {topic.status.value} | Sources: {synthesis.get('total_sources', 0)}",
            "",
            "## Executive Summary",
            "",
            synthesis.get("summary", "No summary available."),
            "",
            "## Key Findings",
            "",
        ]

        for pt in synthesis.get("key_findings", synthesis.get("key_points", [])):
            lines.append(f"- {pt}")

        # Actionable insights
        actionable = synthesis.get("actionable_items", [])
        if actionable:
            lines += ["", "## Actionable Insights", ""]
            for item in actionable:
                lines.append(f"- {item}")

        # Future research avenues
        avenues = synthesis.get("future_avenues", [])
        if avenues:
            lines += ["", "## Future Research Avenues", ""]
            for avenue in avenues:
                lines.append(f"- {avenue}")

        # Cross-references
        cross_refs = synthesis.get("cross_references", [])
        if cross_refs:
            lines += ["", "## Cross-References", ""]
            for ref in cross_refs:
                lines.append(f"- [[{ref}]]")

        # Related topics
        if topic.related_topics:
            lines += ["", "## Related Topics", ""]
            for rel in topic.related_topics:
                lines.append(f"- [[{rel}]]")

        # Sources
        lines += ["", "## Sources", ""]
        for src in synthesis.get("sources", []):
            lines.append(f"- {src}")

        # Confidence & gaps
        confidence = synthesis.get("confidence", "medium")
        gaps = synthesis.get("gaps_noted", [])
        lines += ["", f"**Confidence:** {confidence}", ""]
        if gaps:
            lines.append("**Gaps Noted:**")
            for g in gaps:
                lines.append(f"- {g}")
            lines.append("")

        return "\n".join(lines)

    # ── Autonomous Cycle ────────────────────────────────────────────────

    def autonomous_cycle(self, max_topics: int = 3) -> dict[str, Any]:
        """
        Run a full autonomous research cycle:
        1. Analyze gaps
        2. Seed queue from gaps if needed
        3. Research highest-priority topics
        4. Generate cycle report
        """
        from helos.thoth import ResearchCycleReport, ResearchStatus

        report = ResearchCycleReport(started_at=datetime.now(timezone.utc).isoformat())
        start_time = time.time()

        # Gap analysis
        gaps = self.analyze_gaps()
        report.gaps_identified = len(gaps)

        # Seed queue if needed
        if self._queue.pending_count < 3:
            seeded = self.seed_queue_from_gaps(max_gaps=5)
            logger.info(f"Seeded {seeded} topics from gaps")

        # Research highest-priority topics
        researched = 0
        completed = 0
        failed = 0

        for _ in range(max_topics):
            topic = self._queue.get_next()
            if not topic:
                break
            researched += 1
            result = self.research_topic(topic.id, depth="deep")
            if result.get("status") == "completed":
                completed += 1
                report.total_sources += result.get("phases", {}).get("scrape", {}).get("pages_scraped", 0)
                report.total_new_findings += len(result.get("key_findings", []))
                report.vault_notes_created += 1
            else:
                failed += 1

        # Generate recommendations
        recommendations = []
        if gaps:
            recommendations.append(f"{len(gaps)} knowledge gaps identified — consider prioritizing critical ones")
        if failed > 0:
            recommendations.append(f"{failed} research topics failed — review errors and retry")
        if completed > 0:
            recommendations.append(f"{completed} topics successfully researched — knowledge base expanded")

        self._cycle_count += 1
        report.topics_researched = researched
        report.topics_completed = completed
        report.topics_failed = failed
        report.duration_seconds = round(time.time() - start_time, 1)
        report.completed_at = datetime.now(timezone.utc).isoformat()
        report.recommendations = recommendations

        # Save report
        report_dir = self._vault_path / "Systems/Architecture"
        report_dir.mkdir(parents=True, exist_ok=True)
        report_path = report_dir / f"Vishwakarma-Cycle-{datetime.now().strftime('%Y%m%d-%H%M')}.md"
        report_path.write_text(report.summary(), encoding="utf-8")

        logger.info(f"Autonomous cycle complete: {completed}/{researched} topics, {report.total_sources} sources")
        return report.to_dict()

    def initialize(self):
        """Initialize Thoth's knowledge system — seed queue, verify vault, check gaps."""
        logger.info("Initializing Thoth's Knowledge Management System...")

        # Seed default topics if queue is empty
        if self._queue.size == 0:
            added = self._queue.seed_default_topics()
            logger.info(f"Seeded {added} default research topics")

        # Run initial gap analysis
        gaps = self.analyze_gaps()
        critical = [g for g in gaps if g.severity == "critical"]
        if critical:
            self.seed_queue_from_gaps(max_gaps=len(critical) + 3)

        status = self.status()
        logger.info(f"Thoth initialized: {status['queue']['total_topics']} topics, "
                     f"{status['gaps']['total']} gaps, health={status['health']}")
        return status


# ═══════════════════════════════════════════════════════════════════════════
# Singleton
# ═══════════════════════════════════════════════════════════════════════════

brain = ThothBrain()
