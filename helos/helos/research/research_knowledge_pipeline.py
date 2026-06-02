"""
Research Knowledge Pipeline — Structured ingestion of research output into Graphiti.

Usage:
    from helos.research.research_knowledge_pipeline import ResearchKnowledgePipeline
    rkp = ResearchKnowledgePipeline()
    await rkp.ingest_research(research_result)
    await rkp.ingest_reflection(reflection_result)
    await rkp.ingest_manual(subject, predicate, obj)
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.research.knowledge_pipeline")


@dataclass
class KnowledgeUnit:
    """A single structured knowledge assertion."""
    subject: str = ""
    predicate: str = ""
    object: str = ""
    context: str = ""
    confidence: float = 0.5
    source: str = ""
    source_url: str = ""
    daimon: str = "system"
    mode: str = "manual"
    domain: str = "general"
    quality_tier: str = "B"
    timestamp: str = ""
    episode_id: str = ""
    id: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_fact(self) -> str:
        parts = [self.subject, self.predicate, self.object]
        if self.context:
            parts.append(f"({self.context})")
        return " ".join(parts)

    def to_graphiti_content(self) -> str:
        lines = [
            f"**Fact**: {self.to_fact()}",
            f"**Subject**: {self.subject}",
            f"**Predicate**: {self.predicate}",
            f"**Object**: {self.object}",
        ]
        if self.context:
            lines.append(f"**Context**: {self.context}")
        if self.source:
            lines.append(f"**Source**: {self.source}")
        if self.source_url:
            lines.append(f"**Source URL**: {self.source_url}")
        lines.append(f"**Confidence**: {self.confidence:.0%}")
        lines.append(f"**Quality Tier**: {self.quality_tier}")
        lines.append(f"**Domain**: {self.domain}")
        lines.append(f"**Produced by**: {self.daimon} ({self.mode})")
        return "\n".join(lines)


@dataclass
class KnowledgeIngestion:
    """Result of ingesting a research result."""
    id: str = ""
    timestamp: str = ""
    source_type: str = ""
    units_created: int = 0
    units_deduped: int = 0
    episodes_created: list = field(default_factory=list)
    entities_detected: list = field(default_factory=list)
    domain: str = "general"
    errors: list = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()


class DomainClassifier:
    """Classifies knowledge units into domains."""

    DOMAIN_KEYWORDS = {
        "AI-Systems": [
            "ai", "llm", "agent", "artificial intelligence", "machine learning",
            "neural", "gpt", "model", "knowledge graph", "rag", "embedding",
            "transformer", "deep learning", "nlp", "prompt", "inference",
            "copilot", "chatbot", "tool use", "autonomous", "multi-agent",
            "vector", "database", "orchestration", "workflow",
        ],
        "Enochian-Magic": [
            "enochian", "dee", "kelley", "aethyr", "angelical",
            "watchtower", "great table", "call", "key", "enochian alphabet",
            "golden dawn", "heptarchic", "sigillum",
        ],
        "Ceremonial-Magic": [
            "ceremonial magic", "ritual", "invocation", "evocation",
            "magic", "magick", "crowley", "thelema", "goetia", "theurgy",
            "banishing", "lbrp", "pentagram", "hexagram",
        ],
        "Esoteric-Studies": [
            "esoteric", "occult", "hermetic", "kabbalah", "tarot",
            "astrology", "alchemy", "mysticism", "spiritual", "gnostic",
            "tree of life", "sephirah",
        ],
        "Helos-Internal": [
            "helos", "ilium", "daimon", "thoth", "ptah", "seshat",
            "maat", "anpu", "graphiti", "event bus", "soul module",
            "language module", "research module", "vishwakarma",
        ],
    }

    @classmethod
    def classify(cls, text: str) -> str:
        text_lower = text.lower()
        scores = {}
        for domain, keywords in cls.DOMAIN_KEYWORDS.items():
            score = sum(1 for kw in keywords if kw in text_lower)
            if score > 0:
                scores[domain] = score
        if not scores:
            return "General"
        return max(scores, key=scores.get)


class ResearchKnowledgePipeline:
    """Main pipeline: decomposes research output, stores in Graphiti."""

    def __init__(self):
        self.classifier = DomainClassifier()
        self._graphiti_url = "http://localhost:3100"
        self._memory_callback = None
        self._event_callback = None

    def set_callbacks(self, memory_cb=None, event_cb=None):
        self._memory_callback = memory_cb
        self._event_callback = event_cb

    async def ingest_research(self, research_result: dict) -> KnowledgeIngestion:
        """Ingest a full research pipeline result."""
        daimon = research_result.get("daimon", "thoth")
        mode = research_result.get("mode", "scan")
        synthesis = research_result.get("synthesis", {})
        units = self._decompose_synthesis(synthesis, daimon, mode)
        units = self._classify_units(units)
        episodes = []
        for unit in units:
            try:
                episode_id = await self._store_unit(unit)
                if episode_id:
                    unit.episode_id = episode_id
                    episodes.append(episode_id)
            except Exception:
                pass
        if self._memory_callback:
            try:
                await self._memory_callback(
                    content=f"Research knowledge: {research_result.get('query', '?')} — {len(units)} units",
                    tier="long",
                    source=f"research_knowledge:{daimon}",
                    tags=["knowledge_ingestion", "research", daimon, mode],
                )
            except Exception:
                pass
        if self._event_callback:
            try:
                self._event_callback("knowledge.research_ingested", {
                    "daimon": daimon,
                    "mode": mode,
                    "query": research_result.get("query", ""),
                    "units_count": len(units),
                    "episodes": len(episodes),
                })
            except Exception:
                pass
        domains = set(u.domain for u in units)
        primary_domain = max(domains, key=lambda d: sum(1 for u in units if u.domain == d)) if domains else "general"
        return KnowledgeIngestion(
            source_type="research",
            units_created=len(units),
            episodes_created=episodes,
            entities_detected=list(set(u.subject for u in units)),
            domain=primary_domain,
        )

    async def ingest_reflection(self, reflection: dict) -> KnowledgeIngestion:
        """Ingest a Daimon self-reflection result."""
        daimon = reflection.get("daimon", "unknown")
        units = []
        for finding in reflection.get("findings", []):
            units.append(KnowledgeUnit(
                subject=f"{daimon} capability",
                predicate="assessed_as",
                object=str(finding)[:100],
                context=f"Self-reflection by {daimon}",
                confidence=0.7,
                daimon=daimon,
                mode="reflection",
            ))
        for adjustment in reflection.get("adjustments", []):
            units.append(KnowledgeUnit(
                subject=f"{daimon} workflow",
                predicate="should",
                object=str(adjustment)[:100],
                context="Improvement from reflection",
                confidence=0.6,
                daimon=daimon,
                mode="reflection",
            ))
        units = self._classify_units(units)
        episodes = []
        for unit in units:
            try:
                episode_id = await self._store_unit(unit)
                if episode_id:
                    unit.episode_id = episode_id
                    episodes.append(episode_id)
            except Exception:
                pass
        return KnowledgeIngestion(
            source_type="reflection",
            units_created=len(units),
            episodes_created=episodes,
            entities_detected=list(set(u.subject for u in units)),
        )

    async def ingest_workflow_breakpoint(self, breakpoint: dict) -> KnowledgeIngestion:
        """Ingest a workflow reflection breakpoint."""
        daimon = breakpoint.get("daimon", "unknown")
        findings = breakpoint.get("findings", {})
        units = []
        for skill, data in findings.get("skill_analysis", {}).items():
            units.append(KnowledgeUnit(
                subject=skill,
                predicate="has_effectiveness",
                object=data.get("verdict", "unknown"),
                context=f"Used {data.get('uses', 0)} times",
                confidence=data.get("success_rate", 0.5),
                daimon=daimon,
                mode="workflow_optimization",
            ))
        for gap in findings.get("knowledge_gaps", []):
            units.append(KnowledgeUnit(
                subject=gap.get("context", "unknown"),
                predicate="knowledge_gap",
                object=gap.get("type", "unknown"),
                context=gap.get("suggestion", ""),
                confidence=0.8,
                daimon=daimon,
                mode="knowledge_gap",
            ))
        units = self._classify_units(units)
        episodes = []
        for unit in units:
            try:
                episode_id = await self._store_unit(unit)
                if episode_id:
                    unit.episode_id = episode_id
                    episodes.append(episode_id)
            except Exception:
                pass
        return KnowledgeIngestion(
            source_type="workflow_breakpoint",
            units_created=len(units),
            episodes_created=episodes,
            entities_detected=list(set(u.subject for u in units)),
        )

    async def ingest_manual(self, subject: str, predicate: str, obj: str,
                            context: str = "", source: str = "Helen",
                            confidence: float = 1.0) -> KnowledgeUnit:
        """Ingest a manually provided knowledge assertion."""
        unit = KnowledgeUnit(
            subject=subject,
            predicate=predicate,
            object=obj,
            context=context,
            confidence=confidence,
            source=source,
            daimon="helen",
            mode="manual",
        )
        unit.domain = self.classifier.classify(f"{subject} {obj} {context}")
        episode_id = await self._store_unit(unit)
        if episode_id:
            unit.episode_id = episode_id
        return unit

    def _decompose_synthesis(self, synthesis: dict, daimon: str, mode: str) -> list:
        """Break research synthesis into knowledge units."""
        units = []
        seen = set()
        for point in synthesis.get("key_points", []):
            text = str(point).strip()
            if len(text) < 10:
                continue
            pred, subj, obj = self._extract_relation(text)
            if subj and pred and text[:30] not in seen:
                seen.add(text[:30])
                units.append(KnowledgeUnit(
                    subject=subj[:100],
                    predicate=pred,
                    object=obj[:100] if obj else text[:100],
                    context=text[:150],
                    confidence=0.6,
                    daimon=daimon,
                    mode=mode,
                ))
        for finding in synthesis.get("findings", []):
            if isinstance(finding, dict):
                content = str(finding.get("title", "")) + ": " + str(finding.get("content", finding.get("description", "")))
            else:
                content = str(finding)
            pred, subj, obj = self._extract_relation(content)
            if subj and content[:30] not in seen:
                seen.add(content[:30])
                units.append(KnowledgeUnit(
                    subject=subj[:100],
                    predicate=pred,
                    object=obj[:100] if obj else content[:100],
                    context=content[:150],
                    confidence=0.5,
                    daimon=daimon,
                    mode=mode,
                ))
        return units

    @staticmethod
    def _extract_relation(text: str):
        """Extract (predicate, subject, object) from text."""
        patterns = [
            (r"(\w[\w\s]{2,50})\s+(is|are|was|were)\s+(?:a |an )?([\w\s]{2,80})", "is_a"),
            (r"(\w[\w\s]{2,50})\s+(uses?|utilizes?|employs?)\s+(?:a |an )?([\w\s]{2,80})", "uses"),
            (r"(\w[\w\s]{2,50})\s+(contains?|includes?|consists? of)\s+([\w\s]{2,80})", "contains"),
            (r"(\w[\w\s]{2,50})\s+(enables?|allows?|supports?)\s+([\w\s]{2,80})", "enables"),
            (r"(\w[\w\s]{2,50})\s+(?:differs? from|contrasts? with)\s+([\w\s]{2,80})", "contrasts"),
        ]
        for pattern, predicate in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return (predicate, match.group(1).strip(), match.group(len(match.groups())).strip())
        words = text.split()
        if len(words) >= 3:
            return ("related_to", " ".join(words[:min(5, len(words)//3)]), " ".join(words[min(5, len(words)//3):]))
        return ("states", text[:50], "")

    def _classify_units(self, units: list) -> list:
        for unit in units:
            text = unit.subject + " " + unit.object + " " + unit.context
            unit.domain = self.classifier.classify(text)
        return units

    async def _store_unit(self, unit: KnowledgeUnit) -> str:
        """Store a knowledge unit in Graphiti as an episode."""
        try:
            import urllib.request
            content = unit.to_graphiti_content()
            url = self._graphiti_url + "/remember"
            payload = {
                "content": content,
                "source": "research_knowledge:" + unit.daimon,
                "source_description": "Research knowledge: " + unit.mode + " | " + unit.subject + " -> " + unit.object,
                "episode_type": unit.mode,
                "entity_types": [unit.domain] if unit.domain else [],
            }
            if unit.timestamp:
                payload["reference_time"] = unit.timestamp
            body = json.dumps(payload).encode()
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                return data.get("episode_id", "")
        except Exception as e:
            logger.warning("Graphiti store failed: %s", e)
            return ""


_pipeline = None


def get_knowledge_pipeline() -> ResearchKnowledgePipeline:
    global _pipeline
    if _pipeline is None:
        _pipeline = ResearchKnowledgePipeline()
    return _pipeline
