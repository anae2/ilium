"""
Recommended Projects + Recommended Research systems.

Uses the Recommendation Algorithm Module to surface:
  - Projects Helen might want to start (based on her interests + system gaps)
  - Research topics Helen might want to explore (based on focus + trends + gaps)

These are presented through the Personalization Module for UI presentation.
In autonomous mode, they're queued for later. In interactive mode, Helen
is prompted with the top recommendations.

Integration:
  - StudyHelenModule: provides Helen's interests and focus areas
  - RecommendationEngine: scores and ranks candidates
  - MonitoringModule: identifies system needs that could become projects
  - Anpu: recommends Daimons for new projects
  - SelfImprovementModule: generates improvement-backed project ideas

Usage:
    from helos.recommendations import RecommendationsModule

    mod = RecommendationsModule(
        helen_profile=profile,
        recommendation_engine=engine,
        monitoring=monitoring,
    )

    projects = mod.get_recommended_projects(limit=5)
    research = mod.get_recommended_research(limit=5)"
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("helos.recommendations")


@dataclass
class RecommendedProject:
    """A project recommendation."""
    id: str
    title: str
    description: str
    tags: list[str]
    impact: float
    effort: str
    priority: float
    reason: str
    recommended_daimons: list[str] = field(default_factory=list)
    source: str = ""  # "monitoring", "profile", "anpu", "self_improvement"


@dataclass
class RecommendedResearch:
    """A research topic recommendation."""
    id: str
    title: str
    description: str
    tags: list[str]
    depth: str = "deep"  # quick, deep
    priority: float = 0.5
    reason: str = ""
    source: str = ""


class RecommendationsModule:
    """
    Generates and manages recommended projects and research topics.
    """

    def __init__(self, helen_profile=None, recommendation_engine=None,
                 monitoring=None, anpu=None, personalization=None):
        self.helen_profile = helen_profile
        self.engine = recommendation_engine
        self.monitoring = monitoring
        self.anpu = anpu
        self.perso = personalization

    def get_recommended_projects(self, limit: int = 5) -> list[RecommendedProject]:
        """Get personalized project recommendations."""
        candidates: list[RecommendedProject] = []

        # 1. From self-improvement opportunities
        if self.monitoring:
            improvements = self.monitoring.identify_improvements()
            for imp in improvements:
                daimons = []
                if self.anpu:
                    try:
                        import asyncio
                        daimons = asyncio.get_event_loop().run_until_complete(
                            self.anpu.recommend_daimons_for_project(
                                imp.title, imp.description)
                        )
                    except Exception:
                        daimons = ["ptah"]

                candidates.append(RecommendedProject(
                    id=f"proj-imp-{imp.id}",
                    title=imp.title,
                    description=imp.description,
                    tags=[imp.category] + imp.related_modules,
                    impact=imp.impact_score,
                    effort=imp.effort_estimate,
                    priority=imp.impact_score,
                    reason=imp.recommended_pathway[0] if imp.recommended_pathway else imp.description,
                    recommended_daimons=daimons,
                    source="monitoring",
                ))

        # 2. From Helen's interests
        if self.helen_profile:
            interests = getattr(self.helen_profile, 'research_interests', [])
            for interest in interests[:5]:
                candidates.append(RecommendedProject(
                    id=f"proj-int-{interest}",
                    title=f"Deep Dive: {interest.title()}",
                    description=f"Comprehensive project exploring {interest} "
                                f"based on Helen's research interests",
                    tags=[interest, "research", "deep_dive"],
                    impact=0.7,
                    effort="high",
                    priority=0.6,
                    reason=f"Matches Helen's research interest in {interest}",
                    recommended_daimons=["thoth", "ptah"],
                    source="profile",
                ))

        # Score via engine
        if self.engine:
            for proj in candidates:
                self.engine.add_candidate(
                    type="project",
                    title=proj.title,
                    description=proj.description,
                    tags=proj.tags,
                    impact=proj.impact,
                    effort=proj.effort,
                    source=proj.source,
                )

            try:
                ranked = self.engine.recommend(category="project", limit=limit)
                # Map back to RecommendedProject
                results = []
                for r in ranked:
                    for proj in candidates:
                        if proj.title == r.candidate.title:
                            proj.priority = r.score
                            results.append(proj)
                            break
                results.sort(key=lambda p: -p.priority)
                return results[:limit]
            except Exception:
                pass

        candidates.sort(key=lambda p: -p.priority)
        return candidates[:limit]

    def get_recommended_research(self, limit: int = 5) -> list[RecommendedResearch]:
        """Get personalized research topic recommendations."""
        candidates: list[RecommendedResearch] = []

        # 1. From Helen's current focus
        if self.helen_profile:
            focus = getattr(self.helen_profile, 'current_focus_areas', [])
            for f in focus[:5]:
                candidates.append(RecommendedResearch(
                    id=f"res-focus-{f}",
                    title=f"{f.title()} — Current Focus Deep Dive",
                    description=f"Research {f} in depth based on your current focus",
                    tags=[f, "deep_dive"],
                    depth="deep",
                    priority=0.9,
                    reason=f"You're currently focused on {f}",
                    source="profile",
                ))

        # 2. From knowledge gaps (identified by thoth/research gaps)
        # This would integrate with Thoth's gap analysis

        # Score and rank
        candidates.sort(key=lambda c: -c.priority)
        return candidates[:limit]

    def record_feedback(self, item_id: str, accepted: bool) -> None:
        """Record Helen's feedback on a recommendation."""
        if self.engine:
            self.engine.record_feedback(item_id, accepted)

        if self.helen_profile:
            if accepted:
                self.helen_profile.accepted_recommendations += 1
            else:
                self.helen_profile.rejected_recommendations += 1

    def health(self) -> dict:
        return {
            "profile_connected": self.helen_profile is not None,
            "engine_connected": self.engine is not None,
            "monitoring_connected": self.monitoring is not None,
        }
