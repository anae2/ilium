"""
Event Stream Engine — The core nervous system of Helos-Ilium.

Architecture (from Helen's Excalidraw plan):
    Helen's Input → Command → Job → Event → Event Chain → Daimon Duty Fulfillment
                                                         ↓
                                              Conditional Events
                                              Scheduled Events
                                              Event Chaining

Key concepts:
    - Commands: Helen's raw input (what she asks for)
    - Jobs: Structured work units derived from commands
    - Events: The actual processing units that flow through the system
    - Event Chaining: Events can trigger other events in complex chains
    - Conditional Events: Events that fire only when X condition is met
    - Scheduled Events: Events deferred to a specific time
    - Daimon Duty: Events are routed to Daimons based on duty registrations

Event Stream Principles:
    1. Every action originates from a Command (Helen or system)
    2. Commands are decomposed into Jobs (structured work units)
    3. Jobs emit Events (the actual processing units)
    4. Events flow through the stream: created → routed → processed → chained
    5. Events can trigger other events (chaining)
    6. Events can be conditional (fire only when conditions met)
    7. Events can be scheduled (deferred to specific time)
    8. Daimons subscribe to event patterns and fulfill duties
    9. The stream creates coherence: all parts of Helos+Ilium speak the same language

This replaces the fragmented event system with a unified Event Stream
that everything flows through — achieving Illuminant Coherence.

Usage:
    from helos.event_stream import EventStream

    stream = EventStream()
    stream.initialize()

    # Helen issues a command
    cmd = stream.create_command("research", {"query": "Enochian Aethyrs", "depth": "deep"})
    
    # Command is decomposed into jobs
    jobs = stream.decompose_command(cmd)
    
    # Jobs emit events that flow through the stream
    for job in jobs:
        events = stream.emit_job_events(job)
        for event in events:
            stream.route(event)  # routes to appropriate Daimon(s)
    
    # Event chaining: one event triggers another
    stream.chain(source_event, trigger_event, condition="on_complete")
    
    # Schedule events
    stream.schedule(event, at="2026-06-02T03:00:00Z")
    
    # Conditional events
    stream.when(condition=lambda s: s.get_metric("error_rate") > 0.1, then=alert_event)
"""

from __future__ import annotations

import json
import logging
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone, timedelta
from enum import Enum
from typing import Any, Callable, Optional
from pathlib import Path

logger = logging.getLogger("helos.event_stream")


# ── Enums ────────────────────────────────────────────────────────────────────

class EventStatus(Enum):
    CREATED = "created"           # Event created, not yet routed
    ROUTED = "routed"             # Event routed to Daimon(s)
    PROCESSING = "processing"     # Daimon is processing
    COMPLETED = "completed"       # Successfully processed
    FAILED = "failed"             # Processing failed
    CHAINED = "chained"           # Triggered another event
    SCHEDULED = "scheduled"       # Deferred to future time
    CONDITIONAL = "conditional"   # Waiting for condition
    CANCELLED = "cancelled"       # Cancelled before processing


class CommandType(Enum):
    RESEARCH = "research"
    DEVELOPMENT = "development"
    SYSTEM = "system"
    PHILOSOPHY = "philosophy"
    DAIMON_MGMT = "daimon_mgmt"
    MONITORING = "monitoring"
    LANGUAGE = "language"
    CUSTOM = "custom"


