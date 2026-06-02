"""
Study Helen Module — Helen Profiling System.

Builds and maintains a dynamic profile of Helen based on:
  - Explicit preferences (what she tells Helos)
  - Behavioral patterns (how she uses the system)
  - Interaction history (what she asks for, when, how often)
  - Feedback signals (what she accepts/rejects from recommendations)
  - Session patterns (time of day, session length, focus areas)

The profile is used by:
  - RecommendationAlgorithm: to personalize recommendations
  - PersonalizationModule: to adapt Helos behavior to Helen
  - Anpu: to understand what Daimons/Workflows would benefit Helen most

This is NOT surveillance — it's preference learning. Helen can always
view, modify, or delete her profile.

Usage:
    from helos.study_helen import HelenProfile, StudyHelenModule

    study = StudyHelenModule()
    study.record_interaction("research", "Enochian magic", accepted=True)
    profile = study.get_profile()
    print(profile.current_focus_areas)  # ["enochian", "research"]
"""

from __future__ import annotations

import json
import logging
from collections import Counter, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger("helos.study_helen")


@dataclass
class HelenProfile:
    """Dynamic profile of Helen's preferences and behavior."""

    # Identity
    name: str = "Helen"
    preferred_address: str = "Helen"  # casual; "Helena" for formal/poetic

    # Communication style
    prefers_terse: bool = True
    prefers_formal: bool = False
    language: str = "English"

    # Focus areas (topics she's currently most interested in)
    current_focus_areas: list[str] = field(default_factory=list)
    focus_history: list[dict[str, Any]] = field(default_factory=list)

    # Interaction patterns
    top_topics: dict[str, int] = field(default_factory=dict)  # topic → frequency
    top_event_types: dict[str, int] = field(default_factory=dict)
    average_session_minutes: float = 30.0
    preferred_session_time: str = ""  # "morning", "afternoon", "evening", "night"

    # Feedback signals
    accepted_recommendations: int = 0
    rejected_recommendations: int = 0
    recommendation_feedback: list[dict[str, Any]] = field(default_factory=list)

    # Interests (derived from behavior)
    research_interests: list[str] = field(default_factory=list)
    project_interests: list[str] = field(default_factory=list)
    avoided_topics: list[str] = field(default_factory=list)

    # Model preferences
    model_switches_per_session: float = 2.0
    prefers_free_tier: bool = True

    # System interaction
    total_interactions: int = 0
    first_seen: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    last_active: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    # Vault preferences
    preferred_note_structure: str = "wiki"  # wiki, zettel, para
    uses_webclipper: bool = True
    uses_daily_notes: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "preferred_address": self.preferred_address,
            "communication_style": {
                "terse": self.prefers_terse,
                "formal": self.prefers_formal,
            },
            "current_focus_areas": self.current_focus_areas,
            "top_topics": dict(sorted(self.top_topics.items(), key=lambda x: -x[1])[:20]),
            "top_event_types": dict(sorted(self.top_event_types.items(), key=lambda x: -x[1])[:10]),
            "average_session_minutes": self.average_session_minutes,
            "research_interests": self.research_interests,
            "project_interests": self.project_interests,
            "total_interactions": self.total_interactions,
            "recommendation_acceptance_rate": self.recommendation_acceptance_rate,
            "last_active": self.last_active,
        }

    @property
    def recommendation_acceptance_rate(self) -> float:
        total = self.accepted_recommendations + self.rejected_recommendations
        if total == 0:
            return 0.5  # neutral prior
        return self.accepted_recommendations / total

    @classmethod
    def from_dict(cls, d: dict) -> "HelenProfile":
        p = cls()
        p.name = d.get("name", "Helen")
        p.preferred_address = d.get("preferred_address", "Helen")
        p.prefers_terse = d.get("communication_style", {}).get("terse", True)
        p.current_focus_areas = d.get("current_focus_areas", [])
        p.top_topics = d.get("top_topics", {})
        p.top_event_types = d.get("top_event_types", {})
        p.research_interests = d.get("research_interests", [])
        p.project_interests = d.get("project_interests", [])
        p.total_interactions = d.get("total_interactions", 0)
        p.accepted_recommendations = d.get("accepted_recommendations", 0)
        p.rejected_recommendations = d.get("rejected_recommendations", 0)
        return p


