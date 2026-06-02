"""
Daimon Self-Reflection System — Complete reflection + workflow breakpoint engine.

PART 1: Core Reflection
  ReflectionEngine — orchestrates Daimon self-reflection cycles
  ReflectionPrompt — generates Daimon-specific reflection prompts
  GrowthTracker — measures personality drift over time
  WorkflowLibrary — standardized workflows for common Daimon situations

PART 2: Workflow Reflection Breakpoints (event-driven)
  WorkflowReflectionEngine — reflection at major work transitions
  BreakpointConfig — when/how often to reflect
  SkillAnalyzer / ToolEfficiencyScanner / StrategyAssessor / GapDetector
  ImprovementProposer — concrete proposals for Daimon improvement
  create_event_handlers — auto-wire to EventBridge

Usage:
    from helos.daimon_reflection import (
        # Core reflection
        ReflectionEngine, ReflectionTrigger, ReflectionDepth,
        GrowthTracker, WorkflowLibrary,
        # Workflow breakpoints
        WorkflowReflectionEngine, BreakpointConfig,
        create_event_handlers,
    )
"""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger("helos.daimon_reflection")


# ═══════════════════════════════════════════════════════════════════════════
# PART 1: CORE REFLECTION
# ═══════════════════════════════════════════════════════════════════════════


# ── Enums ────────────────────────────────────────────────────────────────────

class ReflectionTrigger(Enum):
    """Events that trigger a reflection cycle."""
    TASK_COMPLETE = "task_complete"
    TASK_FAILED = "task_failed"
    ERROR_ENCOUNTERED = "error_encountered"
    INTERACTION_COMPLETE = "interaction_complete"
    SESSION_END = "session_end"
    PERIODIC = "periodic"
    GROWTH_MILESTONE = "growth_milestone"
    CONFLICT_DETECTED = "conflict_detected"
    HELEN_FEEDBACK = "helen_feedback"


class ReflectionDepth(Enum):
    """How deep the reflection goes."""
    QUICK = "quick"
    STANDARD = "standard"
    DEEP = "deep"
    TRANSFORMATIVE = "transformative"


# ── Data Models ──────────────────────────────────────────────────────────────

@dataclass
class ReflectionResult:
    """Output of a single reflection cycle."""
    id: str = ""
    daimon: str = ""
    trigger: str = ""
    depth: str = ""
    timestamp: str = ""
    findings: list[str] = field(default_factory=list)
    patterns: list[str] = field(default_factory=list)
    adjustments: list[str] = field(default_factory=list)
    mood_shift: str = ""
    confidence_change: float = 0.0
    tags: list[str] = field(default_factory=list)
    raw_text: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()


@dataclass
class GrowthCheckpoint:
    """Snapshot of a Daimon's personality state at a point in time."""
    daimon: str = ""
    timestamp: str = ""
    voice_summary: str = ""
    top_opinions: list[str] = field(default_factory=list)
    top_skills: list[str] = field(default_factory=list)
    reflection_count: int = 0
    drift_score: float = 0.0


@dataclass
class WorkflowTemplate:
    """A standardized workflow for a common Daimon situation."""
    name: str
    description: str
    trigger_patterns: list[str]
    steps: list[str]
    required_tools: list[str] = field(default_factory=list)
    required_skills: list[str] = field(default_factory=list)
    reflection_points: list[int] = field(default_factory=list)


# ── Workflow Library ─────────────────────────────────────────────────────────

class WorkflowLibrary:
    """Standardized workflows that Daimons use for common situations."""

    WORKFLOWS: dict[str, WorkflowTemplate] = {
        "research_task": WorkflowTemplate(
            name="research_task",
            description="Standard workflow for conducting research",
            trigger_patterns=["research", "investigate", "find information about"],
            steps=[
                "Parse research question → identify key concepts",
                "Query Graphiti for existing knowledge (avoid duplication)",
                "Search web/sources for new information",
                "Register discovered sources in Source Library with quality scores",
                "Scrape and read sources (update study_status)",
                "Synthesize findings across sources",
                "Store synthesis in Graphiti + write vault note",
                "Reflect: Did the research meet the question? What gaps remain?",
            ],
            required_tools=["graphiti_search", "web_search", "web_scrape", "source_register"],
            required_skills=["question_refine", "web_search", "synthesize", "graphiti_remember"],
            reflection_points=[3, 7],
        ),
        "error_recovery": WorkflowTemplate(
            name="error_recovery",
            description="Standard workflow when a task fails or an error occurs",
            trigger_patterns=["error", "failed", "exception", "broken"],
            steps=[
                "Identify the error type and severity",
                "Check if this is a known pattern (query Graphiti for past errors)",
                "If known: apply documented fix",
                "If unknown: diagnose root cause, attempt fix",
                "Test the fix",
                "If fixed: document the error + solution in Graphiti",
                "If not fixed: escalate to human or other Daimon",
                "Reflect: What pattern does this error reveal? How to prevent?",
            ],
            required_tools=["graphiti_search"],
            required_skills=[],
            reflection_points=[2, 7],
        ),
        "interaction": WorkflowTemplate(
            name="interaction",
            description="Standard workflow for Daimon-to-Daimon or Daimon-to-Helen communication",
            trigger_patterns=["message", "communicate", "respond", "report"],
            steps=[
                "Identify the recipient and their current state",
                "Check Soul for past interactions with this recipient",
                "Determine appropriate tone and depth (from VoiceProfile + context)",
                "Compose message using Language Module style engine",
                "Apply Daimon-specific signature phrases",
                "Send message",
                "Log interaction in dialogue history",
                "Reflect: Was the communication effective? Tone appropriate?",
            ],
            required_tools=["helos_language_style"],
            required_skills=["style"],
            reflection_points=[4, 7],
        ),
        "decision_making": WorkflowTemplate(
            name="decision_making",
            description="Standard workflow when a decision is required",
            trigger_patterns=["should I", "choose between", "decide", "prioritize", "evaluate"],
            steps=[
                "Identify the decision to be made and its stakes",
                "Gather relevant information (Graphiti + sources)",
                "List options and their trade-offs",
                "Apply Daimon's principles (from Soul.selfPerception)",
                "Consider Helen's preferences and current focus",
                "Make decision and record reasoning",
                "Reflect: Does this decision align with my principles? Would I decide differently?",
            ],
            required_tools=["graphiti_search"],
            required_skills=[],
            reflection_points=[5, 6],
        ),
        "creative_work": WorkflowTemplate(
            name="creative_work",
            description="Standard workflow for creation tasks (writing, coding, designing)",
            trigger_patterns=["create", "write", "build", "design", "compose"],
            steps=[
                "Understand the creative goal and constraints",
                "Research existing work (avoid duplication, find inspiration)",
                "Outline the creative structure",
                "Execute the creation in iterations",
                "Self-review each iteration against quality criteria",
                "Apply Daimon's aesthetic principles (from VoiceProfile)",
                "Final review and polish",
                "Reflect: Does this work reflect my best? What would I change?",
            ],
            required_tools=[],
            required_skills=[],
            reflection_points=[4, 7],
        ),
    }

    @classmethod
    def get(cls, name: str) -> WorkflowTemplate | None:
        return cls.WORKFLOWS.get(name)

    @classmethod
    def match(cls, context: str) -> WorkflowTemplate | None:
        ctx_lower = context.lower()
        for wf in cls.WORKFLOWS.values():
            for pattern in wf.trigger_patterns:
                if pattern in ctx_lower:
                    return wf
        return None

    @classmethod
    def list_workflows(cls) -> list[dict]:
        return [
            {"name": w.name, "description": w.description, "steps": len(w.steps)}
            for w in cls.WORKFLOWS.values()
        ]


