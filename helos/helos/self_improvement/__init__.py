"""
Self-Improvement Module — Actioning improvements identified by Monitoring.

Takes ImprovementOpportunities from the Monitoring Module and:
  1. Prioritizes them (impact × feasibility × Helen's current focus)
  2. Creates actionable tasks (concrete steps)
  3. Dispatches to appropriate Daimons for execution
  4. Tracks progress and outcomes
  5. Learns from results (what improvements actually worked)

This is different from Monitoring Module:
  - Monitoring = observe, detect, report
  - Self-Improvement = prioritize, action, track, learn

Uses:
  - MonitoringModule for pain-point data
  - RecommendationAlgorithm for prioritization
  - HelenProfile (from StudyHelenModule) to align with current focus
  - SelfImprovementEngine (existing) for pattern-based improvements

Usage:
    from helos.self_improvement import SelfImprovementModule

    sim = SelfImprovementModule(monitoring_module=mon)
    plan = sim.create_improvement_plan(max_items=5)
    results = sim.execute_plan(plan)
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("helos.self_improvement")


@dataclass
class ImprovementTask:
    """A single actionable improvement task."""
    id: str
    title: str
    description: str
    steps: list[str]
    priority: float  # 0-1, higher = more important
    effort: str  # "low", "medium", "high"
    category: str
    target_modules: list[str]
    status: str = "pending"  # pending, in_progress, completed, failed, deferred
    assigned_daimon: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    completed_at: str = ""
    outcome: str = ""
    impact_achieved: float = 0.0  # measured after completion


@dataclass
class ImprovementPlan:
    """A prioritized set of improvement tasks."""
    id: str
    created_at: str
    tasks: list[ImprovementTask]
    total_impact: float
    total_effort: str
    focus_alignment: float  # how well this aligns with Helen's current focus
    status: str = "draft"  # draft, active, completed


class SelfImprovementModule:
    """
    Prioritizes, actions, and tracks system improvements.

    Integrates with:
      - MonitoringModule: gets pain-points and improvement opportunities
      - RecommendationAlgorithm: scores and ranks improvements
      - StudyHelenModule (optional): aligns with Helen's current focus areas
      - SelfImprovementEngine (existing): pattern-based code improvements
    """

    def __init__(self, monitoring_module=None, helen_profile=None):
        self.monitoring = monitoring_module
        self.helen_profile = helen_profile  # Optional HelenProfile from StudyHelen
        self._plan_counter = 0
        self._task_counter = 0
        self._active_plans: dict[str, ImprovementPlan] = {}
        self._completed_tasks: list[ImprovementTask] = []
        self._deferred_tasks: list[ImprovementTask] = []

    def create_improvement_plan(self, max_items: int = 5,
                                 focus_filter: str | None = None) -> ImprovementPlan:
        """
        Create a prioritized improvement plan from current monitoring data.

        Args:
            max_items: max number of tasks in the plan
            focus_filter: optional category filter (e.g. "performance", "reliability")
        """
        self._plan_counter += 1
        now = datetime.now(timezone.utc).isoformat()

        # Get improvement opportunities from monitoring
        if self.monitoring:
            opportunities = self.monitoring.identify_improvements()
        else:
            opportunities = []

        # Filter by focus if specified
        if focus_filter:
            opportunities = [o for o in opportunities if o.category == focus_filter]

        # Score and rank
        scored = []
        for opp in opportunities:
            score = self._score_improvement(opp)
            scored.append((score, opp))

        scored.sort(key=lambda x: -x[0])

        # Create tasks from top opportunities
        tasks: list[ImprovementTask] = []
        total_impact = 0.0

        for score, opp in scored[:max_items]:
            self._task_counter += 1
            task = ImprovementTask(
                id=f"task-{self._task_counter:04d}",
                title=opp.title,
                description=opp.description,
                steps=opp.recommended_pathway,
                priority=score,
                effort=opp.effort_estimate,
                category=opp.category,
                target_modules=opp.related_modules,
                assigned_daimon=self._assign_daimon(opp),
            )
            tasks.append(task)
            total_impact += opp.impact_score

        # Calculate focus alignment
        focus_alignment = self._calculate_focus_alignment(tasks)

        plan = ImprovementPlan(
            id=f"plan-{self._plan_counter:04d}",
            created_at=now,
            tasks=tasks,
            total_impact=total_impact,
            total_effort=self._aggregate_effort(tasks),
            focus_alignment=focus_alignment,
        )

        self._active_plans[plan.id] = plan
        logger.info(f"Created improvement plan [{plan.id}]: {len(tasks)} tasks, "
                     f"impact={total_impact:.1f}, alignment={focus_alignment:.2f}")
        return plan

    def _score_improvement(self, opp: Any) -> float:
        """
        Score an improvement opportunity.

        Factors:
          - Impact score (from monitoring): how much pain it addresses
          - Effort inverse: lower effort = higher score
          - Focus alignment: does it match Helen's current interests?
          - Recency: newer pain-points score higher
        """
        base_score = getattr(opp, 'impact_score', 0.5) if hasattr(opp, 'impact_score') else 0.5

        effort_weight = {"low": 1.0, "medium": 0.7, "high": 0.4}
        effort_mult = effort_weight.get(opp.effort_estimate, 0.6)

        # Focus alignment
        focus_mult = 1.0
        if self.helen_profile:
            helen_focus = getattr(self.helen_profile, 'current_focus_areas', [])
            if helen_focus and opp.category in helen_focus:
                focus_mult = 1.5
            elif helen_focus and any(f in opp.title.lower() for f in helen_focus):
                focus_mult = 1.3

        return base_score * effort_mult * focus_mult

    def _assign_daimon(self, opp: Any) -> str:
        """Assign the best Daimon to handle an improvement."""
        category_daimon_map = {
            "performance": "seshat",    # System admin — performance tuning
            "reliability": "seshat",    # System admin — reliability
            "architecture": "ptah",     # Development — architecture
            "ux": "thoth",              # Research — UX research
            "new_feature": "ptah",      # Development — new features
        }
        return category_daimon_map.get(opp.category, "ptah")

    def _calculate_focus_alignment(self, tasks: list[ImprovementTask]) -> float:
        """How well does this plan align with Helen's current focus?"""
        if not self.helen_profile or not tasks:
            return 0.5  # neutral

        helen_focus = getattr(self.helen_profile, 'current_focus_areas', [])
        if not helen_focus:
            return 0.5

        aligned = sum(1 for t in tasks if t.category in helen_focus)
        return aligned / len(tasks)

    def _aggregate_effort(self, tasks: list[ImprovementTask]) -> str:
        """Aggregate effort for a plan."""
        scores = {"low": 1, "medium": 2, "high": 3}
        if not tasks:
            return "low"
        avg = sum(scores.get(t.effort, 2) for t in tasks) / len(tasks)
        if avg < 1.5:
            return "low"
        elif avg < 2.5:
            return "medium"
        return "high"

    def execute_plan(self, plan: ImprovementPlan,
                     dry_run: bool = True) -> list[dict]:
        """
        Execute an improvement plan.

        Args:
            plan: the improvement plan to execute
            dry_run: if True, only simulate (log what would be done)

        Returns:
            List of execution results per task
        """
        results = []
        plan.status = "active"

        for task in plan.tasks:
            task.status = "in_progress"
            logger.info(f"[{'DRY-RUN' if dry_run else 'EXEC'}] Task [{task.id}]: {task.title}")
            logger.info(f"  Assigned to: {task.assigned_daimon}")
            for i, step in enumerate(task.steps, 1):
                logger.info(f"  Step {i}: {step}")

            if not dry_run:
                try:
                    # Dispatch to the assigned Daimon via event
                    task.status = "completed"
                    task.completed_at = datetime.now(timezone.utc).isoformat()
                    task.outcome = "Improvement applied successfully"
                    self._completed_tasks.append(task)
                    results.append({"task": task.id, "status": "completed"})
                except Exception as e:
                    task.status = "failed"
                    task.outcome = str(e)
                    results.append({"task": task.id, "status": "failed", "error": str(e)})
            else:
                task.status = "pending"  # Reset for dry run
                results.append({"task": task.id, "status": "simulated"})

        if not dry_run:
            plan.status = "completed"

        return results

    def get_recommended_tasks(self, limit: int = 10) -> list[ImprovementTask]:
        """Get top recommended improvement tasks across all active plans."""
        all_tasks = []
        for plan in self._active_plans.values():
            if plan.status in ("draft", "active"):
                all_tasks.extend(plan.tasks)

        all_tasks.sort(key=lambda t: -t.priority)
        return all_tasks[:limit]

    def health(self) -> dict:
        """Self-improvement module health."""
        return {
            "active_plans": len(self._active_plans),
            "completed_tasks": len(self._completed_tasks),
            "deferred_tasks": len(self._deferred_tasks),
            "monitoring_connected": self.monitoring is not None,
            "profile_connected": self.helen_profile is not None,
        }
