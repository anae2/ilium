"""ResearchPipeline — orchestrates research modes into executable workflows.

Supports 10 research modes, each with a distinct pipeline:
    scan, deep, explorer, monitor, compare, synthesize, extract, harvest, audit, timeline

Each mode defines its own phases, output format, Graphiti strategy, and Obsidian template.
"""

from __future__ import annotations

import json
import logging
import time
import typing
from dataclasses import dataclass, field
from typing import Any

from helos.research.modes import (
    ResearchMode, PhaseStep, MODES, detect_mode, get_mode,
)
from helos.research.skills import skills

if typing.TYPE_CHECKING:
    from helos.research.environment import ResearchEnvironment
    from helos.research.relevance import RelevanceProfile

logger = logging.getLogger("helos.research.pipeline")


@dataclass
class ResearchContext:
    query: str = ""
    mode: str = "scan"
    mode_def: ResearchMode | None = None
    # Phase outputs
    refined: dict = field(default_factory=dict)
    search_results: list[dict] = field(default_factory=list)
    scraped: list[dict] = field(default_factory=list)
    manifest: dict = field(default_factory=dict)
    synthesis: dict = field(default_factory=dict)
    graph_result: dict = field(default_factory=dict)
    vault_result: dict = field(default_factory=dict)
    report_result: dict = field(default_factory=dict)
    reflection_result: dict = field(default_factory=dict)
    # Tracking
    errors: list[str] = field(default_factory=list)
    start_time: float = 0.0
    end_time: float = 0.0
    dedup_skipped: int = 0
    dedup_topic: str = ""
    relevance_profile: Any = None
    relevance_filtered: int = 0
    relevance_scores: list[dict] = field(default_factory=list)
    harness: Any = None
    # Mode-specific state
    branches: list[str] = field(default_factory=list)
    subjects: list[str] = field(default_factory=list)
    baseline: dict = field(default_factory=dict)
    timeline_events: list[dict] = field(default_factory=list)
    audit_findings: list[dict] = field(default_factory=list)
    # Source quality tracking
    quality_scores: dict = field(default_factory=dict)
    source_analysis: dict = field(default_factory=dict)
    # Meta-research state
    comparison_projects: list[dict] = field(default_factory=list)
    gap_analysis_result: dict = field(default_factory=dict)
    improvement_proposals: list[dict] = field(default_factory=list)

    def elapsed(self) -> float:
        return (self.end_time or time.time()) - self.start_time

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "mode": self.mode,
            "mode_description": self.mode_def.description if self.mode_def else "",
            "phases_completed": len([v for v in [
                self.refined, self.search_results, self.scraped,
                self.manifest, self.synthesis, self.graph_result,
                self.vault_result, self.reflection_result,
            ] if v]),
            "phases_total": len(self.mode_def.pipeline) if self.mode_def else 0,
            "sources_found": len(self.search_results),
            "sources_scraped": len(self.scraped),
            "synthesis_summary": (self.synthesis.get("summary", "")[:300] if self.synthesis else ""),
            "graph_node": self.graph_result.get("graph_node", ""),
            "vault_note": self.vault_result.get("filename", ""),
            "errors": self.errors,
            "elapsed_seconds": round(self.elapsed(), 2),
        }


