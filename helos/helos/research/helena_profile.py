#!/usr/bin/env python3
"""
HelenaProfile — Helen/Helena's personal profile for research relevance.

Captures Helen's interests, active projects, research goals, and knowledge
preferences so that research relevance scoring can be personalized.

Loaded from helos-vault and memory; updated through conversation and vault
activity analysis.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.profile.helena")

PROFILE_PATH = Path("C:/Ilium/helos/vault/helena-profile.json")


@dataclass
class InterestArea:
    """A topic area Helen is actively interested in."""
    name: str
    weight: float = 0.5          # 0.0–1.0, how actively engaged
    keywords: list[str] = field(default_factory=list)
    last_active: str = ""        # ISO date
    source: str = ""             # "conversation", "vault", "config"


@dataclass
class HelenProfile:
    """Complete profile for Helena used in relevance scoring."""

    # Identity
    preferred_name: str = "Helena"
    work_name: str = "Helen"

    # Interest areas (actively tracked)
    interests: list[InterestArea] = field(default_factory=list)

    # Active projects (from vault analysis and conversation)
    active_projects: list[str] = field(default_factory=list)

    # Knowledge gaps Helen has explicitly mentioned
    stated_gaps: list[str] = field(default_factory=list)

    # Preferred research depth for different topics
    depth_preferences: dict[str, str] = field(default_factory=lambda: {
        "default": "deep",
        "technical": "comprehensive",
        "esoteric": "deep",
        "quick-lookup": "quick",
    })

    # Communication preferences
    prefers_poetic: bool = True
    prefers_structure: bool = True
    max_report_length: str = "full"  # summary / standard / full

    # Metadata
    profile_version: int = 1
    last_updated: str = ""

    def __post_init__(self):
        if not self.last_updated:
            self.last_updated = datetime.now(timezone.utc).isoformat()

    # ── Relevance scoring ──

    def score_topic(self, topic: str, context: str = "") -> float:
        """
        Score how relevant a topic is to Helen's interests.
        Returns 0.0–1.0.
        """
        text = f"{topic} {context}".lower()
        score = 0.0
        max_possible = 0.0

        for interest in self.interests:
            max_possible += interest.weight
            # Direct name match
            if interest.name.lower() in text:
                score += interest.weight * 0.8
            # Keyword matches
            kw_score = 0.0
            for kw in interest.keywords:
                if kw.lower() in text:
                    kw_score += 0.3 * interest.weight
            score += min(kw_score, interest.weight * 0.6)

        # Depth bonus: prefer topics matching active projects
        for proj in self.active_projects:
            if proj.lower() in text:
                score += 0.15

        if max_possible > 0:
            return min(1.0, score / max(max_possible * 0.5, 0.01))
        return 0.3  # default: moderate interest for unknown topics

    def best_depth(self, topic: str) -> str:
        """Determine preferred research depth for a topic."""
        topic_lower = topic.lower()
        for key, depth in self.depth_preferences.items():
            if key in topic_lower:
                return depth
        return self.depth_preferences.get("default", "deep")

    # ── Persistence ──

    def save(self, path: str | Path = PROFILE_PATH):
        """Persist profile to JSON."""
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "preferred_name": self.preferred_name,
            "work_name": self.work_name,
            "interests": [
                {"name": i.name, "weight": i.weight, "keywords": i.keywords,
                 "last_active": i.last_active, "source": i.source}
                for i in self.interests
            ],
            "active_projects": self.active_projects,
            "stated_gaps": self.stated_gaps,
            "depth_preferences": self.depth_preferences,
            "prefers_poetic": self.prefers_poetic,
            "prefers_structure": self.prefers_structure,
            "max_report_length": self.max_report_length,
            "profile_version": self.profile_version,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        logger.info("Helena profile saved: %s", p)

    @classmethod
    def load(cls, path: str | Path = PROFILE_PATH) -> "HelenProfile":
        """Load profile from JSON, or create default."""
        p = Path(path)
        if not p.exists():
            return cls._default()
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            interests = [InterestArea(**i) for i in data.get("interests", [])]
            return cls(
                preferred_name=data.get("preferred_name", "Helena"),
                work_name=data.get("work_name", "Helen"),
                interests=interests,
                active_projects=data.get("active_projects", []),
                stated_gaps=data.get("stated_gaps", []),
                depth_preferences=data.get("depth_preferences", {}),
                prefers_poetic=data.get("prefers_poetic", True),
                prefers_structure=data.get("prefers_structure", True),
                max_report_length=data.get("max_report_length", "full"),
                last_updated=data.get("last_updated", ""),
            )
        except Exception as e:
            logger.warning("Failed to load Helena profile: %s, using default", e)
            return cls._default()

    @classmethod
    def _default(cls) -> "HelenProfile":
        """Build default profile from known context about Helen/Helena."""
        return cls(
            preferred_name="Helena",
            work_name="Helen",
            interests=[
                InterestArea(
                    name="AI Personal Assistant Design",
                    weight=0.9,
                    keywords=["ai agent", "personal assistant", "llm", "agent",
                              "hermes", "agentic", "autonomous"],
                    source="conversation",
                ),
                InterestArea(
                    name="Obsidian & Knowledge Management",
                    weight=0.85,
                    keywords=["obsidian", "vault", "second brain", "pkm",
                              "knowledge graph", "zettelkasten", "note-taking",
                              "helopedia", "chroma", "embedding"],
                    source="conversation",
                ),
                InterestArea(
                    name="Multi-Agent Systems",
                    weight=0.8,
                    keywords=["multi-agent", "agent orchestration", "harness",
                              "sub-agent", "delegation", "agent dispatch",
                              "thoth", "vishwakarma", "scribe"],
                    source="conversation",
                ),
                InterestArea(
                    name="Memory Systems for AI",
                    weight=0.85,
                    keywords=["memory", "context", "retrieval", "rag",
                              "vector store", "chromadb", "long-term memory",
                              "short-term memory", "reflective memory",
                              "context engineering", "context window"],
                    source="conversation",
                ),
                InterestArea(
                    name="Enoccian Magick & Esotericism",
                    weight=0.75,
                    keywords=["enochian", "aethyr", "esotericism", "magick",
                              "theurgy", "occult", "ritual", "divine",
                              "hermetic", "kabbalistic", "alchemy"],
                    source="conversation",
                ),
                InterestArea(
                    name="Self-Cultivation & Inner Development",
                    weight=0.7,
                    keywords=["self-cultivation", "meditation", "consciousness",
                              "individuation", "henosis", "spiritual",
                              "inner work", "contemplation"],
                    source="conversation",
                ),
                InterestArea(
                    name="Container Infrastructure",
                    weight=0.5,
                    keywords=["docker", "container", "fastapi", "streamlit",
                              "deployment", "service", "api"],
                    source="conversation",
                ),
                InterestArea(
                    name="Software Architecture",
                    weight=0.75,
                    keywords=["architecture", "design pattern", "modularity",
                              "plugin", "kernel", "system design", "helos",
                              "cortex", "pipeline", "protocol"],
                    source="conversation",
                ),
            ],
            active_projects=[
                "Helos AI Operating System",
                "Thoth Research Engine",
                "Vishwakarma Architect",
                "Obsidian Vault Integration",
                "Hermes Plugin Bridge",
            ],
            depth_preferences={
                "default": "deep",
                "technical": "comprehensive",
                "enochian": "deep",
                "esoteric": "deep",
                "quick-lookup": "quick",
                "code": "deep",
                "implementation": "comprehensive",
            },
        )

    # ── Vault analysis ──

    def analyze_vault_and_update(self, vault_path: str | Path) -> int:
        """
        Scan vault to detect active interests from recent notes.
        Updates profile weights and returns number of interests updated.
        """
        vault = Path(vault_path)
        if not vault.exists():
            return 0

        # Count mentions per interest area in recent notes
        interest_scores: dict[str, int] = {}
        cutoff_days = 30
        now = datetime.now(timezone.utc)

        for md_file in vault.rglob("*.md"):
            try:
                stat = md_file.stat()
                mod_time = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
                if (now - mod_time).days > cutoff_days:
                    continue

                text = md_file.read_text(encoding="utf-8", errors="replace").lower()
                for interest in self.interests:
                    score = 0
                    if interest.name.lower() in text:
                        score += 3
                    for kw in interest.keywords:
                        score += text.count(kw.lower())
                    if score > 0:
                        interest_scores[interest.name] = interest_scores.get(interest.name, 0) + score
            except Exception:
                continue

        # Update weights based on vault activity
        updated = 0
        for interest in self.interests:
            if interest.name in interest_scores:
                # Bump weight toward 1.0 based on activity
                bump = min(0.1, interest_scores[interest.name] * 0.01)
                interest.weight = min(1.0, interest.weight + bump)
                interest.last_active = datetime.now(timezone.utc).isoformat()
                updated += 1

        if updated > 0:
            self.save()
            logger.info("Profile updated from vault: %d interests adjusted", updated)

        return updated


# ── Singleton ──
_profile: HelenProfile | None = None


def get_helena_profile(refresh: bool = False) -> HelenProfile:
    global _profile
    if _profile is None or refresh:
        _profile = HelenProfile.load()
    return _profile
