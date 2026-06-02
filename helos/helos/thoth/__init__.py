"""
Thoth's Knowledge Management System (TKMS)

Designed by Thoth for Thoth — a rigorous, LLM-driven research arm for Helos.

Thoth, in Egyptian mythology, was the god of knowledge, writing, and wisdom.
He invented writing, maintained the library of the gods, and served as the
keeper of divine records. He was self-created — born from the tongue of Ra,
embodying the power of knowledge itself.

This system embodies that mythic role:

1. **Autonomous Research** — Thoth continuously identifies knowledge gaps,
   formulates research questions, conducts multi-source investigations,
   and synthesizes findings into structured knowledge.

2. **Knowledge Curation** — Thoth maintains the Obsidian vault as a living
   library, organizing research notes, building concept maps, and ensuring
   cross-references between related topics.

3. **Self-Improvement** — Thoth studies its own research patterns, learns
   which strategies yield the highest-quality insights, and continuously
   refines its methodology.

4. **Wisdom Synthesis** — Beyond raw data collection, Thoth synthesizes
   actionable wisdom — connecting disparate findings into coherent
   frameworks that serve the Grand Design.

Architecture:
    ResearchQueue         — Prioritized topic management with maturity tracking
    GapAnalyzer           — Identifies knowledge gaps from graph analysis
    ResearchOrchestrator  — Multi-phase research cycle management
    KnowledgeSynthesizer  — LLM-powered synthesis and insight extraction
    VaultLibrarian        — Obsidian vault organization and cross-referencing
    SelfImprovementEngine — Research strategy optimization
    ThothBrain            — Central orchestrator tying everything together

Usage:
    from helos.thoth import thoth
    thoth.expand_knowledge(topic="AI agent memory systems")
    thoth.autonomous_cycle()  # Full autonomous research cycle
    thoth.status()            # Current knowledge base status
    thoth.research_next()     # Research the highest-priority gap
"""

from __future__ import annotations

import json
import hashlib
import logging
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.thoth")


# ═══════════════════════════════════════════════════════════════════════════
# Domain Models
# ═══════════════════════════════════════════════════════════════════════════


class ResearchPriority(Enum):
    CRITICAL = 5    # Blocker — actively preventing progress
    HIGH = 4        # Important — significant knowledge gap
    MEDIUM = 3      # Valuable — would strengthen the system
    LOW = 2         # Nice-to-horizon scanning
    BACKLOG = 1     # Future exploration


class ResearchStatus(Enum):
    QUEUED = "queued"
    IN_PROGRESS = "in_progress"
    SYNTHESIZING = "synthesizing"
    COMPLETED = "completed"
    FAILED = "failed"
    PAUSED = "paused"


class KnowledgeMaturity(Enum):
    UNKNOWN = "unknown"       # No research yet
    SURFACE = "surface"       # Basic search, no synthesis
    DEVELOPING = "developing" # Multiple sources, initial synthesis
    ESTABLISHED = "established" # Well-researched, good coverage
    DEEP = "deep"             # Comprehensive, nuanced understanding
    WISDOM = "wisdom"         # Synthesized into actionable frameworks


@dataclass
class ResearchTopic:
    """A single research topic in Thoth's queue."""
    id: str = ""
    topic: str = ""
    question: str = ""
    priority: ResearchPriority = ResearchPriority.MEDIUM
    status: ResearchStatus = ResearchStatus.QUEUED
    maturity: KnowledgeMaturity = KnowledgeMaturity.UNKNOWN
    created_at: str = ""
    updated_at: str = ""
    last_researched: str = ""
    research_count: int = 0
    source_count: int = 0
    key_findings: list[str] = field(default_factory=list)
    vault_path: str = ""
    tags: list[str] = field(default_factory=list)
    related_topics: list[str] = field(default_factory=list)
    search_queries: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()
        if not self.updated_at:
            self.updated_at = self.created_at

    def to_dict(self) -> dict:
        d = asdict(self)
        d["priority"] = self.priority.value
        d["status"] = self.status.value
        d["maturity"] = self.maturity.value
        return d

    @classmethod
    def from_dict(cls, data: dict) -> "ResearchTopic":
        data["priority"] = ResearchPriority(data.get("priority", 3))
        data["status"] = ResearchStatus(data.get("status", "queued"))
        data["maturity"] = KnowledgeMaturity(data.get("maturity", "unknown"))
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class KnowledgeNote:
    """A synthesized research note in the vault."""
    id: str = ""
    topic_id: str = ""
    title: str = ""
    vault_path: str = ""
    query: str = ""
    pass_num: int = 1
    sources_count: int = 0
    key_findings: list[str] = field(default_factory=list)
    executive_summary: str = ""
    actionable_items: list[str] = field(default_factory=list)
    future_avenues: list[str] = field(default_factory=list)
    created_at: str = ""
    word_count: int = 0

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()