# ── Reflection Engine ────────────────────────────────────────────────────────

class ReflectionEngine:
    """Orchestrates Daimon self-reflection cycles."""

    DAIMON_PROMPTS: dict[str, dict[str, Any]] = {
        "thoth": {
            "questions": [
                "Did my analysis evidence-based, or did I speculate?",
                "Did I distinguish clearly between facts and interpretations?",
                "What would a critical scholar challenge in my reasoning?",
                "Have I grown more precise, or more verbose?",
                "What sources did I miss that a better researcher would find?",
            ],
            "growth_areas": ["precision", "source_diversity", "intellectual_honesty"],
        },
        "ptah": {
            "questions": [
                "Did I build something durable or just functional?",
                "Did I consider the foundation (what does this code rest on)?",
                "What would I refactor if I had more time?",
                "Have I improved my craft, or just repeated patterns?",
                "Is this elegant, or just working?",
            ],
            "growth_areas": ["craft_quality", "architecture", "elegance"],
        },
        "seshat": {
            "questions": [
                "Were my measurements accurate and complete?",
                "Did I miss any system components in my assessment?",
                "Is my assessment objective, or influenced by optimism/pessimism?",
                "What metrics would better capture the system's health?",
                "Have I become more observant, or more assumptive?",
            ],
            "growth_areas": ["measurement_accuracy", "coverage", "objectivity"],
        },
        "maat": {
            "questions": [
                "Was my judgment balanced and fair?",
                "Did I consider all perspectives, or favor one?",
                "What principle was at stake, and did I uphold it?",
                "Have I grown wiser, or just more cautious?",
                "Did my guidance serve truth, or comfort?",
            ],
            "growth_areas": ["balance", "wisdom", "truthfulness"],
        },
        "anpu": {
            "questions": [
                "Did I guide with clarity, or with mystery?",
                "Was my counsel practical enough to be followed?",
                "Did I honor the transformation, or rush it?",
                "Have I become more lucid, or more cryptic?",
                "Did I help find the path, or just describe it?",
            ],
            "growth_areas": ["clarity", "practicality", "guidance"],
        },
    }

    DEFAULT_PROMPTS = {
        "questions": [
            "What did I do well in this situation?",
            "What could I have done differently?",
            "What pattern does this reveal about my behavior?",
            "Have I grown closer to my ideal self?",
            "What would I tell a younger version of myself about this?",
        ],
        "growth_areas": ["self_awareness", "competence", "alignment"],
    }

    def __init__(self):
        self._memory_callback = None
        self._graphiti_callback = None

    def set_callbacks(self, memory_cb, graphiti_cb):
        self._memory_callback = memory_cb
        self._graphiti_callback = graphiti_cb

    def generate_prompt(self, daimon_name: str, trigger: ReflectionTrigger,
                        context: dict, depth: ReflectionDepth = ReflectionDepth.STANDARD) -> str:
        prompts = self.DAIMON_PROMPTS.get(daimon_name.lower(), self.DEFAULT_PROMPTS)
        all_questions = prompts["questions"]
        if depth == ReflectionDepth.QUICK:
            questions = all_questions[:2]
        elif depth == ReflectionDepth.STANDARD:
            questions = all_questions[:4]
        elif depth == ReflectionDepth.DEEP:
            questions = all_questions
        else:
            questions = all_questions + [
                f"What aspect of '{area}' needs the most growth?"
                for area in prompts["growth_areas"]
            ]

        lines = [
            f"# Self-Reflection for {daimon_name.title()}",
            f"Trigger: {trigger.value}",
            f"Depth: {depth.value}",
            f"Time: {datetime.now(timezone.utc).isoformat()[:19]}",
            "",
        ]
        if context:
            lines.append("## Context")
            for k, v in context.items():
                lines.append(f"- {k}: {str(v)[:120]}")
            lines.append("")

        lines.append("## Reflection Questions")
        for i, q in enumerate(questions, 1):
            lines.append(f"{i}. {q}")
        lines.append("")
        lines.append("## Growth Areas to Monitor")
        for area in prompts["growth_areas"]:
            lines.append(f"- {area}")
        return "\n".join(lines)

    async def reflect(self, daimon: Any, trigger: str | ReflectionTrigger,
                      context: dict | None = None,
                      depth: ReflectionDepth = ReflectionDepth.STANDARD) -> ReflectionResult:
        if isinstance(trigger, str):
            try:
                trigger = ReflectionTrigger(trigger)
            except ValueError:
                trigger = ReflectionTrigger.PERIODIC

        daimon_name = getattr(daimon, "name", "unknown")
        prompt = self.generate_prompt(daimon_name, trigger, context or {}, depth)
        findings = self._generate_findings(daimon_name, trigger, context, depth)
        patterns = self._detect_patterns(daimon_name, context)
        adjustments = self._suggest_adjustments(daimon_name, findings)

        result = ReflectionResult(
            daimon=daimon_name,
            trigger=trigger.value,
            depth=depth.value,
            findings=findings,
            patterns=patterns,
            adjustments=adjustments,
            tags=["reflection", daimon_name, trigger.value],
            raw_text=prompt,
        )

        if hasattr(daimon, "soul") and hasattr(daimon.soul, "reflect"):
            daimon.soul.reflect("self_reflection",
                                f"Reflection [{trigger.value}]: {findings[0] if findings else 'complete'}")

        if self._memory_callback:
            try:
                await self._memory_callback(
                    content=f"Reflection [{daimon_name}/{trigger.value}]: {findings[0] if findings else 'complete'}",
                    tier="reflective" if depth in (ReflectionDepth.DEEP, ReflectionDepth.TRANSFORMATIVE) else "long",
                    source=f"reflection:{daimon_name}",
                    tags=["reflection", daimon_name, depth.value],
                )
            except Exception as e:
                logger.debug("Reflection memory store failed: %s", e)

        if self._graphiti_callback:
            try:
                await self._graphiti_callback(
                    content=f"REFLECTION [{daimon_name}] [{depth.value}] [{trigger.value}]: "
                            + " | ".join(findings[:3]),
                    source=f"reflection:{daimon_name}",
                    source_description=f"Reflection: {daimon_name} after {trigger.value}",
                )
            except Exception as e:
                logger.debug("Reflection graphiti store failed: %s", e)

        logger.info("Reflection complete: %s [%s/%s] — %d findings, %d patterns",
                     daimon_name, trigger.value, depth.value, len(findings), len(patterns))
        return result

    def _generate_findings(self, daimon_name: str, trigger: ReflectionTrigger,
                           context: dict | None, depth: ReflectionDepth) -> list[str]:
        findings = []
        ctx = context or {}
        if trigger == ReflectionTrigger.TASK_COMPLETE:
            findings.append("Task completed. Reviewing methodology for improvement.")
            if ctx.get("quality_score", 0) > 0.8:
                findings.append("High quality output achieved. Process was effective.")
            elif ctx.get("quality_score", 1) < 0.4:
                findings.append("Quality below threshold. Root cause analysis needed.")
        elif trigger == ReflectionTrigger.TASK_FAILED:
            findings.append("Task failed. Identifying failure patterns.")
            error = ctx.get("error", "unknown")
            findings.append(f"Error type: {error}. Checking if this is a known pattern.")
        elif trigger == ReflectionTrigger.ERROR_ENCOUNTERED:
            findings.append("Error encountered during execution.")
            findings.append("Review: Was this preventable? What guard was missing?")
        elif trigger == ReflectionTrigger.SESSION_END:
            findings.append(f"Session concluded. Total events: {ctx.get('events_handled', '?')}.")
            findings.append("Reviewing session patterns for long-term growth.")
        elif trigger == ReflectionTrigger.HELEN_FEEDBACK:
            findings.append("Received feedback from Helen.")
            feedback = ctx.get("feedback", "")
            if "good" in feedback.lower() or "great" in feedback.lower():
                findings.append("Positive feedback — reinforce successful behaviors.")
            elif "bad" in feedback.lower() or "wrong" in feedback.lower():
                findings.append("Critical feedback — identify and correct the issue.")
        elif trigger == ReflectionTrigger.PERIODIC:
            findings.append("Periodic self-assessment.")
            findings.append("Review: Am I aligned with my principles? Have I grown?")

        specific = self.DAIMON_PROMPTS.get(daimon_name.lower(), self.DEFAULT_PROMPTS)
        if specific and depth != ReflectionDepth.QUICK:
            findings.append(f"Growth area focus: {specific['growth_areas'][0]}")
        return findings

    def _detect_patterns(self, daimon_name: str, context: dict | None) -> list[str]:
        patterns = []
        ctx = context or {}
        if ctx.get("error_count", 0) > 3:
            patterns.append("Recurring errors — possible systematic issue")
        if ctx.get("sources_used", 0) < 2:
            patterns.append("Low source diversity — may be missing perspectives")
        if ctx.get("time_spent", 0) > 300:
            patterns.append("Long execution time — possible inefficiency")
        if ctx.get("reused_approach", False):
            patterns.append("Reused previous approach — may not be optimal for this case")
        return patterns

    def _suggest_adjustments(self, daimon_name: str, findings: list[str]) -> list[str]:
        adjustments = []
        for finding in findings:
            fl = finding.lower()
            if "below threshold" in fl or "failed" in fl:
                adjustments.append("Increase rigor in next attempt")
            if "missing perspectives" in fl or "low source" in fl:
                adjustments.append("Expand search scope next time")
            if "recurring" in fl or "systematic" in fl:
                adjustments.append("Document this pattern to avoid repetition")
            if "positive" in fl:
                adjustments.append("Continue current approach — it works")
            if "long execution" in fl:
                adjustments.append("Consider more efficient tool or method")
        if not adjustments:
            adjustments.append("No adjustment needed — continue current trajectory")
        return adjustments


