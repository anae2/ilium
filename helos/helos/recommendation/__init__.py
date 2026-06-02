"""
Recommendation Algorithm Module — Social-media inspired personalized recommendations.

Uses content-based scoring adapted for system recommendations:
  - Relevance: matches items to Helen's profile (topics, interests, focus)
  - Recency: exponential decay based on time since last activity
  - Impact: estimated impact (from monitoring data or heuristics)
  - Alignment: how well it fits Helen's current context
  - Serendipity: random exploration factor (prevents filter bubble)

Scoring formula:
  score = (relevance × 0.35) + (recency × 0.20) + (impact × 0.25) +
          (alignment × 0.15) + (serendipity × 0.05)

Recommends: Projects, Research topics, Daimons, Workflows, Improvements.

Usage:
    from helos.recommendation import RecommendationEngine

    engine = RecommendationEngine(helen_profile=profile)
    engine.add_candidate(type="project", title="...", tags=[...], ...)
    recommendations = engine.recommend(category="project", limit=5)
"""

from __future__ import annotations

import json
import logging
import math
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("helos.recommendation")


@dataclass
class RecommendationCandidate:
    id: str
    type: str  # "project", "research", "daimon", "workflow", "improvement"
    title: str
    description: str = ""
    tags: list[str] = field(default_factory=list)
    impact: float = 0.5
    effort: str = "medium"
    source: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
    score_breakdown: dict[str, float] = field(default_factory=dict)


@dataclass
class Recommendation:
    candidate: RecommendationCandidate
    rank: int
    score: float
    breakdown: dict[str, float]
    reason: str