class EventType(Enum):
    # Lifecycle events
    COMMAND_CREATED = "command.created"
    JOB_CREATED = "job.created"
    EVENT_CREATED = "event.created"
    EVENT_ROUTED = "event.routed"
    EVENT_PROCESSING = "event.processing"
    EVENT_COMPLETED = "event.completed"
    EVENT_FAILED = "event.failed"
    EVENT_CHAINED = "event.chained"
    EVENT_SCHEDULED = "event.scheduled"
    
    # Daimon duty events
    DUTY_ASSIGNED = "duty.assigned"
    DUTY_FULFILLED = "duty.fulfilled"
    DUTY_FAILED = "duty.failed"
    
    # Processing events
    PROCESSING_STARTED = "processing.started"
    PROCESSING_STEP = "processing.step"
    PROCESSING_PROGRESS = "processing.progress"
    PROCESSING_COMPLETED = "processing.completed"
    
    # Chain events
    CHAIN_TRIGGERED = "chain.triggered"
    CHAIN_BRANCHED = "chain.branched"
    CHAIN_MERGED = "chain.merged"
    
    # Condition events
    CONDITION_MET = "condition.met"
    CONDITION_TIMEOUT = "condition.timeout"
    
    # System events
    SYSTEM_HEALTH_CHECK = "system.health_check"
    SYSTEM_ERROR = "system.error"
    SYSTEM_RECOVERY = "system.recovery"
    
    # Soul events
    SOUL_ENTRY_CREATED = "soul.entry.created"
    SOUL_OPINION_SET = "soul.opinion.set"
    SOUL_SKILL_GROWN = "soul.skill.grown"
    SOUL_CONNECTION_FORMED = "soul.connection.formed"
    
    # Language events
    LANGUAGE_STYLED = "language.styled"
    LANGUAGE_TRANSLATED = "language.translated"
    LANGUAGE_REPORT_GENERATED = "language.report.generated"
    
    # Monitoring events
    METRIC_RECORDED = "metric.recorded"
    PAIN_POINT_DETECTED = "pain_point.detected"
    IMPROVEMENT_IDENTIFIED = "improvement.identified"
    RECOMMENDATION_GENERATED = "recommendation.generated"


# ── Data Structures ─────────────────────────────────────────────────────────

@dataclass
class Event:
    """The fundamental unit of the Event Stream."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    type: str = EventType.EVENT_CREATED.value
    source: str = ""              # Who/what created the event
    target: str = ""              # Intended recipient (Daimon name or "*")
    payload: dict = field(default_factory=dict)
    status: str = EventStatus.CREATED.value
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    parent_id: str = ""           # Parent event (for chaining)
    chain_id: str = ""            # Chain ID (groups related events)
    metadata: dict = field(default_factory=dict)
    
    # Stream position
    stream_position: int = 0      # Global position in the event stream
    
    # Processing
    result: Any = None
    error: str = ""
    duration_ms: float = 0.0
    
    # Scheduling
    scheduled_for: str = ""       # ISO timestamp for scheduled events
    condition: str = ""           # Condition expression for conditional events
    
    def to_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items()}
    
    @classmethod
    def from_dict(cls, d: dict) -> "Event":
        return cls(**{k: v for k, v in d.items() if k in cls.__dataclass_fields__})


@dataclass
class Command:
    """Helen's raw input, decomposed into jobs."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    type: str = CommandType.CUSTOM.value
    source: str = "helen"         # Who issued the command
    payload: dict = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    priority: int = 5             # 1-10, higher = more important
    status: str = "pending"       # pending, decomposing, active, completed, failed
    job_ids: list[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)


@dataclass
class Job:
    """A structured work unit derived from a command."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    command_id: str = ""          # Parent command
    type: str = ""                # Job type (matches Daimon duty pattern)
    daimon: str = ""              # Assigned Daimon
    payload: dict = field(default_factory=dict)
    status: str = "pending"       # pending, assigned, processing, completed, failed
    priority: int = 5
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    event_ids: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)  # Job IDs that must complete first
    timeout_sec: float = 300.0    # Default 5 minute timeout


@dataclass  
class EventChain:
    """A chain of related events."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:12])
    name: str = ""
    event_ids: list[str] = field(default_factory=list)
    status: str = "active"        # active, completed, failed
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# ── Condition Evaluator ─────────────────────────────────────────────────────