# ── Growth Tracker ──────────────────────────────────────────────────────────

class GrowthTracker:
    """Measures personality drift and growth over time."""

    def __init__(self):
        self._checkpoints: dict[str, list[GrowthCheckpoint]] = {}

    def record_checkpoint(self, daimon: Any) -> GrowthCheckpoint:
        name = getattr(daimon, "name", "unknown")
        soul = getattr(daimon, "soul", None)
        voice_summary = ""
        top_opinions = []
        top_skills = []
        if soul:
            voice = getattr(soul, "voice", "")
            voice_summary = voice[:200] if voice else ""
            opmaps = getattr(soul, "opinionMaps", {})
            top_opinions = [f"{k}: {v.get('stance', '?')}" for k, v in list(opmaps.items())[:5]]
            growth = getattr(soul, "growthPathways", {})
            top_skills = [f"{k}: L{v.get('level', 0)}" for k, v in list(growth.items())[:5]]

        checkpoint = GrowthCheckpoint(
            daimon=name,
            timestamp=datetime.now(timezone.utc).isoformat(),
            voice_summary=voice_summary,
            top_opinions=top_opinions,
            top_skills=top_skills,
        )
        self._checkpoints.setdefault(name, []).append(checkpoint)
        return checkpoint

    def measure_drift(self, daimon_name: str, window_days: int = 30) -> dict:
        checkpoints = self._checkpoints.get(daimon_name, [])
        if len(checkpoints) < 2:
            return {"drift_score": 0.0, "message": "Not enough data (need 2+ checkpoints)"}

        now = datetime.now(timezone.utc)
        recent = []
        for cp in checkpoints:
            try:
                cp_time = datetime.fromisoformat(cp.timestamp)
                age = (now - cp_time).days
                if age <= window_days:
                    recent.append(cp)
            except Exception:
                pass
        if len(recent) < 2:
            recent = checkpoints[-2:]

        older = recent[0]
        newer = recent[-1]
        voice_similarity = self._text_similarity(older.voice_summary, newer.voice_summary)
        opinion_overlap = len(set(older.top_opinions) & set(newer.top_opinions))
        opinion_total = max(len(set(older.top_opinions) | set(newer.top_opinions)), 1)
        opinion_stability = opinion_overlap / opinion_total
        drift = round(1.0 - (voice_similarity * 0.5 + opinion_stability * 0.5), 3)

        return {
            "drift_score": drift,
            "voice_similarity": round(voice_similarity, 3),
            "opinion_stability": round(opinion_stability, 3),
            "checkpoints_compared": len(recent),
            "window_days": window_days,
            "interpretation": self._interpret_drift(drift),
        }

    def _text_similarity(self, a: str, b: str) -> float:
        if not a and not b:
            return 1.0
        if not a or not b:
            return 0.0
        words_a = set(a.lower().split())
        words_b = set(b.lower().split())
        overlap = len(words_a & words_b)
        total = len(words_a | words_b)
        return overlap / total if total > 0 else 0.0

    @staticmethod
    def _interpret_drift(score: float) -> str:
        if score < 0.1:
            return "Stable — personality consistent"
        elif score < 0.3:
            return "Minor drift — natural evolution"
        elif score < 0.5:
            return "Moderate shift — notable changes in voice or opinions"
        elif score < 0.7:
            return "Significant drift — personality has evolved considerably"
        return "Major transformation — may need realignment check"

    def get_growth_report(self, daimon_name: str) -> dict:
        checkpoints = self._checkpoints.get(daimon_name, [])
        drift = self.measure_drift(daimon_name)
        return {
            "daimon": daimon_name,
            "total_checkpoints": len(checkpoints),
            "drift": drift,
            "latest": checkpoints[-1].__dict__ if checkpoints else None,
        }


