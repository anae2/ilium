"""
Anpu's Daimon Maintenance Workflow — Daimon lifecycle management.

Anpu (the Daimon Creation & Recommendation Daimon) uses the Recommendation
Algorithm Module to manage the entire Daimon ecosystem:

1. Workflow Analysis: Reviews existing workflows (routine processes, event types,
   standard prompts) to determine if they're optimally assigned.

2. Daimon Assignment: Recommends which Daimon should handle each workflow.
   Considers: capability match, current load, specialization, past performance.

3. New Daimon Recommendations: Identifies gaps where a new Daimon would be
   beneficial. Recommends Daimon type, Spirit config, Soul traits, Body duties.

4. Project/Module Recommendations: When new Projects or Modules are being
   created, recommends which Daimons should be involved.

5. Idea Surfacing: Recommends Daimons relevant to ideas that are yet to be
   implemented.

6. Maintenance Actions:
   - Decommission underperforming Daimons
   - Merge overlapping Daimons
   - Split overloaded Daimons into specialized sub-Daimons
   - Update duty assignments based on changing needs

All recommendations go through the Recommendation Algorithm Module for
scoring and ranking, then through the Personalization Module for presentation.

In autonomous mode: Anpu makes low-risk changes silently (duty reassignments),
queues medium-risk changes for Helen's approval, and always asks for high-risk
changes (creating/decommissioning Daimons).

Usage:
    from helos.anpu import AnpuMaintenanceWorkflow

    anpu = AnpuMaintenanceWorkflow(
        recommendation_engine=engine,
        helen_profile=profile,
        personalization=perso,
        monitoring=monitoring,
    )

    # Full maintenance cycle
    report = await anpu.run_maintenance_cycle()

    # Specific analyses
    workflow_analysis = await anpu.analyze_workflows()
    new_daimon_recs = await anpu.recommend_new_daimons()
    project_recs = await anpu.recommend_daimons_for_project("Memory Module v2")
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("helos.anpu")


@dataclass
class WorkflowAnalysis:
    """Analysis of a single workflow."""
    event_type: str
    current_daimon: str
    recommended_daimon: str
    confidence: float  # 0-1
    reason: str
    action: str  # "keep", "reassign", "split", "merge"


@dataclass
class DaimonRecommendation:
    """Recommendation to create a new Daimon."""
    name: str
    role: str
    spirit: dict[str, Any]
    soul_traits: list[str]
    duties: list[str]
    reason: str
    priority: float
    effort: str = "medium"


@dataclass
class MaintenanceReport:
    """Full maintenance cycle report."""
    timestamp: str
    workflows_analyzed: int
    workflow_changes: list[WorkflowAnalysis]
    new_daimon_recommendations: list[DaimonRecommendation]
    decommission_recommendations: list[str]
    project_recommendations: dict[str, list[str]]  # project → [daimon names]
    idea_matches: dict[str, list[str]]  # idea → [daimon names]
    overall_health: str


class AnpuMaintenanceWorkflow:
    """
    Anpu's Daimon Maintenance Workflow.

    Uses RecommendationEngine to score and rank all maintenance decisions.
    Uses PersonalizationModule to determine how to present recommendations.
    Uses MonitoringModule to identify performance issues.
    """

    # Capability → Daimon mapping for workflow analysis
    CAPABILITY_DAIMON_MAP = {
        "research": "thoth",
        "search": "thoth",
        "synthesis": "thoth",
        "writing": "thoth",
        "archival": "thoth",
        "knowledge-graph": "thoth",
        "development": "ptah",
        "code": "ptah",
        "testing": "ptah",
        "refactoring": "ptah",
        "architecture": "ptah",
        "build": "ptah",
        "deploy": "ptah",
        "system": "seshat",
        "monitoring": "seshat",
        "health": "seshat",
        "config": "seshat",
        "backup": "seshat",
        "restore": "seshat",
        "philosophy": "maat",
        "coherence": "maat",
        "audit": "maat",
        "principle": "maat",
        "guidance": "maat",
        "creation": "anpu",
        "recommendation": "anpu",
        "maintenance": "anpu",
        "workflow": "anpu",
    }

    def __init__(self, recommendation_engine=None, helen_profile=None,
                 personalization=None, monitoring=None):
        self.engine = recommendation_engine
        self.helen_profile = helen_profile
        self.perso = personalization
        self.monitoring = monitoring

    async def run_maintenance_cycle(self) -> MaintenanceReport:
        """Run a full maintenance cycle."""
        logger.info("[Anpu] Starting maintenance cycle")
        now = datetime.now(timezone.utc).isoformat()

        # 1. Analyze existing workflows
        workflow_changes = await self.analyze_workflows()

        # 2. Identify new Daimon needs
        new_daimons = await self.recommend_new_daimons()

        # 3. Identify Daimons to decommission
        decommission = await self.identify_decommissions()

        # 4. Project recommendations (if any active projects)
        project_recs = await self._recommend_for_active_projects()

        # 5. Idea matching
        idea_matches = await self._match_ideas_to_daimons()

        report = MaintenanceReport(
            timestamp=now,
            workflows_analyzed=len(workflow_changes),
            workflow_changes=workflow_changes,
            new_daimon_recommendations=new_daimons,
            decommission_recommendations=decommission,
            project_recommendations=project_recs,
            idea_matches=idea_matches,
            overall_health=self._assess_overall_health(workflow_changes, new_daimons),
        )

        logger.info(f"[Anpu] Maintenance cycle complete: {len(workflow_changes)} analyses, "
                     f"{len(new_daimons)} new Daimon recs, {len(decommission)} decommission recs")
        return report

    async def analyze_workflows(self) -> list[WorkflowAnalysis]:
        """Analyze all current workflows for optimization opportunities."""
        changes = []

        # Known workflow patterns (event_type → expected Daimon)
        known_workflows = {
            "research.query": "thoth",
            "research.gather": "thoth",
            "research.synthesize": "thoth",
            "research.ingest": "thoth",
            "research.archive": "thoth",
            "development.plan": "ptah",
            "development.code": "ptah",
            "development.test": "ptah",
            "development.build": "ptah",
            "development.deploy": "ptah",
            "system.health_check": "seshat",
            "system.memory_check": "seshat",
            "system.monitor": "seshat",
            "philosophy.coherence_check": "maat",
            "philosophy.audit": "maat",
            "philosophy.guidance": "maat",
        }

        for event_type, expected_daimon in known_workflows.items():
            # Get capability from event type
            capability = event_type.split(".")[-1]
            best_daimon = self.CAPABILITY_DAIMON_MAP.get(capability, expected_daimon)

            if best_daimon != expected_daimon:
                changes.append(WorkflowAnalysis(
                    event_type=event_type,
                    current_daimon=expected_daimon,
                    recommended_daimon=best_daimon,
                    confidence=0.7,
                    reason=f"Capability '{capability}' is better handled by {best_daimon}",
                    action="reassign",
                ))

        # Use monitoring data to detect overloaded Daimons
        if self.monitoring:
            health = self.monitoring.health()
            if health.get("pain_points", 0) > 3:
                changes.append(WorkflowAnalysis(
                    event_type="*",
                    current_daimon="any",
                    recommended_daimon="new_specialized",
                    confidence=0.6,
                    reason="High pain-point count suggests Daimon overload — consider specialization",
                    action="split",
                ))

        return changes

    async def recommend_new_daimons(self) -> list[DaimonRecommendation]:
        """Recommend new Daimons based on system gaps."""
        recommendations = []

        # Use monitoring to find gaps
        if self.monitoring:
            pain_points = self.monitoring.identify_pain_points()
            for pp in pain_points:
                if pp.component == "reliability" and pp.frequency > 5:
                    recommendations.append(DaimonRecommendation(
                        name="hapi",
                        role="Reliability Engineer Daimon",
                        spirit={"name": "hapi", "version": "1.0.0", "provider": "nvidia",
                                 "affinity": ["reliability", "fault-tolerance"]},
                        soul_traits=["calm", "thorough", "resilient", "patient"],
                        duties=["reliability.*", "fault_tolerance.*", "chaos_test.*"],
                        reason=f"Recurring reliability issues ({pp.frequency} occurrences) — "
                               f"dedicated Daimon needed",
                        priority=pp.impact_score,
                        effort="high",
                    ))

                if pp.component == "performance" and pp.frequency > 5:
                    recommendations.append(DaimonRecommendation(
                        name="seth",
                        role="Performance Optimization Daimon",
                        spirit={"name": "seth", "version": "1.0.0", "provider": "nvidia",
                                 "affinity": ["performance", "optimization", "profiling"]},
                        soul_traits=["agile", "sharp", "relentless", "focused"],
                        duties=["performance.*", "profiling.*", "optimization.*"],
                        reason=f"Recurring performance issues ({pp.frequency} occurrences)",
                        priority=pp.impact_score,
                        effort="high",
                    ))

        # Use Helen profile to identify interest-aligned Daimons
        if self.helen_profile:
            interests = getattr(self.helen_profile, 'research_interests', [])
            if "esoteric" in interests or "magic" in interests:
                # Check if we already have a ritualist Daimon
                recommendations.append(DaimonRecommendation(
                    name="heka",
                    role="Ritual Practice Daimon",
                    spirit={"name": "heka", "version": "1.0.0", "provider": "nvidia",
                             "affinity": ["ritual", "esoteric", "practice"]},
                    soul_traits=["mystical", "precise", "reverent", "knowing"],
                    duties=["ritual.*", "practice.*", "calendar.*", "esoteric.*"],
                    reason="Helen's research interests include esoteric studies — "
                           "dedicated ritual practice Daimon would be valuable",
                    priority=0.6,
                    effort="medium",
                ))

        # Score and rank via recommendation engine
        if self.engine:
            for rec in recommendations:
                self.engine.add_candidate(
                    type="daimon",
                    title=f"Create Daimon: {rec.name}",
                    description=rec.reason,
                    tags=[rec.role.split()[0].lower(), rec.effort, "new_daimon"],
                    impact=rec.priority,
                    effort=rec.effort,
                    source="anpu_maintenance",
                )

            try:
                ranked = self.engine.recommend(category="daimon", limit=10)
                # Update priorities based on engine scores
                for r in ranked:
                    for rec in recommendations:
                        if f"Create Daimon: {rec.name}" == r.candidate.title:
                            rec.priority = r.score
            except Exception:
                pass

        recommendations.sort(key=lambda r: -r.priority)
        return recommendations

    async def identify_decommissions(self) -> list[str]:
        """Identify Daimons that should be decommissioned."""
        to_decommission = []

        # Use monitoring to find unused/underperforming Daimons
        if self.monitoring:
            health = self.monitoring.health()
            # If a Daimon has 0 events in the monitoring window, it may be unused
            metrics = self.monitoring.metrics
            for name, summary in metrics._metrics.items():
                if name.startswith("daimon_") and summary.get("count", 0) == 0:
                    daimon_name = name.replace("daimon_", "")
                    to_decommission.append(daimon_name)

        return to_decommission

    async def recommend_daimons_for_project(self, project_name: str,
                                             project_description: str = "") -> list[str]:
        """Recommend which Daimons should be involved in a new project."""
        scores: dict[str, float] = {}
        project_tags = project_name.lower().split() + project_description.lower().split()

        for tag in project_tags:
            if tag in self.CAPABILITY_DAIMON_MAP:
                daimon = self.CAPABILITY_DAIMON_MAP[tag]
                scores[daimon] = scores.get(daimon, 0) + 1

        # Sort by score
        ranked = sorted(scores.items(), key=lambda x: -x[1])
        return [name for name, _ in ranked] if ranked else ["ptah"]  # default to Ptah for projects

    async def _recommend_for_active_projects(self) -> dict[str, list[str]]:
        """Recommend Daimons for all active projects."""
        # This would integrate with the project store
        return {}

    async def _match_ideas_to_daimons(self) -> dict[str, list[str]]:
        """Match unimplemented ideas to relevant Daimons."""
        # This would integrate with the ideas store
        return {}

    def _assess_overall_health(self, changes: list, new_recs: list) -> str:
        """Assess overall Daimon ecosystem health."""
        if len(new_recs) > 3:
            return "needs_attention"  # many gaps
        if any(c.action == "split" for c in changes):
            return "rebalancing"  # Daimons are overloaded
        return "healthy"