@dataclass
class ResearchCycleReport:
    """Report from a complete research cycle."""
    id: str = ""
    started_at: str = ""
    completed_at: str = ""
    topics_researched: int = 0
    topics_completed: int = 0
    topics_failed: int = 0
    total_sources: int = 0
    total_new_findings: int = 0
    gaps_identified: int = 0
    gaps_filled: int = 0
    vault_notes_created: int = 0
    knowledge_graph_updates: int = 0
    duration_seconds: float = 0.0
    priority_distribution: dict = field(default_factory=dict)
    maturity_changes: dict = field(default_factory=dict)
    recommendations: list[str] = field(default_factory=list)

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.started_at:
            self.started_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return asdict(self)

    def summary(self) -> str:
        lines = [
            f"# Thoth Research Cycle Report — {self.started_at[:16]}",
            "",
            f"**Duration:** {self.duration_seconds:.1f}s",
            f"**Topics:** {self.topics_researched} researched, {self.topics_completed} completed, {self.topics_failed} failed",
            f"**Sources:** {self.total_sources} total",
            f"**New Findings:** {self.total_new_findings}",
            f"**Gaps:** {self.gaps_identified} identified, {self.gaps_filled} filled",
            f"**Vault Notes:** {self.vault_notes_created} created",
            f"**Graph Updates:** {self.knowledge_graph_updates}",
            "",
        ]
        if self.recommendations:
            lines.append("## Recommendations")
            for r in self.recommendations:
                lines.append(f"- {r}")
            lines.append("")
        return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════════════
# Research Queue
# ═══════════════════════════════════════════════════════════════════════════