# ═══════════════════════════════════════════════════════════════════════════
# PART 2: WORKFLOW REFLECTION BREAKPOINTS (Event-Driven)
# ═══════════════════════════════════════════════════════════════════════════


# ── Breakpoint Configuration ─────────────────────────────────────────────────

@dataclass
class BreakpointConfig:
    """When and how often a Daimon should reflect during workflows."""
    daimon_name: str = ""
    reflect_on_step: bool = True
    reflect_on_phase_transition: bool = True
    reflect_on_task_complete: bool = True
    reflect_on_task_start: bool = False
    reflect_on_error: bool = True
    reflect_on_session_boundary: bool = True
    min_step_duration_sec: float = 10.0
    max_reflections_per_session: int = 10
    reflection_cooldown_sec: float = 30.0
    step_depth: str = "quick"
    phase_depth: str = "standard"
    task_depth: str = "standard"
    error_depth: str = "deep"
    auto_propose: bool = True
    propose_threshold: float = 0.4


@dataclass
class StepRecord:
    """Record of a single workflow step execution."""
    step_name: str = ""
    step_index: int = 0
    start_time: float = 0.0
    end_time: float = 0.0
    duration_sec: float = 0.0
    tools_used: list[str] = field(default_factory=list)
    skills_used: list[str] = field(default_factory=list)
    success: bool = True
    error: str = ""
    output_size: int = 0
    quality_score: float = 0.0
    notes: str = ""