class ConditionEvaluator:
    """Evaluates conditions for conditional events."""
    
    def __init__(self):
        self._conditions: dict[str, Callable] = {}
    
    def register(self, name: str, fn: Callable) -> None:
        self._conditions[name] = fn
    
    def evaluate(self, condition: str, context: dict) -> bool:
        """Evaluate a condition string with the given context."""
        if not condition:
            return True
        
        # Built-in conditions
        if condition == "on_complete":
            return context.get("status") == "completed"
        if condition == "on_error":
            return context.get("status") == "failed"
        if condition == "on_success":
            return context.get("result") is not None and not context.get("error")
        
        # Metric-based conditions
        if condition.startswith("metric:"):
            parts = condition.split(":")
            if len(parts) >= 3:
                metric_name = parts[1]
                operator = parts[2]
                threshold = float(parts[3]) if len(parts) > 3 else 0
                value = context.get("metrics", {}).get(metric_name, 0)
                if operator == "gt": return value > threshold
                if operator == "lt": return value < threshold
                if operator == "gte": return value >= threshold
                if operator == "lte": return value <= threshold
                if operator == "eq": return value == threshold
        
        # Custom conditions
        if condition in self._conditions:
            try:
                return self._conditions[condition](context)
            except Exception as e:
                logger.warning(f"Condition eval error: {e}")
                return False
        
        logger.warning(f"Unknown condition: {condition}")
        return False


# ── Event Scheduler ─────────────────────────────────────────────────────────

class EventScheduler:
    """Schedules events for future execution."""
    
    def __init__(self):
        self._scheduled: list[tuple[str, Event]] = []  # (scheduled_time, event)
    
    def schedule(self, event: Event, at: str) -> None:
        """Schedule an event for a specific ISO timestamp."""
        event.scheduled_for = at
        event.status = EventStatus.SCHEDULED.value
        self._scheduled.append((at, event))
        self._scheduled.sort(key=lambda x: x[0])
        logger.info(f"Scheduled event [{event.id}] for {at}")
    
    def schedule_relative(self, event: Event, delay_sec: float) -> None:
        """Schedule an event for a relative delay in seconds."""
        at = (datetime.now(timezone.utc) + timedelta(seconds=delay_sec)).isoformat()
        self.schedule(event, at)
    
    def get_due_events(self) -> list[Event]:
        """Get all events that are due for processing."""
        now = datetime.now(timezone.utc).isoformat()
        due = []
        remaining = []
        for scheduled_time, event in self._scheduled:
            if scheduled_time <= now:
                due.append(event)
            else:
                remaining.append((scheduled_time, event))
        self._scheduled = remaining
        return due
    
    def cancel(self, event_id: str) -> bool:
        """Cancel a scheduled event."""
        original_len = len(self._scheduled)
        self._scheduled = [(t, e) for t, e in self._scheduled if e.id != event_id]
        return len(self._scheduled) < original_len


# ── Command Decomposer ──────────────────────────────────────────────────────

class CommandDecomposer:
    """Decomposes commands into jobs based on command type."""
    
    # Command type → job type mappings
    JOB_MAP = {
        CommandType.RESEARCH.value: [
            {"type": "research.question_refinement", "daimon": "thoth"},
            {"type": "research.gather", "daimon": "thoth"},
            {"type": "research.synthesize", "daimon": "thoth"},
            {"type": "research.ingest", "daimon": "thoth"},
            {"type": "research.archive", "daimon": "thoth"},
        ],
        CommandType.DEVELOPMENT.value: [
            {"type": "development.plan", "daimon": "ptah"},
            {"type": "development.code", "daimon": "ptah"},
            {"type": "development.test", "daimon": "ptah"},
            {"type": "development.review", "daimon": "ptah"},
        ],
        CommandType.SYSTEM.value: [
            {"type": "system.health_check", "daimon": "seshat"},
            {"type": "system.memory_check", "daimon": "seshat"},
            {"type": "system.provider_check", "daimon": "seshat"},
        ],
        CommandType.PHILOSOPHY.value: [
            {"type": "philosophy.coherence_check", "daimon": "maat"},
            {"type": "philosophy.harmony_check", "daimon": "maat"},
            {"type": "philosophy.audit", "daimon": "maat"},
        ],
        CommandType.DAIMON_MGMT.value: [
            {"type": "daimon_mgmt.recommend", "daimon": "anpu"},
            {"type": "daimon_mgmt.maintenance", "daimon": "anpu"},
        ],
    }
    
    def decompose(self, command: Command) -> list[Job]:
        """Decompose a command into a list of jobs."""
        jobs = []
        job_templates = self.JOB_MAP.get(command.type, [
            {"type": f"custom.{command.type}", "daimon": "ptah"}
        ])
        
        for i, template in enumerate(job_templates):
            job = Job(
                command_id=command.id,
                type=template["type"],
                daimon=template["daimon"],
                payload={**command.payload, "step": i, "total_steps": len(job_templates)},
                priority=command.priority,
                dependencies=[jobs[-1].id] if jobs else [],  # Chain by default
            )
            jobs.append(job)
        
        return jobs