class StudyHelenModule:
    """
    Observes and learns Helen's preferences and behavior patterns.

    All observation is opt-out (Helen can disable any tracking).
    Profile is stored locally and never leaves Helen's machine.
    """

    def __init__(self, helos_home: Path | None = None):
        self.helos_home = helos_home
        self._profile = HelenProfile()
        self._interactions: deque[dict] = deque(maxlen=10000)
        self._session_start: str = datetime.now(timezone.utc).isoformat()
        self._enabled = True
        self._load_profile()

    def _profile_path(self) -> Path:
        if self.helos_home:
            return self.helos_home / "helen_profile.json"
        from helos.kernel.config import config
        return config.helos_home / "helen_profile.json"

    def _load_profile(self) -> None:
        path = self._profile_path()
        if path.exists():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                self._profile = HelenProfile.from_dict(data)
                logger.info(f"Helen profile loaded: {self._profile.total_interactions} interactions")
            except Exception:
                self._profile = HelenProfile()

    def _save_profile(self) -> None:
        path = self._profile_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(self._profile.to_dict(), indent=2), encoding="utf-8")
        except Exception as e:
            logger.debug(f"Profile save failed: {e}")

    def record_interaction(self, category: str, topic: str,
                           accepted: bool | None = None,
                           metadata: dict | None = None) -> None:
        """Record a Helen interaction for profiling."""
        if not self._enabled:
            return

        now = datetime.now(timezone.utc).isoformat()
        self._profile.total_interactions += 1
        self._profile.last_active = now

        interaction = {
            "timestamp": now,
            "category": category,
            "topic": topic,
            "accepted": accepted,
            "metadata": metadata or {},
        }
        self._interactions.append(interaction)

        # Update topic frequency
        topic_key = topic.lower().split()[0]  # first word as key
        self._profile.top_topics[topic_key] = self._profile.top_topics.get(topic_key, 0) + 1

        # Update event type frequency
        self._profile.top_event_types[category] = self._profile.top_event_types.get(category, 0) + 1

        # Track feedback
        if accepted is True:
            self._profile.accepted_recommendations += 1
        elif accepted is False:
            self._profile.rejected_recommendations += 1

        # Update focus areas (top 5 topics in last 50 interactions)
        self._update_focus_areas()

        # Periodic save
        if self._profile.total_interactions % 10 == 0:
            self._save_profile()

    def _update_focus_areas(self) -> None:
        """Derive current focus areas from recent interactions."""
        recent = list(self._interactions)[-50:]
        topic_counts: Counter[str] = Counter()
        for i in recent:
            words = i["topic"].lower().split()
            for w in words:
                if len(w) > 3:
                    topic_counts[w] += 1

        # Top 5 as current focus
        self._profile.current_focus_areas = [t for t, _ in topic_counts.most_common(5)]

        # Derive research interests
        research_topics = [i["topic"] for i in recent if i["category"] in ("research", "study")]
        if research_topics:
            self._profile.research_interests = list(set(
                t.lower().split()[0] for t in research_topics
            ))[:10]

    def record_explicit_preference(self, key: str, value: Any) -> None:
        """Record an explicit preference Helen has stated."""
        if not self._enabled:
            return
        setattr(self._profile, key, value)
        logger.info(f"Helen preference recorded: {key} = {value}")
        self._save_profile()

    def get_profile(self) -> HelenProfile:
        """Get the current Helen profile."""
        self._update_focus_areas()
        return self._profile

    def get_recommendation_context(self) -> dict:
        """Get profile data formatted for the Recommendation Algorithm."""
        p = self.get_profile()
        return {
            "focus_areas": p.current_focus_areas,
            "top_topics": list(p.top_topics.keys())[:10],
            "research_interests": p.research_interests,
            "preferred_effort": "low" if p.prefers_terse else "medium",
            "acceptance_rate": p.recommendation_acceptance_rate,
            "total_interactions": p.total_interactions,
            "communication_style": "terse" if p.prefers_terse else "verbose",
        }

    def health(self) -> dict:
        return {
            "enabled": self._enabled,
            "total_interactions": self._profile.total_interactions,
            "top_topic": next(iter(self._profile.top_topics), "none"),
            "focus_areas": len(self._profile.current_focus_areas),
            "acceptance_rate": self._profile.recommendation_acceptance_rate,
        }

    def disable(self) -> None:
        self._enabled = False
        logger.info("Study Helen disabled by user")

    def enable(self) -> None:
        self._enabled = True
        logger.info("Study Helen enabled")

    def shutdown(self) -> None:
        self._save_profile()