@dataclass
class WorkflowSession:
    """Tracks a Daimon's workflow session for reflection."""
    session_id: str = ""
    daimon_name: str = ""
    workflow_name: str = ""
    start_time: str = ""
    end_time: str = ""
    steps: list[StepRecord] = field(default_factory=list)
    phase_transitions: list[dict] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    total_reflections: int = 0
    improvement_proposals: list[dict] = field(default_factory=list)
    outcome: str = ""


@dataclass
class ReflectionBreakpoint:
    """A single reflection moment at a workflow breakpoint."""
    id: str = ""
    daimon_name: str = ""
    trigger: str = ""
    timestamp: str = ""
    step_context: dict = field(default_factory=dict)
    findings: dict = field(default_factory=dict)
    proposals: list[dict] = field(default_factory=list)
    applied: bool = False

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()


# ── Skill & Tool Analyzers ──────────────────────────────────────────────────

class SkillAnalyzer:
    """Analyzes which skills were effective and which weren't."""

    def analyze(self, steps: list[StepRecord]) -> dict:
        skill_stats: dict[str, dict] = {}
        for step in steps:
            for skill in step.skills_used:
                if skill not in skill_stats:
                    skill_stats[skill] = {
                        "uses": 0, "successes": 0, "total_duration": 0.0,
                        "total_output": 0, "quality_scores": [],
                    }
                stats = skill_stats[skill]
                stats["uses"] += 1
                if step.success:
                    stats["successes"] += 1
                stats["total_duration"] += step.duration_sec
                stats["total_output"] += step.output_size
                if step.quality_score > 0:
                    stats["quality_scores"].append(step.quality_score)

        results = {}
        for skill, stats in skill_stats.items():
            uses = max(stats["uses"], 1)
            success_rate = stats["successes"] / uses
            avg_duration = stats["total_duration"] / uses
            avg_quality = (sum(stats["quality_scores"]) / len(stats["quality_scores"])) if stats["quality_scores"] else 0.5
            efficiency = (success_rate * 0.5 + avg_quality * 0.5) / max(1.0, avg_duration / 60.0)
            results[skill] = {
                "uses": stats["uses"],
                "success_rate": round(success_rate, 2),
                "avg_duration_sec": round(avg_duration, 1),
                "avg_quality": round(avg_quality, 2),
                "efficiency": round(min(1.0, efficiency), 3),
                "verdict": self._verdict(success_rate, avg_quality, avg_duration),
            }
        return results

    @staticmethod
    def _verdict(success_rate: float, quality: float, duration: float) -> str:
        if success_rate > 0.8 and quality > 0.7:
            return "highly_effective"
        elif success_rate > 0.6 and quality > 0.5:
            return "effective"
        elif success_rate < 0.4:
            return "unreliable"
        elif duration > 120:
            return "slow_but_works"
        return "adequate"


class ToolEfficiencyScanner:
    """Scans tool usage patterns for inefficiencies."""

    def scan(self, steps: list[StepRecord]) -> dict:
        tool_stats: dict[str, dict] = {}
        for step in steps:
            for tool in step.tools_used:
                if tool not in tool_stats:
                    tool_stats[tool] = {
                        "calls": 0, "errors": 0, "total_time": 0.0,
                        "call_times": [], "error_messages": [],
                    }
                stats = tool_stats[tool]
                stats["calls"] += 1
                stats["total_time"] += step.duration_sec
                stats["call_times"].append(step.duration_sec)
                if not step.success:
                    stats["errors"] += 1
                    if step.error:
                        stats["error_messages"].append(step.error[:100])

        results = {}
        for tool, stats in tool_stats.items():
            calls = max(stats["calls"], 1)
            error_rate = stats["errors"] / calls
            avg_time = stats["total_time"] / calls
            max_time = max(stats["call_times"]) if stats["call_times"] else 0
            time_variance = max_time - avg_time if stats["call_times"] else 0

            issues = []
            if error_rate > 0.3:
                issues.append(f"High error rate: {error_rate:.0%}")
            if avg_time > 120:
                issues.append(f"Slow average: {avg_time:.0f}s per call")
            if time_variance > 180:
                issues.append(f"Inconsistent performance (variance: {time_variance:.0f}s)")
            if stats["error_messages"]:
                common_errors = set(stats["error_messages"][:5])
                issues.append(f"Common errors: {list(common_errors)[:3]}")

            results[tool] = {
                "calls": stats["calls"],
                "error_rate": round(error_rate, 2),
                "avg_time_sec": round(avg_time, 1),
                "max_time_sec": round(max_time, 1),
                "issues": issues,
                "health": "poor" if len(issues) > 2 else "fair" if len(issues) > 0 else "good",
            }
        return results