# ── Event Stream (Core Engine) ──────────────────────────────────────────────

class EventStream:
    """
    The central Event Stream engine — the nervous system of Helos-Ilium.
    
    Every action flows through this stream:
        Command → Jobs → Events → Chain → Daimon Duty Fulfillment
    
    Achieves Illuminant Coherence by making everything speak the same language.
    """
    
    def __init__(self):
        self._global_position = 0
        self._events: dict[str, Event] = {}
        self._commands: dict[str, Command] = {}
        self._jobs: dict[str, Job] = {}
        self._chains: dict[str, EventChain] = {}
        
        # Sub-engines
        self.decomposer = CommandDecomposer()
        self.scheduler = EventScheduler()
        self.conditions = ConditionEvaluator()
        
        # Subscribers: event_type → [callbacks]
        self._subscribers: dict[str, list[Callable]] = defaultdict(list)
        
        # Event history (sliding window)
        self._history: deque[Event] = deque(maxlen=10000)
        
        # Metrics
        self._metrics: dict[str, Any] = {
            "total_events": 0,
            "total_commands": 0,
            "total_jobs": 0,
            "total_chains": 0,
            "events_per_second": 0.0,
            "average_processing_ms": 0.0,
            "error_rate": 0.0,
        }
        
        self._initialized = False
    
    def initialize(self) -> None:
        """Initialize the Event Stream engine."""
        # Register built-in condition evaluators
        self.conditions.register("system_healthy", lambda ctx: ctx.get("health_score", 0) >= 0.7)
        self.conditions.register("high_error_rate", lambda ctx: ctx.get("error_rate", 0) > 0.1)
        self.conditions.register("memory_saturated", lambda ctx: ctx.get("memory_utilization", 0) > 0.8)
        self._initialized = True
        logger.info("Event Stream initialized")
    
    # ── Command Processing ────────────────────────────────────────────────
    
    def create_command(self, cmd_type: str, payload: dict,
                       source: str = "helen", priority: int = 5) -> Command:
        """Create a new command and emit the command.created event."""
        cmd = Command(
            type=cmd_type,
            source=source,
            payload=payload,
            priority=priority,
        )
        self._commands[cmd.id] = cmd
        self._metrics["total_commands"] += 1
        
        # Emit command.created event
        event = self._create_event(
            type=EventType.COMMAND_CREATED.value,
            source=source,
            target="*",
            payload={"command_id": cmd.id, "command_type": cmd_type, "priority": priority},
            parent_id="",
        )
        self._process_event(event)
        
        logger.info(f"Command created: [{cmd.id}] {cmd_type} (priority={priority})")
        return cmd
    
    def decompose_command(self, command: Command) -> list[Job]:
        """Decompose a command into jobs and emit events."""
        jobs = self.decomposer.decompose(command)
        command.status = "decomposing"
        
        for job in jobs:
            self._jobs[job.id] = job
            command.job_ids.append(job.id)
            self._metrics["total_jobs"] += 1
            
            # Emit job.created event
            event = self._create_event(
                type=EventType.JOB_CREATED.value,
                source="event_stream",
                target=job.daimon,
                payload={
                    "job_id": job.id,
                    "job_type": job.type,
                    "command_id": command.id,
                    "daimon": job.daimon,
                },
            )
            self._process_event(event)
        
        command.status = "active"
        logger.info(f"Command [{command.id}] decomposed into {len(jobs)} jobs")
        return jobs
    
    # ── Event Creation & Processing ────────────────────────────────────────
    
    def _create_event(self, type: str, source: str = "", target: str = "",
                       payload: dict | None = None, parent_id: str = "",
                       chain_id: str = "", metadata: dict | None = None) -> Event:
        """Create a new event and assign it a stream position."""
        self._global_position += 1
        event = Event(
            type=type,
            source=source,
            target=target,
            payload=payload or {},
            parent_id=parent_id,
            chain_id=chain_id,
            stream_position=self._global_position,
            metadata=metadata or {},
        )
        self._events[event.id] = event
        self._metrics["total_events"] += 1
        return event
    
    def _process_event(self, event: Event) -> None:
        """Process a single event through the stream."""
        event.status = EventStatus.ROUTED.value
        self._history.append(event)
        
        # Notify subscribers
        for callback in self._subscribers.get(event.type, []):
            try:
                callback(event)
            except Exception as e:
                logger.warning(f"Subscriber error for {event.type}: {e}")
        
        # Also notify wildcards
        for callback in self._subscribers.get("*", []):
            try:
                callback(event)
            except Exception as e:
                logger.warning(f"Wildcard subscriber error: {e}")
    
    def emit(self, event_type: str, source: str, target: str = "*",
              payload: dict | None = None, parent_id: str = "",
              chain_id: str = "") -> Event:
        """Emit an event into the stream."""
        event = self._create_event(
            type=event_type,
            source=source,
            target=target,
            payload=payload,
            parent_id=parent_id,
            chain_id=chain_id,
        )
        self._process_event(event)
        return event
    
    def subscribe(self, event_type: str, callback: Callable) -> None:
        """Subscribe to events of a specific type. Use "*" for all events."""
        self._subscribers[event_type].append(callback)
    
    def unsubscribe(self, event_type: str, callback: Callable) -> None:
        """Unsubscribe from events."""
        if event_type in self._subscribers:
            self._subscribers[event_type] = [
                c for c in self._subscribers[event_type] if c != callback
            ]
    
    # ── Event Chaining ────────────────────────────────────────────────────
    
    def chain(self, source_event: Event, trigger_event: Event,
              condition: str = "on_complete") -> EventChain:
        """Chain two events: when source completes, trigger fires."""
        chain = EventChain(
            name=f"chain:{source_event.id}:{trigger_event.id}",
            event_ids=[source_event.id, trigger_event.id],
        )
        self._chains[chain.id] = chain
        self._metrics["total_chains"] += 1
        
        # Set up the chain trigger
        source_event.metadata["chain_id"] = chain.id
        source_event.metadata["chain_trigger"] = trigger_event.id
        source_event.metadata["chain_condition"] = condition
        
        trigger_event.parent_id = source_event.id
        trigger_event.chain_id = chain.id
        trigger_event.condition = condition
        
        # Subscribe to source event completion
        self.subscribe(source_event.type.replace(".", ".completed"), lambda evt: self._handle_chain(evt, chain))
        
        return chain
    
    def _handle_chain(self, event: Event, chain: EventChain) -> None:
        """Handle chain triggering."""
        trigger_id = event.metadata.get("chain_trigger")
        if not trigger_id:
            return
        
        trigger_event = self._events.get(trigger_id)
        if not trigger_event:
            return
        
        # Check condition
        condition = event.metadata.get("chain_condition", "on_complete")
        if self.conditions.evaluate(condition, {"status": event.status, "result": event.result}):
            # Fire the trigger event
            trigger_event.status = EventStatus.CREATED.value
            self._process_event(trigger_event)
            chain.status = "active"
            
            # Emit chain triggered event
            self.emit(
                EventType.CHAIN_TRIGGERED.value,
                source="event_stream",
                target=trigger_event.target,
                payload={"chain_id": chain.id, "trigger_event_id": trigger_event.id},
                chain_id=chain.id,
            )
    
    # ── Event Scheduling ──────────────────────────────────────────────────
    
    def schedule_event(self, event: Event, at: str) -> None:
        """Schedule an event for future execution."""
        self.scheduler.schedule(event, at)
        self.emit(
            type=EventType.EVENT_SCHEDULED.value,
            source="event_stream",
            target=event.target,
            payload={"event_id": event.id, "scheduled_for": at},
        )
    
    def process_scheduled(self) -> list[Event]:
        """Process all due scheduled events."""
        due = self.scheduler.get_due_events()
        for event in due:
            event.status = EventStatus.CREATED.value
            event.scheduled_for = ""
            self._process_event(event)
        return due
    
    # ── Conditional Events ────────────────────────────────────────────────
    
    def when(self, condition: str, then_event: Event,
             check_interval_sec: float = 60.0) -> str:
        """Register a conditional event that fires when condition is met."""
        condition_id = str(uuid.uuid4())[:8]
        then_event.status = EventStatus.CONDITIONAL.value
        then_event.condition = condition
        self._events[then_event.id] = then_event
        
        # Store for periodic checking
        if not hasattr(self, '_conditional_events'):
            self._conditional_events: dict[str, Event] = {}
        self._conditional_events[condition_id] = then_event
        
        logger.info(f"Conditional event registered: {condition_id} (condition: {condition})")
        return condition_id
    
    def check_conditions(self) -> list[Event]:
        """Check all conditional events and fire those whose conditions are met."""
        fired = []
        if not hasattr(self, '_conditional_events'):
            return fired
        
        to_remove = []
        for cid, event in self._conditional_events.items():
            # Build context from current metrics
            context = {
                "metrics": self._metrics,
                "health_score": self._metrics.get("health_score", 0.5),
                "error_rate": self._metrics.get("error_rate", 0),
                "memory_utilization": self._metrics.get("memory_utilization", 0),
            }
            if self.conditions.evaluate(event.condition, context):
                event.status = EventStatus.CREATED.value
                event.condition = ""
                self._process_event(event)
                fired.append(event)
                to_remove.append(cid)
        
        for cid in to_remove:
            del self._conditional_events[cid]
        
        return fired
    
    # ── Stream Processing ─────────────────────────────────────────────────
    
    def tick(self) -> dict:
        """
        Process one tick of the event stream.
        Should be called periodically (e.g., by the scheduler).
        
        Returns a summary of what was processed.
        """
        summary = {"scheduled": 0, "conditional": 0, "errors": 0}
        
        # Process scheduled events
        try:
            scheduled = self.process_scheduled()
            summary["scheduled"] = len(scheduled)
        except Exception as e:
            logger.error(f"Scheduled processing error: {e}")
            summary["errors"] += 1
        
        # Check conditional events
        try:
            conditional = self.check_conditions()
            summary["conditional"] = len(conditional)
        except Exception as e:
            logger.error(f"Conditional check error: {e}")
            summary["errors"] += 1
        
        return summary
    
    def get_stream_health(self) -> dict:
        """Get the health of the event stream itself."""
        total = self._metrics["total_events"]
        errors = sum(1 for e in self._history if e.status == EventStatus.FAILED.value)
        
        return {
            "total_events": total,
            "total_commands": self._metrics["total_commands"],
            "total_jobs": self._metrics["total_jobs"],
            "total_chains": self._metrics["total_chains"],
            "error_rate": errors / max(1, total),
            "history_size": len(self._history),
            "active_chains": sum(1 for c in self._chains.values() if c.status == "active"),
            "scheduled_events": len(self.scheduler._scheduled) if self.scheduler._scheduled else 0,
            "stream_position": self._global_position,
        }
    
    def get_recent_events(self, n: int = 50, event_type: str | None = None) -> list[dict]:
        """Get recent events from the stream."""
        events = list(self._history)[-n:]
        if event_type:
            events = [e for e in events if e.type == event_type]
        return [e.to_dict() for e in events]


# ── Module-level singleton ──────────────────────────────────────────────────

_stream: EventStream | None = None


def get_event_stream() -> EventStream:
    global _stream
    if _stream is None:
        _stream = EventStream()
    return _stream