class RecommendationEngine:
    """Social-media inspired recommendation engine for Helos."""

    WEIGHTS = {"relevance": 0.35, "recency": 0.20, "impact": 0.25, "alignment": 0.15, "serendipity": 0.05}
    RECENCY_HALF_LIFE_HOURS = 72

    def __init__(self, helen_profile=None):
        self.helen_profile = helen_profile
        self._candidates: dict[str, list[RecommendationCandidate]] = {
            "project": [], "research": [], "daimon": [], "workflow": [], "improvement": [],
        }
        self._shown: set[str] = set()
        self._accepted: set[str] = set()
        self._rejected: set[str] = set()

    def set_profile(self, profile) -> None:
        self.helen_profile = profile

    def add_candidate(self, type: str, title: str, description: str = "",
                      tags: list[str] | None = None, impact: float = 0.5,
                      effort: str = "medium", source: str = "",
                      metadata: dict | None = None) -> RecommendationCandidate:
        cid = f"{type}-{len(self._candidates[type])+1:04d}"
        cand = RecommendationCandidate(
            id=cid, type=type, title=title, description=description,
            tags=tags or [], impact=impact, effort=effort,
            source=source, metadata=metadata or {},
        )
        self._candidates[type].append(cand)
        return cand

    def recommend(self, category: str | None = None, limit: int = 5,
                   exclude_shown: bool = True) -> list[Recommendation]:
        candidates = []
        if category:
            candidates = self._candidates.get(category, []).copy()
        else:
            for cat_list in self._candidates.values():
                candidates.extend(cat_list)

        if exclude_shown:
            candidates = [c for c in candidates if c.id not in self._shown]
        candidates = [c for c in candidates if c.id not in self._rejected]

        scored = []
        for cand in candidates:
            score, breakdown = self._score_candidate(cand)
            cand.score = score
            cand.score_breakdown = breakdown
            scored.append(cand)

        scored.sort(key=lambda c: -c.score)

        recommendations = []
        for rank, cand in enumerate(scored[:limit], 1):
            reason = self._generate_reason(cand, cand.score_breakdown)
            recommendations.append(Recommendation(
                candidate=cand, rank=rank, score=cand.score,
                breakdown=cand.score_breakdown, reason=reason,
            ))
            self._shown.add(cand.id)

        return recommendations

    def _score_candidate(self, cand: RecommendationCandidate) -> tuple[float, dict[str, float]]:
        relevance = self._compute_relevance(cand)
        recency = self._compute_recency(cand)
        impact = cand.impact
        alignment = self._compute_alignment(cand)
        serendipity = random.uniform(0.0, 1.0)

        breakdown = {"relevance": relevance, "recency": recency, "impact": impact,
                     "alignment": alignment, "serendipity": serendipity}

        score = sum(breakdown[k] * self.WEIGHTS[k] for k in self.WEIGHTS)

        if self._accepted:
            score += self._similarity_to_accepted(cand) * 0.1

        return score, breakdown

    def _compute_relevance(self, cand: RecommendationCandidate) -> float:
        if not self.helen_profile:
            return 0.5
        profile_data = self._get_profile_data()
        focus = set(t.lower() for t in profile_data.get("focus_areas", []))
        topics = set(t.lower() for t in profile_data.get("top_topics", []))
        interests = set(t.lower() for t in profile_data.get("research_interests", []))
        all_interest = focus | topics | interests
        cand_tags = set(t.lower() for t in cand.tags)
        if not all_interest or not cand_tags:
            return 0.3
        overlap = len(all_interest & cand_tags)
        return min(1.0, overlap / max(1, len(cand_tags)))

    def _compute_recency(self, cand: RecommendationCandidate) -> float:
        try:
            created = datetime.fromisoformat(cand.created_at.replace("Z", "+00:00"))
            age_hours = (datetime.now(timezone.utc) - created).total_seconds() / 3600
            return math.pow(0.5, age_hours / self.RECENCY_HALF_LIFE_HOURS)
        except Exception:
            return 0.5

    def _compute_alignment(self, cand: RecommendationCandidate) -> float:
        if not self.helen_profile:
            return 0.5
        profile_data = self._get_profile_data()
        preferred = profile_data.get("preferred_effort", "medium")
        return 1.0 if cand.effort == preferred else 0.5

    def _similarity_to_accepted(self, cand: RecommendationCandidate) -> float:
        accepted = []
        for cat_list in self._candidates.values():
            for c in cat_list:
                if c.id in self._accepted:
                    accepted.append(c)
        if not accepted:
            return 0.0
        cand_tags = set(t.lower() for t in cand.tags)
        overlaps = []
        for a in accepted:
            a_tags = set(t.lower() for t in a.tags)
            if cand_tags and a_tags:
                overlaps.append(len(cand_tags & a_tags) / max(1, len(cand_tags | a_tags)))
        return sum(overlaps) / len(overlaps) if overlaps else 0.0

    def _generate_reason(self, cand: RecommendationCandidate, breakdown: dict) -> str:
        reasons = []
        if breakdown.get("relevance", 0) > 0.6:
            matching = [t for t in cand.tags if t.lower() in str(self._get_profile_data())]
            if matching:
                reasons.append(f"matches your interest in {', '.join(matching[:3])}")
            else:
                reasons.append("highly relevant to your current focus")
        if breakdown.get("impact", 0) > 0.7:
            reasons.append("high expected impact")
        if breakdown.get("recency", 0) > 0.7:
            reasons.append("recently identified")
        if not reasons:
            reasons.append("recommended based on system analysis")
        return "; ".join(reasons)

    def _get_profile_data(self) -> dict:
        if hasattr(self.helen_profile, 'get_recommendation_context'):
            return self.helen_profile.get_recommendation_context()
        if isinstance(self.helen_profile, dict):
            return self.helen_profile
        return {}

    def record_feedback(self, candidate_id: str, accepted: bool) -> None:
        if accepted:
            self._accepted.add(candidate_id)
            self._rejected.discard(candidate_id)
        else:
            self._rejected.add(candidate_id)

    def get_stats(self) -> dict:
        return {
            "candidates": {k: len(v) for k, v in self._candidates.items()},
            "shown": len(self._shown),
            "accepted": len(self._accepted),
            "rejected": len(self._rejected),
        }