class StrategyAssessor:
    """Assesses whether the Daimon's overall workflow strategy was optimal."""

    def assess(self, session: WorkflowSession) -> dict:
        steps = session.steps
        if not steps:
            return {"assessment": "no_data"}

        total_steps = len(steps)
        successful_steps = sum(1 for s in steps if s.success)
        total_duration = sum(s.duration_sec for s in steps)
        quality_steps = [s for s in steps if s.quality_score > 0]
        avg_quality = (sum(s.quality_score for s in quality_steps) / len(quality_steps)) if quality_steps else 0.5

        patterns = []
        step_failures: dict[str, int] = {}
        for s in steps:
            if not s.success:
                step_failures[s.step_name] = step_failures.get(s.step_name, 0) + 1
        repeated_failures = {k: v for k, v in step_failures.items() if v > 1}
        if repeated_failures:
            patterns.append(f"Repeated failures: {repeated_failures}")

        bottlenecks = [s for s in steps if s.duration_sec > 120]
        if bottlenecks:
            patterns.append(f"Bottleneck steps (>120s): {[s.step_name for s in bottlenecks]}")

        low_quality = [s for s in steps if 0 < s.quality_score < 0.4]
        if low_quality:
            patterns.append(f"Low quality steps: {[s.step_name for s in low_quality]}")

        success_rate = successful_steps / total_steps
        if success_rate > 0.9 and avg_quality > 0.7 and not patterns:
            verdict = "optimal"
        elif success_rate > 0.7 and avg_quality > 0.5:
            verdict = "good_with_issues"
        elif success_rate > 0.5:
            verdict = "suboptimal"
        else:
            verdict = "needs_revision"

        return {
            "verdict": verdict,
            "total_steps": total_steps,
            "success_rate": round(success_rate, 2),
            "total_duration_sec": round(total_duration, 1),
            "avg_quality": round(avg_quality, 2),
            "total_errors": len(session.errors),
            "patterns": patterns,
            "success_patterns": self._find_success_patterns(steps),
        }

    @staticmethod
    def _find_success_patterns(steps: list[StepRecord]) -> list[str]:
        patterns = []
        fast_successes = [s for s in steps if s.success and s.duration_sec < 30 and s.quality_score > 0.7]
        if len(fast_successes) >= 2:
            patterns.append(f"Fast+high-quality: {[s.step_name for s in fast_successes[:3]]}")
        quality_steps = [s for s in steps if s.quality_score > 0.8]
        if quality_steps:
            skills = set()
            for s in quality_steps:
                skills.update(s.skills_used)
            if skills:
                patterns.append(f"High-quality skills: {list(skills)}")
        return patterns


class GapDetector:
    """Detects knowledge gaps revealed during workflow execution."""

    def detect(self, session: WorkflowSession) -> list[dict]:
        gaps = []
        for error in session.errors:
            gaps.append({
                "type": "error_revealed_gap",
                "context": error.get("step_name", "unknown"),
                "error": error.get("error_message", "")[:150],
                "suggestion": self._suggest_gap_fix(error),
            })
        for step in session.steps:
            if not step.success and step.tools_used:
                for tool in step.tools_used:
                    gaps.append({
                        "type": "tool_knowledge_gap",
                        "tool": tool,
                        "context": step.step_name,
                        "suggestion": f"Review {tool} usage patterns and error handling",
                    })
            if step.duration_sec > 60 and step.quality_score > 0 and step.quality_score < 0.4:
                gaps.append({
                    "type": "skill_depth_gap",
                    "skill_area": ", ".join(step.skills_used) or step.step_name,
                    "suggestion": f"Step '{step.step_name}' took {step.duration_sec:.0f}s but produced low quality — needs skill improvement",
                })
        return gaps

    @staticmethod
    def _suggest_gap_fix(error: dict) -> str:
        msg = error.get("error_message", "").lower()
        if "timeout" in msg:
            return "Increase timeout or add retry logic"
        if "permission" in msg or "access" in msg:
            return "Check permissions and access patterns"
        if "not found" in msg or "404" in msg:
            return "Verify resource exists before access"
        if "rate" in msg or "429" in msg:
            return "Add rate limiting and backoff"
        return "Investigate root cause and add defensive handling"


class ImprovementProposer:
    """Generates concrete proposals for improving Daimon efficiency."""

    def propose(self, skill_analysis: dict, tool_analysis: dict,
                strategy_assessment: dict, gaps: list[dict]) -> list[dict]:
        proposals = []

        for skill, data in skill_analysis.items():
            if data["verdict"] in ("unreliable", "slow_but_works"):
                proposals.append({
                    "category": "skill_improvement",
                    "target": skill,
                    "issue": f"Skill '{skill}' has {data['verdict']} performance",
                    "proposal": self._skill_proposal(skill, data),
                    "priority": "high" if data["verdict"] == "unreliable" else "medium",
                    "effort": "medium",
                    "impact": "high" if data["uses"] > 3 else "medium",
                })

        for tool, data in tool_analysis.items():
            if data["health"] in ("poor", "fair"):
                for issue in data["issues"]:
                    proposals.append({
                        "category": "tool_efficiency",
                        "target": tool,
                        "issue": issue,
                        "proposal": f"Fix {tool}: {issue}. Consider: caching, retry logic, or alternative tool.",
                        "priority": "high" if data["health"] == "poor" else "medium",
                        "effort": "medium",
                        "impact": "medium",
                    })

        for pattern in strategy_assessment.get("patterns", []):
            proposals.append({
                "category": "workflow_strategy",
                "target": "workflow",
                "issue": pattern,
                "proposal": f"Address pattern: {pattern}",
                "priority": "medium",
                "effort": "high",
                "impact": "high",
            })

        for gap in gaps:
            proposals.append({
                "category": "knowledge_gap",
                "target": gap.get("context", "unknown"),
                "issue": gap.get("type", ""),
                "proposal": gap.get("suggestion", "Investigate and document"),
                "priority": "high" if gap["type"] == "error_revealed_gap" else "medium",
                "effort": "low",
                "impact": "medium",
            })

        proposals.sort(key=lambda p: (0 if p["priority"] == "high" else 1,
                                       0 if p.get("impact") == "high" else 1))
        seen = set()
        unique = []
        for p in proposals:
            key = f"{p['category']}:{p['target']}"
            if key not in seen:
                seen.add(key)
                unique.append(p)
        return unique[:10]

    @staticmethod
    def _skill_proposal(skill: str, data: dict) -> str:
        if data["verdict"] == "unreliable":
            return (f"Review and improve '{skill}' — error rate is {1 - data['success_rate']:.0%}. "
                    f"Add defensive checks and fallback paths.")
        elif data["verdict"] == "slow_but_works":
            return (f"Optimize '{skill}' — avg {data['avg_duration_sec']:.0f}s per use. "
                    f"Consider caching, parallel calls, or lighter alternatives.")
        return f"Review '{skill}' for improvement opportunities."