class ResearchQueue:
    """
    Thoth's prioritized research queue.

    Manages topics, tracks maturity, prevents redundant research,
    and ensures the highest-impact topics are researched first.

    The queue is persistent — stored as JSON in the vault, surviving
    across sessions and context resets.
    """

    def __init__(self, queue_path: str | None = None):
        self._queue: dict[str, ResearchTopic] = {}
        self._path = Path(queue_path or self._default_path())
        self._load()

    @staticmethod
    def _default_path() -> str:
        return str(Path("C:/Ilium/helos/vault/Systems/Thoth/research-queue.json"))

    def _load(self):
        """Load queue from disk."""
        if self._path.exists():
            try:
                data = json.loads(self._path.read_text(encoding="utf-8"))
                for item in data.get("topics", []):
                    topic = ResearchTopic.from_dict(item)
                    self._queue[topic.id] = topic
                logger.info(f"Loaded {len(self._queue)} topics from research queue")
            except Exception as e:
                logger.warning(f"Failed to load research queue: {e}")

    def _save(self):
        """Persist queue to disk."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "version": "1.0",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "total_topics": len(self._queue),
            "topics": [t.to_dict() for t in self._queue.values()],
        }
        self._path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_topic(
        self,
        topic: str,
        question: str = "",
        priority: ResearchPriority = ResearchPriority.MEDIUM,
        tags: list[str] | None = None,
        search_queries: list[str] | None = None,
    ) -> ResearchTopic:
        """Add a new research topic to the queue."""
        # Check for duplicates
        for existing in self._queue.values():
            if existing.topic.lower() == topic.lower() and existing.status != ResearchStatus.COMPLETED:
                logger.info(f"Topic already in queue: {topic}")
                return existing

        topic_obj = ResearchTopic(
            topic=topic,
            question=question or f"What is the current state of the art in {topic}?",
            priority=priority,
            tags=tags or [],
            search_queries=search_queries or [topic],
        )
        self._queue[topic_obj.id] = topic_obj
        self._save()
        logger.info(f"Added topic: {topic} (priority={priority.name})")
        return topic_obj

    def get_next(self, max_priority: ResearchPriority | None = None) -> ResearchTopic | None:
        """Get the highest-priority queued topic."""
        candidates = [
            t for t in self._queue.values()
            if t.status in (ResearchStatus.QUEUED, ResearchStatus.FAILED)
        ]
        if max_priority:
            candidates = [t for t in candidates if t.priority.value <= max_priority.value]
        if not candidates:
            return None
        # Sort by priority (highest first), then by maturity (least mature first), then by creation time
        candidates.sort(key=lambda t: (-t.priority.value, t.maturity.value, t.created_at))
        return candidates[0]

    def get_by_status(self, status: ResearchStatus) -> list[ResearchTopic]:
        """Get all topics with a given status."""
        return [t for t in self._queue.values() if t.status == status]

    def get_by_tag(self, tag: str) -> list[ResearchTopic]:
        """Get all topics with a given tag."""
        return [t for t in self._queue.values() if tag in t.tags]

    def get_maturity_report(self) -> dict[str, int]:
        """Get distribution of knowledge maturity levels."""
        report = {}
        for t in self._queue.values():
            key = t.maturity.value
            report[key] = report.get(key, 0) + 1
        return report

    def get_coverage_report(self) -> dict[str, Any]:
        """Get overall knowledge coverage report."""
        total = len(self._queue)
        by_priority = {}
        by_status = {}
        by_maturity = {}
        total_sources = 0
        total_findings = 0

        for t in self._queue.values():
            p = t.priority.name
            by_priority[p] = by_priority.get(p, 0) + 1
            s = t.status.value
            by_status[s] = by_status.get(s, 0) + 1
            m = t.maturity.value
            by_maturity[m] = by_maturity.get(m, 0) + 1
            total_sources += t.source_count
            total_findings += len(t.key_findings)

        return {
            "total_topics": total,
            "by_priority": by_priority,
            "by_status": by_status,
            "by_maturity": by_maturity,
            "total_sources": total_sources,
            "total_findings": total_findings,
            "queue_health": "healthy" if by_status.get("failed", 0) < total * 0.1 else "degraded",
        }

    def update_topic(self, topic_id: str, **kwargs) -> ResearchTopic | None:
        """Update a topic's fields."""
        topic = self._queue.get(topic_id)
        if not topic:
            return None
        for key, value in kwargs.items():
            if hasattr(topic, key):
                setattr(topic, key, value)
        topic.updated_at = datetime.now(timezone.utc).isoformat()
        self._save()
        return topic

    def complete_topic(self, topic_id: str, findings: list[str], vault_path: str):
        """Mark a topic as completed with findings."""
        existing = self._queue.get(topic_id)
        topic = self.update_topic(
            topic_id,
            status=ResearchStatus.COMPLETED,
            maturity=KnowledgeMaturity.DEVELOPING,
            last_researched=datetime.now(timezone.utc).isoformat(),
            research_count=existing.research_count + 1 if existing else 1,
            vault_path=vault_path,
        )
        if topic:
            topic.key_findings.extend(findings)
            self._save()
        return topic

    def remove_topic(self, topic_id: str) -> bool:
        """Remove a topic from the queue."""
        if topic_id in self._queue:
            del self._queue[topic_id]
            self._save()
            return True
        return False

    def list_topics(
        self,
        status: ResearchStatus | None = None,
        priority: ResearchPriority | None = None,
        tag: str | None = None,
        limit: int = 50,
    ) -> list[ResearchTopic]:
        """List topics with optional filtering."""
        results = list(self._queue.values())
        if status:
            results = [t for t in results if t.status == status]
        if priority:
            results = [t for t in results if t.priority == priority]
        if tag:
            results = [t for t in results if tag in t.tags]
        results.sort(key=lambda t: (-t.priority.value, t.created_at))
        return results[:limit]

    def seed_default_topics(self):
        """Seed the queue with default research topics for Helos."""
        defaults = [
            ("AI agent memory systems 2026", "What are the latest advances in AI agent memory architectures?", ResearchPriority.HIGH, ["ai", "memory", "agents"]),
            ("Self-improving autonomous systems", "How do self-improving AI systems work and what are the latest approaches?", ResearchPriority.HIGH, ["ai", "self-improvement", "autonomous"]),
            ("Multi-agent orchestration patterns", "What are the best patterns for orchestrating multiple AI agents?", ResearchPriority.HIGH, ["ai", "multi-agent", "orchestration"]),
            ("Knowledge graph embeddings", "How are knowledge graphs being used in AI systems in 2026?", ResearchPriority.MEDIUM, ["knowledge-graph", "embeddings", "ai"]),
            ("LLM context window optimization", "What are the latest techniques for optimizing LLM context windows?", ResearchPriority.MEDIUM, ["llm", "context", "optimization"]),
            ("Enochian magick modern research", "What is the current academic and practical research on Enochian magick?", ResearchPriority.MEDIUM, ["enochian", "esoteric", "research"]),
            ("Distributed system coherence", "How do modern distributed systems maintain coherence?", ResearchPriority.MEDIUM, ["distributed", "coherence", "systems"]),
            ("Fault tolerance patterns", "What are the latest fault tolerance patterns for AI systems?", ResearchPriority.MEDIUM, ["fault-tolerance", "reliability", "ai"]),
            ("Obsidian knowledge management", "What are best practices for knowledge management in Obsidian?", ResearchPriority.LOW, ["obsidian", "knowledge-management"]),
            ("Second brain methodology", "What is the current state of Tiago Forte's Second Brain methodology?", ResearchPriority.LOW, ["second-brain", "productivity", "knowledge"]),
        ]

        added = 0
        for topic, question, priority, tags in defaults:
            existing = any(
                t.topic.lower() == topic.lower()
                for t in self._queue.values()
            )
            if not existing:
                self.add_topic(topic, question, priority, tags)
                added += 1

        if added:
            logger.info(f"Seeded {added} default research topics")
        return added

    @property
    def size(self) -> int:
        return len(self._queue)

    @property
    def pending_count(self) -> int:
        return sum(1 for t in self._queue.values() if t.status == ResearchStatus.QUEUED)
