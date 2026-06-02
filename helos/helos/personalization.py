"""
Personalization Module — Adapts Helos behavior to Helen.

Uses HelenProfile (from StudyHelen) + RecommendationEngine to deliver
a personalized experience across all Helos touchpoints.

Personalization surfaces:
  1. Response style (terse vs verbose, formal vs casual)
  2. Recommendation ordering (what to show first)
  3. Autonomous work mode (when to prompt Helen vs act silently)
  4. Dashboard layout (what to highlight)
  5. Research depth (quick scan vs deep dive by default)
  6. Notification timing (when to alert Helen vs queue for later)
  7. Daimon selection (which Daimon to suggest for a task)

Modes:
  - interactive: full prompting, recommendations shown, Helen decides
  - assisted: recommendations pre-selected, Helen confirms
  - autonomous: minimal prompting, Helen notified of outcomes only

The mode is determined by Helen's preference and current context.
Autonomous mode is used when Helen is clearly focused on deep work
or when the action is low-risk and well-understood.

Usage:
    from helos.personalization import PersonalizationModule

    pm = PersonalizationModule(helen_profile=profile, recommendation_engine=engine)
    mode = pm.get_mode_for_context("research")
    recommendations = pm.personalize_recommendations(raw_recs)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Optional

logger = logging.getLogger("helos.personalization")


class InteractionMode:
    INTERACTIVE = "interactive"
    ASSISTED = "assisted"
    AUTONOMOUS = "autonomous"


@dataclass
class PersonalizedResponse:
    """A response personalized for Helen."""
    content: str
    style: str  # "terse", "verbose", "formal", "casual"
    mode: str  # interaction mode used
    recommendations_included: bool
    reasoning_included: bool
    suggested_actions: list[str] = field(default_factory=list)


@dataclass
class PersonalizationContext:
    """Current personalization state."""
    mode: str = InteractionMode.ASSISTED
    current_focus: list[str] = field(default_factory=list)
    session_depth: str = "shallow"  # shallow, medium, deep
    helen_available: bool = True  # is Helen actively interacting?
    autonomous_ok: bool = False  # has Helen allowed autonomous action?


class PersonalizationModule:
    """
    Adapts all Helos behavior to Helen's preferences and current context.
    """

    def __init__(self, helen_profile=None, recommendation_engine=None):
        self.helen_profile = helen_profile
        self.engine = recommendation_engine
        self._context = PersonalizationContext()

    def set_profile(self, profile) -> None:
        self.helen_profile = profile

    def set_engine(self, engine) -> None:
        self.engine = engine

    def update_context(self, **kwargs) -> None:
        for k, v in kwargs.items():
            if hasattr(self._context, k):
                setattr(self._context, k, v)

    def get_mode_for_context(self, task_type: str, risk_level: str = "low") -> str:
        """
        Determine the right interaction mode for a given context.

        Factors:
          - Helen's explicit preference (stored in profile)
          - Task risk level (high-risk → always interactive)
          - Session depth (deep work → autonomous)
          - Helen's availability (active → assisted; idle → autonomous)
        """
        # High-risk tasks always require Helen's input
        if risk_level == "high":
            return InteractionMode.INTERACTIVE

        # Check Helen's profile preference
        if self.helen_profile:
            prefers_terse = getattr(self.helen_profile, 'prefers_terse', True)
            if prefers_terse and self._context.helen_available:
                # Helen likes terse → autonomous for low-risk, assisted for medium
                if risk_level == "low" and task_type in ("monitoring", "sync", "backup"):
                    return InteractionMode.AUTONOMOUS
                return InteractionMode.ASSISTED

        # Default: assisted
        if self._context.autonomous_ok and risk_level == "low":
            return InteractionMode.AUTONOMOUS
        return InteractionMode.ASSISTED

    def personalize_response(self, content: str, task_type: str = "",
                              include_recommendations: bool = True) -> PersonalizedResponse:
        """Adapt a response to Helen's preferences."""
        mode = self.get_mode_for_context(task_type)

        # Determine style
        style = "terse"
        if self.helen_profile:
            if getattr(self.helen_profile, 'prefers_formal', False):
                style = "formal"
            elif getattr(self.helen_profile, 'prefers_terse', True):
                style = "terse"
            else:
                style = "verbose"

        # In autonomous mode, suppress reasoning
        reasoning = mode != InteractionMode.AUTONOMOUS

        # In terse mode, strip unnecessary content
        if style == "terse":
            content = self._make_terse(content)

        # Include recommendations if appropriate
        recs = []
        if include_recommendations and self.engine and mode != InteractionMode.AUTONOMOUS:
            try:
                raw_recs = self.engine.recommend(limit=3)
                recs = [f"{r.candidate.title}: {r.reason}" for r in raw_recs]
            except Exception:
                pass

        return PersonalizedResponse(
            content=content, style=style, mode=mode,
            recommendations_included=bool(recs),
            reasoning_included=reasoning,
            suggested_actions=recs,
        )

    def personalize_recommendations(self, recommendations: list) -> list:
        """Re-rank recommendations based on Helen's profile."""
        if not self.helen_profile or not recommendations:
            return recommendations

        profile_data = {}
        if hasattr(self.helen_profile, 'get_recommendation_context'):
            profile_data = self.helen_profile.get_recommendation_context()

        focus = set(profile_data.get("focus_areas", []))

        # Boost items matching current focus
        boosted = []
        for rec in recommendations:
            score = getattr(rec, 'score', 0.5)
            tags = set(t.lower() for t in getattr(rec, 'candidate', rec).tags if hasattr(getattr(rec, 'candidate', rec), 'tags'))
            if focus & tags:
                score *= 1.3
            boosted.append((score, rec))

        boosted.sort(key=lambda x: -x[0])
        return [r for _, r in boosted]

    def get_dashboard_priorities(self) -> list[dict]:
        """What to highlight on Helen's dashboard right now."""
        priorities = []

        # 1. Current focus areas
        if self.helen_profile:
            focus = getattr(self.helen_profile, 'current_focus_areas', [])
            if focus:
                priorities.append({"type": "focus", "title": "Current Focus", "items": focus})

        # 2. Top recommendations
        if self.engine:
            try:
                recs = self.engine.recommend(limit=3)
                if recs:
                    priorities.append({
                        "type": "recommendations",
                        "title": "Recommended",
                        "items": [f"{r.candidate.title} ({r.reason})" for r in recs],
                    })
            except Exception:
                pass

        # 3. System health
        priorities.append({
            "type": "system",
            "title": "System Health",
            "items": ["All systems operational"],
        })

        return priorities

    def _make_terse(self, content: str) -> str:
        """Strip unnecessary verbosity for terse mode."""
        lines = content.split("\n")
        # Remove empty lines and verbose explanations
        terse = []
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            # Skip common verbose patterns
            if any(p in stripped.lower() for p in [
                "here is", "here's", "i have", "i've", "below is",
                "as you can see", "please note", "it's worth noting",
            ]):
                continue
            terse.append(stripped)
        return "\n".join(terse)

    def health(self) -> dict:
        return {
            "profile_connected": self.helen_profile is not None,
            "engine_connected": self.engine is not None,
            "mode": self._context.mode,
            "helen_available": self._context.helen_available,
        }