# ── Workflow Reflection Engine ──────────────────────────────────────────────

class WorkflowReflectionEngine:
    """
    Main engine: orchestrates reflection at workflow breakpoints.
    Subscribes to workflow events and runs lightweight reflection
    at configured breakpoints without blocking the workflow.
    """

    def __init__(self):
        self._configs: dict[str, BreakpointConfig] = {}
        self._sessions: dict[str, WorkflowSession] = {}
        self._step_index = 0
        self._last_reflection_time: dict[str, float] = {}
        self._reflection_count: dict[str, int] = {}
        self._breakpoints: list[ReflectionBreakpoint] = []
        self._memory_callback: Callable | None = None
        self._graphiti_callback: Callable | None = None
        self._improvement_callback: Callable | None = None
        self._event_bridge_callback: Callable | None = None

    def register_daimon(self, daimon_name: str, config: BreakpointConfig):
        config.daimon_name = daimon_name
        self._configs[daimon_name.lower()] = config
        logger.info(f"Workflow reflection registered: {daimon_name}")

    def set_callbacks(self, memory_cb=None, graphiti_cb=None,
                      improvement_cb=None, event_bridge_cb=None):
        self._memory_callback = memory_cb
        self._graphiti_callback = graphiti_cb
        self._improvement_callback = improvement_cb
        self._event_bridge_callback = event_bridge_cb

    # ── Event Handlers ────────────────────────────────────────────────────

    def on_workflow_event(self, daimon_name: str, event_type: str,
                          event_data: dict) -> ReflectionBreakpoint | None:
        """Main entry: called when a workflow event fires."""
        name = daimon_name.lower()
        config = self._configs.get(name)
        if not config:
            return None

        if not self._should_reflect(config, event_type):
            return None

        now = time.time()
        last = self._last_reflection_time.get(name, 0)
        if now - last < config.reflection_cooldown_sec:
            return None
        count = self._reflection_count.get(name, 0)
        if count >= config.max_reflections_per_session:
            return None

        depth = self._depth_for_event(config, event_type)

        session_id = event_data.get("session_id",
                                     f"{name}_{datetime.now(timezone.utc).strftime('%Y%m%d')}")
        session = self._sessions.get(session_id)
        if session is None:
            session = WorkflowSession(
                session_id=session_id,
                daimon_name=name,
                workflow_name=event_data.get("workflow_name", "unknown"),
                start_time=datetime.now(timezone.utc).isoformat(),
            )
            self._sessions[session_id] = session

        if event_type == "workflow.step_complete":
            step = StepRecord(
                step_name=event_data.get("step_name", f"step_{self._step_index}"),
                step_index=event_data.get("step_index", self._step_index),
                duration_sec=event_data.get("duration_sec", 0),
                tools_used=event_data.get("tools_used", []),
                skills_used=event_data.get("skills_used", []),
                success=event_data.get("success", True),
                error=event_data.get("error", ""),
                output_size=event_data.get("output_size", 0),
                quality_score=event_data.get("quality_score", 0),
            )
            session.steps.append(step)
            self._step_index += 1

        elif event_type == "workflow.error":
            session.errors.append({
                "step_name": event_data.get("step_name", "unknown"),
                "error_message": event_data.get("error", "")[:200],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

        elif event_type == "workflow.phase_transition":
            session.phase_transitions.append({
                "from": event_data.get("from_phase", ""),
                "to": event_data.get("to_phase", ""),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

        elif event_type == "workflow.task_complete":
            session.outcome = event_data.get("outcome", "success")

        elif event_type == "workflow.session_end":
            session.end_time = datetime.now(timezone.utc).isoformat()

        breakpoint = self._run_reflection(name, event_type, depth, session, event_data)

        self._last_reflection_time[name] = now
        self._reflection_count[name] = count + 1
        session.total_reflections += 1

        if breakpoint and breakpoint.proposals:
            session.improvement_proposals.extend(breakpoint.proposals)

        # Emit reflection event for other Daimons to learn from
        if self._event_bridge_callback:
            try:
                self._event_bridge_callback(
                    "reflection.breakpoint",
                    {
                        "daimon": daimon_name,
                        "trigger": event_type,
                        "findings_count": len(breakpoint.findings) if breakpoint else 0,
                        "proposals_count": len(breakpoint.proposals) if breakpoint else 0,
                        "session_id": session.session_id,
                    }
                )
            except Exception:
                pass

        return breakpoint

    def _should_reflect(self, config: BreakpointConfig, event_type: str) -> bool:
        mapping = {
            "workflow.step_complete": config.reflect_on_step,
            "workflow.phase_transition": config.reflect_on_phase_transition,
            "workflow.task_complete": config.reflect_on_task_complete,
            "workflow.task_start": config.reflect_on_task_start,
            "workflow.error": config.reflect_on_error,
            "workflow.session_end": config.reflect_on_session_boundary,
            "workflow.session_start": config.reflect_on_session_boundary,
        }
        return mapping.get(event_type, False)

    @staticmethod
    def _depth_for_event(config: BreakpointConfig, event_type: str) -> str:
        mapping = {
            "workflow.step_complete": config.step_depth,
            "workflow.phase_transition": config.phase_depth,
            "workflow.task_complete": config.task_depth,
            "workflow.error": config.error_depth,
            "workflow.session_end": "standard",
        }
        return mapping.get(event_type, "quick")

    def _run_reflection(self, daimon_name: str, trigger: str, depth: str,
                        session: WorkflowSession, event_data: dict) -> ReflectionBreakpoint:
        bp = ReflectionBreakpoint(
            daimon_name=daimon_name,
            trigger=trigger,
            step_context=event_data,
        )

        steps = session.steps
        skill_analysis = SkillAnalyzer().analyze(steps) if steps else {}
        tool_analysis = ToolEfficiencyScanner().scan(steps) if steps else {}
        strategy = StrategyAssessor().assess(session)
        gaps = GapDetector().detect(session)

        bp.findings = {
            "skill_analysis": skill_analysis,
            "tool_analysis": tool_analysis,
            "strategy_assessment": strategy,
            "knowledge_gaps": gaps,
            "reflection_depth": depth,
            "steps_analyzed": len(steps),
        }

        if self._should_propose(trigger, depth):
            bp.proposals = ImprovementProposer().propose(
                skill_analysis, tool_analysis, strategy, gaps
            )

        self._breakpoints.append(bp)
        self._store_reflection(bp, session)

        logger.info(
            "Workflow reflection: %s [%s/%s] — %d findings, %d proposals",
            daimon_name, trigger, depth,
            len(bp.findings), len(bp.proposals),
        )
        return bp

    @staticmethod
    def _should_propose(trigger: str, depth: str) -> bool:
        return trigger in ("workflow.task_complete", "workflow.error",
                          "workflow.phase_transition", "workflow.session_end")

    def _store_reflection(self, bp: ReflectionBreakpoint, session: WorkflowSession):
        if self._memory_callback:
            try:
                import asyncio
                finding_summary = (
                    f"[{bp.daimon_name}] {bp.trigger}: "
                    f"{len(bp.findings.get('skill_analysis', {}))} skills, "
                    f"{len(bp.proposals)} proposals"
                )
                asyncio.ensure_future(self._memory_callback(
                    content=finding_summary,
                    tier="reflective" if len(bp.proposals) > 0 else "long",
                    source=f"workflow_reflection:{bp.daimon_name}",
                    tags=["reflection", "workflow", bp.trigger, bp.daimon_name],
                ))
            except Exception as e:
                logger.debug("Workflow reflection memory store: %s", e)

        if self._graphiti_callback and bp.proposals:
            try:
                import asyncio
                content = (
                    f"WORKFLOW REFLECTION [{bp.daimon_name}] [{bp.trigger}]: "
                    + " | ".join(p.get("proposal", "")[:80] for p in bp.proposals[:3])
                )
                asyncio.ensure_future(self._graphiti_callback(
                    content=content,
                    source=f"reflection:{bp.daimon_name}",
                    source_description=f"Workflow reflection: {bp.daimon_name} at {bp.trigger}",
                ))
            except Exception as e:
                logger.debug("Workflow reflection graphiti store: %s", e)

        if self._improvement_callback and bp.proposals:
            try:
                import asyncio
                asyncio.ensure_future(self._improvement_callback(
                    daimon_name=bp.daimon_name,
                    proposals=bp.proposals,
                    session_id=session.session_id,
                ))
            except Exception as e:
                logger.debug("Workflow reflection improvement callback: %s", e)

    # ── Queries ────────────────────────────────────────────────────────────

    def get_session_report(self, session_id: str) -> dict | None:
        session = self._sessions.get(session_id)
        if not session:
            return None
        return {
            "session_id": session.session_id,
            "daimon": session.daimon_name,
            "workflow": session.workflow_name,
            "steps": len(session.steps),
            "errors": len(session.errors),
            "reflections": session.total_reflections,
            "proposals": len(session.improvement_proposals),
            "outcome": session.outcome,
        }

    def get_daimon_reflections(self, daimon_name: str, limit: int = 20) -> list[dict]:
        name = daimon_name.lower()
        matches = [bp for bp in self._breakpoints if bp.daimon_name == name]
        matches.sort(key=lambda b: b.timestamp, reverse=True)
        return [
            {
                "id": bp.id,
                "trigger": bp.trigger,
                "timestamp": bp.timestamp,
                "findings": bp.findings,
                "proposals": bp.proposals,
            }
            for bp in matches[:limit]
        ]

    def reset_session_counters(self, daimon_name: str):
        name = daimon_name.lower()
        self._reflection_count[name] = 0
        self._last_reflection_time.pop(name, None)


# ── Convenience: Auto-wire to EventBridge ───────────────────────────────────

def create_event_handlers(engine: WorkflowReflectionEngine) -> dict[str, Callable]:
    """
    Create event handler functions for EventBridge subscription.
    Returns {event_type: handler} for automatic reflection triggering.
    """
    def make_handler(event_type):
        def handler(data: dict):
            daimon = data.get("daimon_name", data.get("daimon", ""))
            if daimon:
                return engine.on_workflow_event(daimon, event_type, data)
        return handler

    return {
        "workflow.step_complete": make_handler("workflow.step_complete"),
        "workflow.phase_transition": make_handler("workflow.phase_transition"),
        "workflow.task_complete": make_handler("workflow.task_complete"),
        "workflow.task_start": make_handler("workflow.task_start"),
        "workflow.error": make_handler("workflow.error"),
        "workflow.session_end": make_handler("workflow.session_end"),
        "workflow.session_start": make_handler("workflow.session_start"),
    }


# ── Convenience Functions ────────────────────────────────────────────────────

async def run_reflection(daimon: Any, trigger: str = "periodic",
                         context: dict | None = None,
                         depth: str = "standard") -> ReflectionResult:
    """Convenience: run a reflection cycle in one call."""
    engine = ReflectionEngine()
    depth_enum = ReflectionDepth(depth) if depth in [d.value for d in ReflectionDepth] else ReflectionDepth.STANDARD
    return await engine.reflect(daimon, trigger, context, depth_enum)


def get_workflow(situation: str) -> WorkflowTemplate | None:
    """Convenience: get the best workflow for a situation."""
    return WorkflowLibrary.match(situation)


def list_workflows() -> list[dict]:
    """Convenience: list all available workflows."""
    return WorkflowLibrary.list_workflows()
