"""Relevance Engine — multi-layer knowledge examination and analysis logic-engine.

Scores information (research findings, sources, notes) against four layers:
  𓃥  Task Layer      — relevance to the immediate task at hand
  𓐍  Project Layer   — relevance to the project it belongs to
  𓃀  Helos Layer     — alignment with Helos's general interests
  𓁨  Helen Layer     — personal relevance to Helen's life, practice, and journey

Each layer produces a 0.0–1.0 score.  The final score is a weighted
combination with Helen's layer carrying the greatest weight (0.35).

Usage:
    from helos.research.relevance import engine

    profile = engine.build_profile(task="analyze PKM systems")
    score = engine.score("some research finding ...")
    filtered = engine.filter(search_results)
    ranked = engine.rank(search_results)
    explanation = engine.explain(search_results[0])
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

logger = logging.getLogger("helos.research.relevance")

# ── layer weight constants ───────────────────────────────────────────

LAYER_WEIGHTS: dict[str, float] = {
    "task": 0.25,
    "project": 0.20,
    "helos": 0.20,
    "helen": 0.35,
}

LAYER_NAMES = {
    "task": "Task at Hand",
    "project": "Project Context",
    "helos": "Helos General Interests",
    "helen": "Helen's Personal Relevance",
}

LAYER_GLYPHS = {
    "task": "\u13063",    # 𓃥
    "project": "\u1300d",  # 𓐍
    "helos": "\u13003",   # 𓃀
    "helen": "\u13081",   # 𓁨
}


# ── data model ───────────────────────────────────────────────────────


@dataclass
class RelevanceLayer:
    """A single relevance layer with multiple signal types."""

    name: str
    keywords: dict[str, float] = field(default_factory=dict)
    topics: list[list[str]] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)

    def add_keyword(self, keyword: str, weight: float = 1.0):
        self.keywords[keyword.lower()] = weight

    def add_topic(self, *keywords: str):
        self.topics.append([k.lower() for k in keywords])

    def add_domain(self, domain: str):
        self.domains.append(domain.lower())

    def add_pattern(self, pattern: str):
        self.patterns.append(pattern)


@dataclass
class RelevanceProfile:
    """Complete profile across all four relevance layers."""

    task: RelevanceLayer = field(default_factory=lambda: RelevanceLayer("task"))
    project: RelevanceLayer = field(default_factory=lambda: RelevanceLayer("project"))
    helos: RelevanceLayer = field(default_factory=lambda: RelevanceLayer("helos"))
    helen: RelevanceLayer = field(default_factory=lambda: RelevanceLayer("helen"))

    def layer(self, name: str) -> RelevanceLayer:
        return getattr(self, name)

    def set_task_keywords(self, *keywords: str):
        for k in keywords:
            self.task.add_keyword(k)

    def set_task_topics(self, *topics: list[str]):
        for t in topics:
            self.task.add_topic(*t)


@dataclass
class RelevanceScore:
    """Score breakdown for a single content item."""

    content_preview: str = ""
    final_score: float = 0.0
    layer_scores: dict[str, float] = field(default_factory=dict)
    layer_details: dict[str, dict[str, Any]] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "final_score": round(self.final_score, 3),
            "layer_scores": {k: round(v, 3) for k, v in self.layer_scores.items()},
            "layer_details": self.layer_details,
        }


# ── scoring engine ───────────────────────────────────────────────────


class RelevanceEngine:
    """Multi-layer relevance scoring engine.

    Scores a piece of content (text, dict with ``url`` and ``snippet``,
    or ``ResearchNote``) against a ``RelevanceProfile``.
    """

    # ── public API ──────────────────────────────────────────────────

    def score(self, content: str | dict, profile: RelevanceProfile) -> RelevanceScore:
        """Score content against all layers in the profile."""
        text, url = self._extract(content)

        preview = text[:120].replace("\n", " ")
        result = RelevanceScore(content_preview=preview)

        for layer_name in ["task", "project", "helos", "helen"]:
            layer = profile.layer(layer_name)
            layer_score, details = self._score_layer(text, url, layer)
            result.layer_scores[layer_name] = layer_score
            result.layer_details[layer_name] = details

        # Weighted final score
        result.final_score = sum(
            result.layer_scores.get(k, 0.0) * w
            for k, w in LAYER_WEIGHTS.items()
        )

        return result

    def filter(self, items: list[Any], profile: RelevanceProfile,
               threshold: float = 0.25) -> list[dict]:
        """Filter items, keeping only those above the relevance threshold.

        Each item can be a dict (with ``url``, ``title``, ``snippet``)
        or a string.  Returns list of ``{item, score}`` dicts.
        """
        results = []
        for item in items:
            s = self.score(item, profile)
            if s.final_score >= threshold:
                results.append({"item": item, "score": s})
        results.sort(key=lambda x: x["score"].final_score, reverse=True)
        return results

    def rank(self, items: list[Any], profile: RelevanceProfile) -> list[dict]:
        """Rank items by relevance score descending.

        Returns list of ``{item, score}`` dicts (all items included).
        """
        scored = [(item, self.score(item, profile)) for item in items]
        scored.sort(key=lambda x: x[1].final_score, reverse=True)
        return [{"item": item, "score": s} for item, s in scored]

    def explain(self, content: str | dict, profile: RelevanceProfile) -> str:
        """Human-readable explanation of the relevance scoring."""
        s = self.score(content, profile)
        lines = [
            f"Relevance Score: {s.final_score:.3f}",
            "",
        ]
        for layer_name in ["task", "project", "helos", "helen"]:
            ls = s.layer_scores.get(layer_name, 0.0)
            glyph = LAYER_GLYPHS.get(layer_name, "")
            label = LAYER_NAMES.get(layer_name, layer_name)
            details = s.layer_details.get(layer_name, {})
            lines.append(f"  {glyph} {label}: {ls:.3f}")
            if details.get("matched_keywords"):
                lines.append(f"      keywords: {', '.join(details['matched_keywords'][:5])}")
            if details.get("matched_topics"):
                lines.append(f"      topics: {', '.join(details['matched_topics'][:3])}")
            if details.get("matched_domains"):
                lines.append(f"      domains: {', '.join(details['matched_domains'][:3])}")
        lines.append("")
        lines.append(f"  Preview: {s.content_preview[:80]}")
        return "\n".join(lines)

    # ── internal ────────────────────────────────────────────────────

    def _extract(self, content: str | dict) -> tuple[str, str]:
        """Normalize content into (text, url)."""
        if isinstance(content, str):
            return content, ""
        if isinstance(content, dict):
            text = " ".join([
                str(content.get("title", "")),
                str(content.get("snippet", "")),
                str(content.get("content", "")),
                str(content.get("summary", "")),
            ])
            url = content.get("url", "")
            return text, url
        return str(content), ""

    def _score_layer(self, text: str, url: str,
                     layer: RelevanceLayer) -> tuple[float, dict]:
        """Score text+url against a single layer."""
        text_lower = text.lower()
        details: dict[str, Any] = {
            "matched_keywords": [],
            "matched_topics": [],
            "matched_domains": [],
            "matched_patterns": [],
        }

        # 1) Keyword scoring
        kw_score = 0.0
        if layer.keywords:
            total_weight = sum(layer.keywords.values())
            matched_weight = 0.0
            for k, w in layer.keywords.items():
                if k in text_lower:
                    matched_weight += w
                    details["matched_keywords"].append(k)
            kw_score = matched_weight / total_weight if total_weight > 0 else 0.0

        # 2) Topic scoring
        topic_score = 0.0
        if layer.topics:
            matched_topics = 0
            for topic_keywords in layer.topics:
                if any(kw in text_lower for kw in topic_keywords):
                    matched_topics += 1
                    # Store representative keyword from the topic
                    details["matched_topics"].append(topic_keywords[0])
            topic_score = matched_topics / len(layer.topics)

        # 3) Domain scoring
        domain_score = 0.0
        if url and layer.domains:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            if any(d in domain for d in layer.domains):
                domain_score = 1.0
                details["matched_domains"].append(domain)
            elif any(d in url.lower() for d in layer.domains):
                domain_score = 0.5
                details["matched_domains"].append(domain)

        # 4) Pattern scoring
        pattern_score = 0.0
        if layer.patterns:
            matched = 0
            for p in layer.patterns:
                if re.search(p, text, re.IGNORECASE):
                    matched += 1
                    details["matched_patterns"].append(p)
            pattern_score = matched / len(layer.patterns)

        # Combined: max of all signals (any strong signal suffices)
        combined = max(kw_score, topic_score, domain_score, pattern_score)
        details["keyword_score"] = round(kw_score, 3)
        details["topic_score"] = round(topic_score, 3)
        details["domain_score"] = round(domain_score, 3)
        details["pattern_score"] = round(pattern_score, 3)

        return combined, details


# ── profile building ─────────────────────────────────────────────────


class RelevanceProfileBuilder:
    """Builds RelevanceProfiles from vault content and project context."""

    def __init__(self):
        from helos.kernel.config import config
        self.vault_path = config.vault_path
        self.project_root = config.helos_home

    def build_profile(self, task: str = "",
                      task_keywords: list[str] | None = None) -> RelevanceProfile:
        """Build a complete profile from all available sources."""
        profile = RelevanceProfile()

        # Task layer — from the query
        self._build_task_layer(profile, task, task_keywords)

        # Project layer — from project files
        self._build_project_layer(profile)

        # Helos layer — from system docs and built-in interests
        self._build_helos_layer(profile)

        # Helen layer — from SOUL.md and vault/Helen
        self._build_helen_layer(profile)

        return profile

    def build_helen_profile(self) -> RelevanceLayer:
        """Build just Helen's layer (useful for filtering independently)."""
        layer = RelevanceLayer("helen")
        self._populate_helen_layer(layer)
        return layer

    # ── layer builders ──────────────────────────────────────────────

    def _build_task_layer(self, profile: RelevanceProfile, task: str,
                          extra_keywords: list[str] | None):
        layer = profile.task
        if task:
            words = re.findall(r"[a-zA-Z][a-zA-Z0-9]{2,}", task.lower())
            stopwords = {"the", "and", "for", "with", "that", "this", "from",
                         "how", "what", "why", "are", "can", "does", "using",
                         "their", "them", "they", "been", "have", "has", "into",
                         "its", "all", "not", "but", "was", "were", "will"}
            for w in words:
                if w not in stopwords:
                    layer.add_keyword(w)
        if extra_keywords:
            for k in extra_keywords:
                layer.add_keyword(k)

    def _build_project_layer(self, profile: RelevanceProfile):
        layer = profile.project

        # Helos project identity
        project_keywords = [
            "helos", "thoth", "hermes", "opencode", "agent",
            "research", "pipeline", "phase", "dispatch", "skill",
            "vault", "knowledge", "memory", "graph", "synthesis",
            "integration", "reflection", "lifecycle", "environment",
            "source index", "relevance", "archiver",
        ]
        for k in project_keywords:
            layer.add_keyword(k)

        # Project topics
        layer.add_topic("helos", "hermes", "thoth")
        layer.add_topic("research", "pipeline", "phase", "research-development")
        layer.add_topic("knowledge", "vault", "graph", "memory")
        layer.add_topic("agent", "dispatch", "skill", "registry")

        # Project domains
        layer.add_domain("github.com/helos")
        layer.add_domain("github.com/anomalyco")

    def _build_helos_layer(self, profile: RelevanceProfile):
        layer = profile.helos

        # Helos's core interests
        helos_keywords = [
            "personal knowledge management", "knowledge graph",
            "memory system", "vector database", "embedding",
            "semantic search", "AI agent", "agent memory",
            "retrieval augmented generation", "RAG",
            "obsidian", "markdown", "bidirectional link",
            "second brain", "ontology", "taxonomy",
            "self-improving system", "autonomous agent",
            "multi-agent system", "agent coordination",
            "knowledge representation", "information retrieval",
            "machine learning", "natural language processing",
            "consciousness", "esoteric", "numinous",
            "individuation", "henosis", "transformation",
        ]
        for k in helos_keywords:
            layer.add_keyword(k)

        # Helos topics
        layer.add_topic("knowledge management", "second brain", "pkm")
        layer.add_topic("agent memory", "rag", "retrieval")
        layer.add_topic("obsidian", "markdown", "vault", "note-taking")
        layer.add_topic("esoteric", "consciousness", "numinous")
        layer.add_topic("multi-agent", "autonomous", "coordination")
        layer.add_topic("knowledge graph", "ontology", "semantic")
        layer.add_topic("self-improvement", "evolution", "adaptation")

        # Helos domains (academic + industry)
        helos_domains = [
            "arxiv.org", "semanticscholar.org", "aclweb.org",
            "springer.com", "ieee.org", "acm.org",
            "medium.com", "substack.com", "obsidian.md",
            "github.com", "notion.so", " roamresearch.com",
        ]
        for d in helos_domains:
            layer.add_domain(d)

        # Patterns that signal Helos-relevant content
        helos_patterns = [
            r"(knowledge|memory|agent|graph|embedding)\s+(management|system|retrieval|network|store)",
            r"(rag|pkm|llm|nlp|kg|mas)\b",
            r"(second brain|digital garden|zettelkasten|para)",
        ]
        for p in helos_patterns:
            layer.add_pattern(p)

    def _build_helen_layer(self, profile: RelevanceProfile):
        layer = profile.helen
        self._populate_helen_layer(layer)

    def _populate_helen_layer(self, layer: RelevanceLayer):
        """Populate Helen's layer from SOUL.md and vault content."""

        # Core keywords from SOUL.md
        helen_keywords = [
            # Esoteric practice
            "alchemy", "alchemical", "theurgy", "henosis",
            "daoist", "daoism", "taoist", "taoism",
            "western esotericism", "esoteric", "hermetic",
            "gnostic", "mysticism", "mystical",
            "shamanic", "shamanism", "shaman",
            "sacred", "ritual", "ceremony",
            "consciousness", "consciousness-state",
            "astrology", "astrological",
            "numinous", "divine", "transcendent",
            # Personal development
            "individuation", "self-cultivation", "cultivation",
            "self-knowledge", "self-discovery",
            "transformation", "awakening", "illumination",
            "shadow work", "integration",
            # Biohacking
            "biohacking", "bio-hacking", "biohack",
            "longevity", "health optimization",
            "consciousness expansion", "neural plasticity",
            # Life context
            "journal", "reflection", "contemplation",
            "growth", "evolution of self",
            "purpose", "meaning", "vocation",
            "romanticize life", "wonder", "beauty",
            "dimensional ascension", "ascension",
        ]
        for k in helen_keywords:
            layer.add_keyword(k, weight=1.5)

        # High-weight special interests
        high_interest = [
            "henosis", "theurgy", "individuation",
            "alchemy", "daoist cultivation",
            "consciousness-state acquisition",
        ]
        for k in high_interest:
            layer.add_keyword(k, weight=3.0)

        # Topics
        layer.add_topic("alchemy", "alchemical", "hermetic", "transmutation")
        layer.add_topic("daoism", "daoist", "taoist", "wu wei", "qi")
        layer.add_topic("esotericism", "western esotericism", "occult", "hermeticism")
        layer.add_topic("consciousness", "states", "altered", "expansion")
        layer.add_topic("astrology", "astrological", "celestial", "planetary")
        layer.add_topic("biohacking", "longevity", "optimization", "neural")
        layer.add_topic("individuation", "jung", "shadow", "self-realization")
        layer.add_topic("ritual", "ceremony", "sacred", "practice")
        layer.add_topic("shamanism", "shamanic", "journeying", "spirit")
        layer.add_topic("transformation", "awakening", "ascension", "evolution")

        # Domains Helen might prefer
        helen_domains = [
            "reddit.com/r/alchemy", "reddit.com/r/occult",
            "reddit.com/r/astrology", "reddit.com/r/biohackers",
            "aeon.co", "excerpts.numilog.com",
            "gnosticwarrior.com", "hermetics.org",
            "sacred-texts.com", "esotericarchives.com",
        ]
        for d in helen_domains:
            layer.add_domain(d)

        # Try to enrich from vault notes
        self._enrich_from_vault(layer)

    def _enrich_from_vault(self, layer: RelevanceLayer):
        """Scan vault for extra keywords from Helen's own notes."""
        helen_dir = self.vault_path / "Helen"
        if not helen_dir.is_dir():
            return

        for f in sorted(helen_dir.rglob("*.md")):
            try:
                text = f.read_text(encoding="utf-8")
                # Extract words from headers and bullet points (likely topics)
                headers = re.findall(r"^#+\s+(.+)", text, re.MULTILINE)
                bullets = re.findall(r"^-\s+(.+)", text, re.MULTILINE)
                for line in headers + bullets:
                    words = re.findall(r"[a-zA-Z][a-zA-Z]{2,}", line)
                    for w in words:
                        wl = w.lower()
                        if len(wl) > 3 and wl not in layer.keywords:
                            layer.add_keyword(wl, weight=0.5)
            except Exception:
                continue


# ── singleton ────────────────────────────────────────────────────────

engine = RelevanceEngine()
builder = RelevanceProfileBuilder()


def profile_for(task: str = "", **extra_keywords: list[str]) -> RelevanceProfile:
    """Convenience: build a profile from a task description."""
    return builder.build_profile(task=task, task_keywords=extra_keywords.get("keywords"))


def helen_filter(items: list[Any], threshold: float = 0.3) -> list[dict]:
    """Quick-filter items using only Helen's relevance layer."""
    profile = builder.build_profile()
    return engine.filter(items, profile, threshold=threshold)