class ResearchPipeline:
    """Orchestrates a research run using mode-specific pipelines."""

    def run(self, query: str, mode: str = "auto",
            env: Any | None = None,
            relevance_profile: Any | None = None,
            harness: Any | None = None) -> dict:
        if mode == "auto":
            detected = detect_mode(query)
            mode = detected.name
            logger.info("Auto-detected mode '%s' for query: %s", mode, query[:60])

        mode_def = get_mode(mode)
        if not mode_def:
            mode_def = MODES["scan"]
            mode = "scan"

        ctx = ResearchContext(
            query=query, mode=mode, mode_def=mode_def,
            start_time=time.time(),
        )
        if env is not None:
            ctx.dedup_topic = getattr(env, "topic", "")
        ctx.relevance_profile = relevance_profile
        ctx.harness = harness

        logger.info("ResearchPipeline: [%s] %s — %d phases",
                    mode, query[:80], len(mode_def.pipeline))

        phase_idx = 0
        while phase_idx < len(mode_def.pipeline):
            phase = mode_def.pipeline[phase_idx]

            if not self._check_condition(phase, ctx):
                logger.debug("  phase '%s' skipped (condition not met)", phase.name)
                phase_idx += 1
                continue

            logger.debug("  phase: %s (%s)", phase.name, phase.required_skills)
            try:
                _PHASE_HANDLERS[phase.name](self, ctx, phase)
            except Exception as e:
                msg = f"phase '{phase.name}' failed: {e}"
                logger.warning(msg)
                ctx.errors.append(msg)

            # Handle branching
            if phase.branching:
                next_phase = self._evaluate_branching(phase, ctx)
                if next_phase:
                    for i, p in enumerate(mode_def.pipeline):
                        if p.name == next_phase:
                            phase_idx = i
                            break
                    else:
                        phase_idx += 1
                else:
                    phase_idx += 1
            else:
                phase_idx += 1

        ctx.end_time = time.time()
        logger.info("ResearchPipeline done in %.1fs [%s] — %d errors",
                    ctx.elapsed(), mode, len(ctx.errors))
        return ctx.to_dict()

    def _check_condition(self, phase: PhaseStep, ctx: ResearchContext) -> bool:
        if phase.condition is None or phase.condition == "always":
            return True
        if phase.condition == "if_sources_found":
            return len(ctx.search_results) > 0
        if phase.condition == "if_graph_empty":
            return not ctx.search_results
        return True

    def _evaluate_branching(self, phase: PhaseStep, ctx: ResearchContext) -> str | None:
        for condition, target in phase.branching.items():
            if condition == "if_branches_found" and ctx.branches:
                return target
            if condition == "if_no_results" and not ctx.search_results:
                return target
        return None

    # ── Shared phase handlers ──────────────────────────────────────────

    def _h_question(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_graph_search(self, ctx: ResearchContext, phase: PhaseStep):
        try:
            from helos.knowledge.graphiti_client import get_graphiti_client
            client = get_graphiti_client()
            results = client.search(ctx.query, num_results=10)
            ctx.search_results = results
        except Exception as e:
            logger.warning("Graphiti search failed: %s", e)

    def _h_web_search(self, ctx: ResearchContext, phase: PhaseStep):
        num = 12 if ctx.mode in ("deep", "explorer") else 6
        ctx.search_results = skills.call("web_search", query=ctx.query, num_results=num)

    def _h_scrape(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.search_results:
            urls = [r["url"] for r in ctx.search_results[:5]]
            ctx.scraped = skills.call("web_scrape", urls=urls)

    def _h_track(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.manifest = skills.call(
            "source_track",
            search_results=ctx.search_results,
            scraped=ctx.scraped,
        )

    def _h_synthesize(self, ctx: ResearchContext, phase: PhaseStep):
        findings = ctx.scraped or ctx.search_results
        ctx.synthesis = skills.call("synthesize", findings=findings, query=ctx.query)

    def _h_graph_store(self, ctx: ResearchContext, phase: PhaseStep):
        try:
            from helos.knowledge.graphiti_client import get_graphiti_client
            client = get_graphiti_client()
            if ctx.synthesis:
                content = ctx.synthesis.get("summary", "") + "\n\n" + "\n".join(
                    f"- {p}" for p in ctx.synthesis.get("key_points", [])
                )
                episode_id = client.remember(
                    content=content,
                    source=f"thoth:{ctx.mode}",
                    source_description=f"Thoth {ctx.mode} research: {ctx.query[:80]}",
                )
                ctx.graph_result = {"episode_id": episode_id, "mode": ctx.mode}
        except Exception as e:
            logger.warning("Graphiti store failed: %s", e)

    def _h_vault_store(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            ctx.vault_result = skills.call("vault_write", synthesis=ctx.synthesis)

    def _h_report(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            ctx.report_result = skills.call(
                "report_write",
                synthesis=ctx.synthesis,
                report_type=ctx.mode,
            )

    def _h_reflect(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.reflection_result = skills.call(
            "reflect",
            synthesis=ctx.synthesis,
            error="; ".join(ctx.errors) if ctx.errors else "",
        )

    # ── Mode-specific handlers ──────────────────────────────────────────

    def _h_seed(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_identify_branches(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            points = ctx.synthesis.get("key_points", [])
            ctx.branches = [p[:60] for p in points[:8]]

    def _h_branch_search(self, ctx: ResearchContext, phase: PhaseStep):
        all_results = []
        for branch in ctx.branches[:4]:
            results = skills.call("web_search", query=branch, num_results=4)
            all_results.extend(results)
        ctx.search_results.extend(all_results)

    def _h_deep_scrape(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.search_results:
            urls = [r["url"] for r in ctx.search_results[:8]]
            ctx.scraped = skills.call("web_scrape", urls=urls)

    def _h_synthesize_map(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_synthesize(ctx, phase)
        if ctx.branches:
            ctx.synthesis["branches"] = ctx.branches
            ctx.synthesis["exploration_map"] = {
                "seed": ctx.query,
                "branches_explored": len(ctx.branches),
            }

    def _h_setup(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)
        ctx.baseline = {"query": ctx.query, "timestamp": time.time()}

    def _h_graph_baseline(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_graph_search(ctx, phase)
        ctx.baseline["existing_facts"] = len(ctx.search_results)

    def _h_diff(self, ctx: ResearchContext, phase: PhaseStep):
        new_count = len(ctx.search_results)
        old_count = ctx.baseline.get("existing_facts", 0)
        ctx.baseline["new_findings"] = max(0, new_count - old_count)

    def _h_scrape_new(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.search_results:
            urls = [r["url"] for r in ctx.search_results[:3]]
            ctx.scraped = skills.call("web_scrape", urls=urls)

    def _h_update_graph(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.graph_result = {"mode": "monitor", "is_update": True}

    def _h_vault_append(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_vault_store(ctx, phase)

    def _h_parse_subjects(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)
        import re
        text = ctx.query.lower()
        for sep in [" vs. ", " vs ", " versus ", " compared to "]:
            if sep in text:
                parts = text.split(sep)
                ctx.subjects = [p.strip() for p in parts if p.strip()]
                break
        if not ctx.subjects:
            ctx.subjects = [ctx.query]

    def _h_parallel_search(self, ctx: ResearchContext, phase: PhaseStep):
        all_results = []
        for subject in ctx.subjects:
            results = skills.call("web_search", query=subject, num_results=6)
            for r in results:
                r["_subject"] = subject
            all_results.extend(results)
        ctx.search_results = all_results

    def _h_scrape_both(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_scrape(ctx, phase)

    def _h_extract_dimensions(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            ctx.synthesis["comparison_dimensions"] = ctx.synthesis.get("key_points", [])[:10]

    def _h_synthesize_comparison(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_synthesize(ctx, phase)
        ctx.synthesis["subjects"] = ctx.subjects
        ctx.synthesis["comparison_mode"] = True

    def _h_identify_threads(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_graph_search(ctx, phase)
        ctx.branches = [r.get("fact", "")[:60] for r in ctx.search_results if r.get("fact")]

    def _h_gather_existing(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_gap_analysis(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            ctx.synthesis["gaps_identified"] = ctx.branches[:5]

    def _h_fill_gaps(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.branches:
            gap_query = " ".join(ctx.branches[:3])
            results = skills.call("web_search", query=gap_query, num_results=6)
            ctx.search_results.extend(results)

    def _h_synthesize_all(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_synthesize(ctx, phase)
        ctx.synthesis["threads_merged"] = len(ctx.branches)

    def _h_parse_target(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_source_locate(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.search_results = skills.call("web_search", query=ctx.query, num_results=5)

    def _h_extract_answer(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.scraped:
            ctx.synthesis = skills.call(
                "extract_answer",
                content=ctx.scraped[0].get("content", ""),
                query=ctx.query,
            )

    def _h_extract_patterns(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.scraped:
            ctx.synthesis = skills.call(
                "extract_patterns",
                content="\n\n".join(s.get("content", "") for s in ctx.scraped),
                query=ctx.query,
            )

    def _h_identify_target(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_source_verification(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.search_results = skills.call("web_search", query=ctx.query, num_results=10)

    def _h_gap_check(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.synthesis:
            ctx.audit_findings = [
                {"type": "gap", "detail": p}
                for p in ctx.synthesis.get("key_points", [])
            ]

    def _h_synthesize_audit(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_synthesize(ctx, phase)
        ctx.synthesis["audit_findings"] = ctx.audit_findings
        ctx.synthesis["audit_mode"] = True

    def _h_graph_update_audit(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.graph_result = {"mode": "audit", "is_correction": True}

    def _h_parse_subject_timeline(self, ctx: ResearchContext, phase: PhaseStep):
        ctx.refined = skills.call("question_refine", query=ctx.query)

    def _h_extract_dates(self, ctx: ResearchContext, phase: PhaseStep):
        if ctx.scraped:
            ctx.timeline_events = [
                {"source": s.get("url", ""), "content": s.get("content", "")[:500]}
                for s in ctx.scraped
            ]

    def _h_build_timeline(self, ctx: ResearchContext, phase: PhaseStep):
        self._h_synthesize(ctx, phase)
        ctx.synthesis["timeline"] = ctx.timeline_events
        ctx.synthesis["timeline_mode"] = True



    # ── Focused mode handlers ────────────────────────────────────

    def _h_scrape_full(self, ctx: ResearchContext, phase: PhaseStep):
        """Full content extraction — all pages, sections, appendices."""
        if ctx.search_results:
            urls = [r["url"] for r in ctx.search_results[:3]]
            ctx.scraped = skills.call("web_scrape", urls=urls)
        # For local files
        query = ctx.query or ""
        if query.startswith(("file://", "/", "C:\\", "c:\\")):
            try:
                from helos.research.ocr_documents import extract_text
                local_text = extract_text(query)
                if local_text:
                    ctx.scraped.append({"url": query, "content": local_text, "source": "local"})
            except Exception as e:
                logger.warning("Local document extraction failed: %s", e)

    def _h_extract_struct(self, ctx: ResearchContext, phase: PhaseStep):
        """Extract document structure: sections, claims, data tables, citations."""
        if ctx.scraped:
            ctx.source_analysis = skills.call(
                "extract_struct",
                content=ctx.scraped[0].get("content", ""),
                url=ctx.scraped[0].get("url", ""),
            )

    def _h_cross_ref(self, ctx: ResearchContext, phase: PhaseStep):
        """Compare source claims with existing Graphiti knowledge."""
        if ctx.source_analysis and ctx.search_results:
            claims = ctx.source_analysis.get("claims", [])
            conflicts = []
            alignments = []
            for claim in claims[:10]:
                try:
                    from helos.knowledge.graphiti_client import get_graphiti_client
                    client = get_graphiti_client()
                    results = client.search(claim[:100], num_results=3)
                    if results:
                        alignments.append({"claim": claim, "supported_by": results[0].get("fact", "")[:80]})
                    else:
                        conflicts.append({"claim": claim, "status": "unverified"})
                except Exception:
                    pass
            ctx.source_analysis["cross_references"] = {
                "alignments": alignments,
                "conflicts": conflicts,
            }

    def _h_synthesize_deep(self, ctx: ResearchContext, phase: PhaseStep):
        """Deep single-source analysis synthesis."""
        if ctx.scraped:
            ctx.synthesis = skills.call(
                "synthesize",
                findings=ctx.scraped,
                query=ctx.query,
                analysis_type="deep",
                source_analysis=ctx.source_analysis,
            )

    # ── Meta mode handlers ───────────────────────────────────────

    def _h_define_domain(self, ctx: ResearchContext, phase: PhaseStep):
        """Define comparison domain and evaluation criteria."""
        ctx.refined = skills.call("question_refine", query=ctx.query)
        ctx.refined["comparison_criteria"] = [
            "architecture", "features", "scalability",
            "usability", "community", "license",
        ]

    def _h_discover_projects(self, ctx: ResearchContext, phase: PhaseStep):
        """Find similar projects, repos, and papers."""
        domain = ctx.refined.get("refined", ctx.query)
        ctx.comparison_projects = []
        results = skills.call("web_search", query=f"{domain} open source projects 2025 2026", num_results=10)
        ctx.comparison_projects.extend(
            [{"name": r.get("title", ""), "url": r.get("url", ""), "source": "web"} for r in results]
        )
        gh_results = skills.call("web_search", query=f"{domain} GitHub repository stars", num_results=5)
        ctx.comparison_projects.extend(
            [{"name": r.get("title", ""), "url": r.get("url", ""), "source": "github"} for r in gh_results]
        )

    def _h_compare_to_self(self, ctx: ResearchContext, phase: PhaseStep):
        """Map external findings to Helos/Ilium current state."""
        try:
            from helos.knowledge.graphiti_client import get_graphiti_client
            client = get_graphiti_client()
            results = client.search("Helos Ilium architecture features", num_results=10)
            ctx.gap_analysis_result["helos_state"] = [
                r.get("fact", "")[:100] for r in results if r.get("fact")
            ]
        except Exception:
            ctx.gap_analysis_result["helos_state"] = []

    def _h_identify_gaps_meta(self, ctx: ResearchContext, phase: PhaseStep):
        """Identify where Helos is behind or ahead of comparison projects."""
        self._h_synthesize(ctx, phase)
        if ctx.synthesis:
            ctx.gap_analysis_result["gaps"] = ctx.synthesis.get("key_points", [])[:8]
            ctx.gap_analysis_result["strengths"] = ctx.synthesis.get("strengths", [])[:5]

    def _h_propose_improvements(self, ctx: ResearchContext, phase: PhaseStep):
        """Generate prioritized improvement proposals."""
        self._h_synthesize(ctx, phase)
        if ctx.synthesis:
            points = ctx.synthesis.get("key_points", [])[:10]
            ctx.improvement_proposals = [
                {
                    "proposal": p[:120],
                    "effort": "medium",
                    "impact": "high" if i < 3 else "medium",
                    "source": "meta-research",
                }
                for i, p in enumerate(points)
            ]


    # ── Library mode handlers ────────────────────────────────────────

    def _h_define_scope(self, ctx: ResearchContext, phase: PhaseStep):
        """Define topic, scope, and quality threshold for source collection."""
        ctx.refined = skills.call("question_refine", query=ctx.query)
        ctx.refined["min_quality"] = 0.4  # minimum quality threshold
        ctx.refined["max_sources"] = 20  # cap for collection size

    def _h_discover_sources(self, ctx: ResearchContext, phase: PhaseStep):
        """Multi-source discovery: web, academic, code, communities."""
        topic = ctx.refined.get("refined", ctx.query)
        all_results = []
        # Web search
        web_results = skills.call("web_search", query=f"{topic} research sources papers documentation", num_results=12)
        all_results.extend(web_results)
        # Academic search
        try:
            arxiv_results = skills.call("web_search", query=f"arxiv {topic}", num_results=6)
            all_results.extend(arxiv_results)
        except Exception:
            pass
        # Code search
        try:
            gh_results = skills.call("web_search", query=f"{topic} GitHub repository", num_results=6)
            all_results.extend(gh_results)
        except Exception:
            pass
        ctx.search_results = all_results

    def _h_dedup_register(self, ctx: ResearchContext, phase: PhaseStep):
        """Deduplicate via Source Library and register with quality scores."""
        from helos.research.source_library import get_source_library, SourceQualityScorer
        lib = get_source_library()
        topic = ctx.refined.get("topic", "general")
        seen_urls = set()
        registered = []
        for r in ctx.search_results:
            url = r.get("url", r.get("href", ""))
            if url and url not in seen_urls:
                seen_urls.add(url)
                title = r.get("title", r.get("snippet", ""))[:300]
                record = lib.register(url=url, title=title, topic=topic)
                registered.append(record)
        ctx.vault_result = {"registered": len(registered), "topic": topic}

    def _h_quality_rank(self, ctx: ResearchContext, phase: PhaseStep):
        """Rank sources by composite quality score."""
        from helos.research.source_library import get_source_library
        lib = get_source_library()
        topic = ctx.refined.get("topic", "general")
        ranked = lib.get_by_topic(topic, order_by="quality")
        ctx.scraped = ranked  # reuse scraped field for ranked sources
        if ranked:
            ctx.synthesis = {
                "ranked_sources": [
                    {
                        "id": s["id"],
                        "title": s["title"],
                        "url": s["url"],
                        "quality": s["quality_composite"],
                        "tier": s["quality_tier"],
                        "study_status": s["study_status"],
                    }
                    for s in ranked[:20]
                ],
                "total_ranked": len(ranked),
            }

    def _h_source_gap_analysis(self, ctx: ResearchContext, phase: PhaseStep):
        """Identify coverage gaps in the collected source library."""
        topic = ctx.refined.get("topic", "general")
        # Simple gap detection: as Graphiti what we know vs what sources cover
        try:
            from helos.knowledge.graphiti_client import get_graphiti_client
            client = get_graphiti_client()
            known = client.search(topic, num_results=5)
            ctx.branches = [f"Gap: {r.get('fact', '')[:80]}" for r in known if r.get("fact")]
        except Exception:
            ctx.branches = []

    def _h_update_library(self, ctx: ResearchContext, phase: PhaseStep):
        """Register gap-fill sources and re-rank."""
        from helos.research.source_library import get_source_library
        lib = get_source_library()
        topic = ctx.refined.get("topic", "general")
        # Re-rank after gap fill
        ranked = lib.get_by_topic(topic, order_by="quality")
        ctx.synthesis = {
            "ranked_sources": [
                {"id": s["id"], "title": s["title"], "url": s["url"],
                 "quality": s["quality_composite"], "tier": s["quality_tier"]}
                for s in ranked[:20]
            ],
            "total_ranked": len(ranked),
            "updated": True,
        }

    def _h_memory_sync(self, ctx: ResearchContext, phase: PhaseStep):
        """Sync source library state to MemoryModule with timestamps."""
        from helos.research.source_library import get_source_library
        from helos.research.memory_integration import get_memory_bridge
        lib = get_source_library()
        bridge = get_memory_bridge()
        topic = ctx.refined.get("topic", "general")
        stats = lib.stats()
        # Get topic-specific stats
        topic_sources = lib.get_by_topic(topic, order_by="quality")
        by_tier = {}
        for s in topic_sources:
            tier = s.get("quality_tier", "D")
            by_tier[tier] = by_tier.get(tier, 0) + 1
        # Emit memory event (async-friendly)
        try:
            import asyncio
            topic_stats = {"total": len(topic_sources), "by_tier": by_tier}
            asyncio.ensure_future(
                bridge.on_library_snapshot(topic, len(topic_sources), by_tier)
            )
        except Exception as e:
            logger.debug("Memory sync emit: %s", e)
        ctx.graph_result = {"mode": "library_sync", "topic_stats": by_tier}

    def _h_graph_store_library(self, ctx: ResearchContext, phase: PhaseStep):
        """Store library snapshot to Graphiti for time-travel."""
        try:
            from helos.knowledge.graphiti_client import get_graphiti_client
            client = get_graphiti_client()
            topic = ctx.refined.get("topic", "general")
            stats = ctx.synthesis or {}
            ranked = stats.get("ranked_sources", [])
            content_parts = [f"Source Library: {topic} — {len(ranked)} sources ranked"]
            for s in ranked[:5]:
                content_parts.append(f"  [{s.get('tier','?')}] {s.get('title','')[:80]} ({s.get('quality',0):.2f})")
            episode_id = client.remember(
                content="\n".join(content_parts),
                source="thoth:library",
                source_description=f"Library snapshot: {topic}",
            )
            ctx.graph_result = {"episode_id": episode_id, "mode": "library"}
        except Exception as e:
            logger.warning("Library graph store failed: %s", e)


# ── Phase handler dispatch table ──────────────────────────────────────────

_PHASE_HANDLERS: dict[str, typing.Callable] = {
    # Shared phases
    "question": ResearchPipeline._h_question,
    "graph_search": ResearchPipeline._h_graph_search,
    "web_search": ResearchPipeline._h_web_search,
    "scrape": ResearchPipeline._h_scrape,
    "track": ResearchPipeline._h_track,
    "synthesize": ResearchPipeline._h_synthesize,
    "graph_store": ResearchPipeline._h_graph_store,
    "vault_store": ResearchPipeline._h_vault_store,
    "report": ResearchPipeline._h_report,
    "reflect": ResearchPipeline._h_reflect,
    # Explorer mode
    "seed": ResearchPipeline._h_seed,
    "identify_branches": ResearchPipeline._h_identify_branches,
    "branch_search": ResearchPipeline._h_branch_search,
    "deep_scrape": ResearchPipeline._h_deep_scrape,
    "synthesize_map": ResearchPipeline._h_synthesize_map,
    # Monitor mode
    "setup": ResearchPipeline._h_setup,
    "graph_baseline": ResearchPipeline._h_graph_baseline,
    "diff": ResearchPipeline._h_diff,
    "scrape_new": ResearchPipeline._h_scrape_new,
    "update_graph": ResearchPipeline._h_update_graph,
    "vault_append": ResearchPipeline._h_vault_append,
    # Compare mode
    "parse_subjects": ResearchPipeline._h_parse_subjects,
    "parallel_search": ResearchPipeline._h_parallel_search,
    "scrape_both": ResearchPipeline._h_scrape_both,
    "extract_dimensions": ResearchPipeline._h_extract_dimensions,
    "synthesize_comparison": ResearchPipeline._h_synthesize_comparison,
    # Synthesize mode
    "identify_threads": ResearchPipeline._h_identify_threads,
    "gather_existing": ResearchPipeline._h_gather_existing,
    "gap_analysis": ResearchPipeline._h_gap_analysis,
    "fill_gaps": ResearchPipeline._h_fill_gaps,
    "synthesize_all": ResearchPipeline._h_synthesize_all,
    # Extract mode
    "parse_target": ResearchPipeline._h_parse_target,
    "source_locate": ResearchPipeline._h_source_locate,
    "extract_answer": ResearchPipeline._h_extract_answer,
    # Harvest mode
    "extract_patterns": ResearchPipeline._h_extract_patterns,
    # Audit mode
    "identify_target": ResearchPipeline._h_identify_target,
    "source_verification": ResearchPipeline._h_source_verification,
    "gap_check": ResearchPipeline._h_gap_check,
    "synthesize_audit": ResearchPipeline._h_synthesize_audit,
    "graph_update": ResearchPipeline._h_graph_update_audit,
    # Timeline mode
    "parse_subject": ResearchPipeline._h_parse_subject_timeline,
    "extract_dates": ResearchPipeline._h_extract_dates,
    "build_timeline": ResearchPipeline._h_build_timeline,
    # Focused mode
    "scrape_full": ResearchPipeline._h_scrape_full,
    "extract_struct": ResearchPipeline._h_extract_struct,
    "cross_ref": ResearchPipeline._h_cross_ref,
    "synthesize_deep": ResearchPipeline._h_synthesize_deep,
    # Meta mode
    "define_domain": ResearchPipeline._h_define_domain,
    "discover_projects": ResearchPipeline._h_discover_projects,
    "compare_to_self": ResearchPipeline._h_compare_to_self,
    "identify_gaps": ResearchPipeline._h_identify_gaps_meta,
    "propose_improvements": ResearchPipeline._h_propose_improvements,
    # Library mode
    "define_scope": ResearchPipeline._h_define_scope,
    "discover_sources": ResearchPipeline._h_discover_sources,
    "dedup_register": ResearchPipeline._h_dedup_register,
    "quality_rank": ResearchPipeline._h_quality_rank,
    "source_gap_analysis": ResearchPipeline._h_source_gap_analysis,
    "update_library": ResearchPipeline._h_update_library,
    "memory_sync": ResearchPipeline._h_memory_sync,
}


# ── Module-level singleton ────────────────────────────────────────────────

pipeline = ResearchPipeline()
