"""
Monitoring Module — Helos self-awareness system.

Continuously observes Ilium processing, identifies pain-points, bottlenecks,
and improvement opportunities. Feeds into Recommendation Algorithm Module.

Metrics tracked:
  - Event processing latency (per event type, per Daimon)
  - Memory tier utilization and hit rates
  - Graphiti query performance
  - Agent dispatch success/failure rates
  - Research pipeline phase durations
  - Vault sync latency
  - Circuit breaker state changes
  - Error rates and patterns
  - Resource utilization (where available)

Pain-point detection:
  - Repeated errors in same component
  - Latency spikes above threshold
  - Memory tier saturation
  - Graphiti unavailability patterns
  - Agent dispatch failures
  - Pipeline phase timeouts

Improvement identification:
  - Correlates pain-points with known solutions
  - Scores impact (frequency × severity × user-facing)
  - Generates recommended pathways (concrete steps)
  - Feeds into Recommended Projects and Recommended Research

Usage:
    from helos.monitoring import MonitoringModule

    mon = MonitoringModule()
    mon.record_event("research.query", duration_ms=120, daimon="thoth", success=True)
    report = mon.generate_report()
    pain_points = mon.identify_pain_points()
    improvements = mon.identify_improvements()
"""

from __future__ import annotations

import json
import logging
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Optional

logger = logging.getLogger("helos.monitoring")

# ── Data Structures ────────────────────────────────────────────────────────

class Severity(Enum):
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class MetricSnapshot:
    """A single metric data point."""
    name: str
    value: float
    unit: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    labels: dict[str, str] = field(default_factory=dict)


@dataclass
class PainPoint:
    """An identified problem in the system."""
    id: str
    component: str
    description: str
    severity: Severity
    frequency: int  # how many times observed
    first_seen: str
    last_seen: str
    context: dict[str, Any] = field(default_factory=dict)

    @property
    def impact_score(self) -> float:
        """Higher = more impactful to fix."""
        severity_weight = {
            Severity.INFO: 0.1, Severity.LOW: 0.3,
            Severity.MEDIUM: 0.6, Severity.HIGH: 0.85, Severity.CRITICAL: 1.0,
        }
        return self.frequency * severity_weight.get(self.severity, 0.5)


@dataclass
class ImprovementOpportunity:
    """An identified improvement with recommended pathway."""
    id: str
    title: str
    description: str
    pain_points_addressed: list[str]  # PainPoint IDs
    impact_score: float
    effort_estimate: str  # "low", "medium", "high"
    recommended_pathway: list[str]  # concrete steps
    category: str  # "performance", "reliability", "ux", "architecture", "new_feature"
    related_modules: list[str] = field(default_factory=list)


@dataclass
class MonitoringReport:
    """Full monitoring snapshot."""
    generated_at: str
    period_start: str
    period_end: str
    metrics_summary: dict[str, dict[str, float]]  # metric_name → {min, max, avg, count}
    pain_points: list[PainPoint]
    improvements: list[ImprovementOpportunity]
    system_health: str  # "healthy", "degraded", "critical"
    health_score: float  # 0.0 - 1.0


# ── Metric Store ────────────────────────────────────────────────────────────

class MetricStore:
    """Time-series metric storage with sliding windows."""

    def __init__(self, window_size: int = 10000):
        self._metrics: dict[str, deque[MetricSnapshot]] = defaultdict(
            lambda: deque(maxlen=window_size)
        )
        self._window_size = window_size

    def record(self, name: str, value: float, unit: str = "count",
               labels: dict[str, str] | None = None) -> None:
        self._metrics[name].append(MetricSnapshot(
            name=name, value=value, unit=unit, labels=labels or {}
        ))

    def get(self, name: str, last_n: int = 100) -> list[MetricSnapshot]:
        return list(self._metrics.get(name, []))[-last_n:]

    def summary(self, name: str) -> dict[str, float]:
        values = [m.value for m in self._metrics.get(name, [])]
        if not values:
            return {"count": 0}
        return {
            "count": len(values),
            "min": min(values),
            "max": max(values),
            "avg": sum(values) / len(values),
            "last": values[-1],
        }

    def all_names(self) -> list[str]:
        return list(self._metrics.keys())

    def clear(self) -> None:
        self._metrics.clear()


# ── Pain Point Detector ────────────────────────────────────────────────────

class PainPointDetector:
    """Analyzes metrics to identify pain-points."""

    # Thresholds for automatic detection
    THRESHOLDS = {
        "event_latency_ms": {"warning": 500, "critical": 2000},
        "error_rate": {"warning": 0.05, "critical": 0.15},
        "memory_utilization": {"warning": 0.8, "critical": 0.95},
        "graphiti_latency_ms": {"warning": 1000, "critical": 5000},
        "circuit_breaker_trips": {"warning": 3, "critical": 10},
    }

    def __init__(self):
        self._pain_points: dict[str, PainPoint] = {}
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"pp-{self._counter:04d}"

    def analyze(self, metrics: MetricStore) -> list[PainPoint]:
        """Run all detection heuristics against current metrics."""
        new_findings: list[PainPoint] = []

        # Check event latency
        for metric_name in ["event_latency_ms", "graphiti_latency_ms"]:
            summary = metrics.summary(metric_name)
            if summary.get("count", 0) > 0:
                threshold = self.THRESHOLDS.get(metric_name, {})
                avg = summary.get("avg", 0)
                max_val = summary.get("max", 0)

                if max_val > threshold.get("critical", float("inf")):
                    pp = self._create_or_update_pain_point(
                        f"latency_{metric_name}", "performance",
                        f"{metric_name} exceeded critical threshold: max={max_val:.0f}ms, avg={avg:.0f}ms",
                        Severity.HIGH if avg < threshold["critical"] else Severity.CRITICAL,
                        {"max_ms": max_val, "avg_ms": avg}
                    )
                    new_findings.append(pp)

        # Check error rates
        error_summary = metrics.summary("error_count")
        total_summary = metrics.summary("event_count")
        if error_summary.get("count", 0) > 0 and total_summary.get("count", 0) > 0:
            total_errors = sum(m.value for m in metrics.get("error_count", 100))
            total_events = sum(m.value for m in metrics.get("event_count", 100))
            if total_events > 0:
                error_rate = total_errors / total_events
                if error_rate > self.THRESHOLDS["error_rate"]["warning"]:
                    severity = (Severity.CRITICAL if error_rate > self.THRESHOLDS["error_rate"]["critical"]
                                else Severity.HIGH)
                    pp = self._create_or_update_pain_point(
                        "high_error_rate", "reliability",
                        f"Error rate {error_rate:.1%} exceeds threshold",
                        severity,
                        {"error_rate": error_rate, "total_errors": total_errors}
                    )
                    new_findings.append(pp)

        # Check circuit breaker trips
        cb_summary = metrics.summary("circuit_breaker_trips")
        if cb_summary.get("count", 0) > 0:
            total_trips = sum(m.value for m in metrics.get("circuit_breaker_trips", 100))
            if total_trips > self.THRESHOLDS["circuit_breaker_trips"]["warning"]:
                pp = self._create_or_update_pain_point(
                    "circuit_breaker_frequent", "reliability",
                    f"Circuit breaker tripped {total_trips} times — upstream service unstable",
                    Severity.HIGH,
                    {"total_trips": total_trips}
                )
                new_findings.append(pp)

        # Check memory tier saturation
        for tier in ["working", "short_term"]:
            util = metrics.summary(f"memory_{tier}_utilization")
            if util.get("last", 0) > self.THRESHOLDS["memory_utilization"]["warning"]:
                pp = self._create_or_update_pain_point(
                    f"memory_{tier}_saturated", "performance",
                    f"Memory tier '{tier}' utilization at {util['last']:.0%}",
                    Severity.MEDIUM,
                    {"utilization": util["last"]}
                )
                new_findings.append(pp)

        return new_findings

    def _create_or_update_pain_point(self, pid: str, component: str,
                                      description: str, severity: Severity,
                                      context: dict) -> PainPoint:
        now = datetime.now(timezone.utc).isoformat()
        if pid in self._pain_points:
            existing = self._pain_points[pid]
            existing.frequency += 1
            existing.last_seen = now
            existing.context.update(context)
            # Escalate severity if recurring
            if existing.frequency > 10 and existing.severity == Severity.LOW:
                existing.severity = Severity.MEDIUM
            if existing.frequency > 50 and existing.severity == Severity.MEDIUM:
                existing.severity = Severity.HIGH
            return existing
        else:
            pp = PainPoint(
                id=pid, component=component, description=description,
                severity=severity, frequency=1,
                first_seen=now, last_seen=now, context=context
            )
            self._pain_points[pid] = pp
            return pp

    def get_all(self) -> list[PainPoint]:
        return sorted(self._pain_points.values(), key=lambda p: -p.impact_score)

    def get_by_severity(self, min_severity: Severity) -> list[PainPoint]:
        order = {Severity.CRITICAL: 0, Severity.HIGH: 1, Severity.MEDIUM: 2, Severity.LOW: 3}
        min_order = order.get(min_severity, 3)
        return [p for p in self._pain_points.values() if order.get(p.severity, 4) <= min_order]


# ── Improvement Identifier ─────────────────────────────────────────────────

class ImprovementIdentifier:
    """Maps pain-points to improvement opportunities with recommended pathways."""

    # Known solution patterns: pain_point_id → improvement
    SOLUTION_CATALOG: dict[str, dict[str, Any]] = {
        "latency_event_latency_ms": {
            "title": "Optimize Event Processing Pipeline",
            "description": "Event latency is above acceptable thresholds. Pipeline phases need optimization.",
            "effort": "medium",
            "category": "performance",
            "pathway": [
                "Profile each pipeline phase to identify the slowest step",
                "Add parallel execution for independent phases (scrape + search)",
                "Implement result caching for repeated queries",
                "Add circuit breaker with fallback for external service calls",
                "Set per-phase timeouts to prevent cascade delays",
            ],
            "modules": ["research/pipeline.py", "memory/circuit_breaker.py"],
        },
        "latency_graphiti_latency_ms": {
            "title": "Improve Graphiti Query Performance",
            "description": "Graphiti knowledge graph queries are slow. Index optimization needed.",
            "effort": "medium",
            "category": "performance",
            "pathway": [
                "Add query result caching with TTL",
                "Implement pagination for large result sets",
                "Profile Graphiti search to identify slow query patterns",
                "Consider adding a read replica for Graphiti",
                "Add BM25 index tuning for common query patterns",
            ],
            "modules": ["knowledge/graphiti_client.py"],
        },
        "high_error_rate": {
            "title": "Reduce System Error Rate",
            "description": "Error rate exceeds acceptable threshold. Root cause analysis needed.",
            "effort": "high",
            "category": "reliability",
            "pathway": [
                "Analyze error logs to identify most common failure modes",
                "Add retry logic with exponential backoff for transient failures",
                "Improve input validation at API boundaries",
                "Add health checks for all external dependencies",
                "Implement graceful degradation for non-critical failures",
            ],
            "modules": ["hermes_plugin.py", "knowledge/graphiti_client.py"],
        },
        "circuit_breaker_frequent": {
            "title": "Stabilize Upstream Service Connections",
            "description": "Circuit breakers are tripping frequently, indicating upstream instability.",
            "effort": "medium",
            "category": "reliability",
            "pathway": [
                "Review circuit breaker thresholds — may be too sensitive",
                "Add health check endpoint for upstream services",
                "Implement fallback responses when services are unavailable",
                "Add connection pooling for HTTP clients",
                "Consider adding a local cache layer to reduce upstream dependency",
            ],
            "modules": ["memory/circuit_breaker.py", "knowledge/graphiti_client.py"],
        },
        "memory_working_saturated": {
            "title": "Optimize Working Memory Capacity",
            "description": "Working memory is reaching capacity. Eviction policy or capacity increase needed.",
            "effort": "low",
            "category": "performance",
            "pathway": [
                "Increase working memory capacity from 200 to 500 entries",
                "Implement smarter eviction (LRU instead of FIFO)",
                "Add automatic consolidation when utilization exceeds 80%",
                "Move stale entries to short-term tier proactively",
            ],
            "modules": ["memory/module.py"],
        },
        "memory_short_term_saturated": {
            "title": "Optimize Short-Term Memory Window",
            "description": "Short-term memory window is saturated. Window size or promotion policy needs adjustment.",
            "effort": "low",
            "category": "performance",
            "pathway": [
                "Increase short-term window from 100 to 200 entries",
                "Implement importance-based retention (keep high-value entries longer)",
                "Add automatic promotion to long-term for significant events",
                "Compress older entries instead of evicting",
            ],
            "modules": ["memory/module.py"],
        },
    }

    def identify(self, pain_points: list[PainPoint]) -> list[ImprovementOpportunity]:
        """Generate improvement opportunities from pain-points."""
        improvements: list[ImprovementOpportunity] = []
        seen_titles: set[str] = set()

        for pp in pain_points:
            solution = self.SOLUTION_CATALOG.get(pp.id)
            if not solution:
                # Generate generic improvement for unknown pain-points
                solution = self._generic_solution(pp)

            if solution["title"] in seen_titles:
                # Merge with existing
                existing = next(i for i in improvements if i.title == solution["title"])
                existing.pain_points_addressed.append(pp.id)
                existing.impact_score += pp.impact_score
                continue

            seen_titles.add(solution["title"])
            improvements.append(ImprovementOpportunity(
                id=f"imp-{len(improvements)+1:04d}",
                title=solution["title"],
                description=solution["description"],
                pain_points_addressed=[pp.id],
                impact_score=pp.impact_score,
                effort_estimate=solution.get("effort", "medium"),
                recommended_pathway=solution.get("pathway", []),
                category=solution.get("category", "architecture"),
                related_modules=solution.get("modules", []),
            ))

        # Sort by impact score (highest first)
        improvements.sort(key=lambda i: -i.impact_score)
        return improvements

    def _generic_solution(self, pp: PainPoint) -> dict[str, Any]:
        """Generate a generic improvement for an unknown pain-point."""
        return {
            "title": f"Address {pp.component} issue: {pp.id}",
            "description": pp.description,
            "effort": "medium",
            "category": "architecture",
            "pathway": [
                f"Investigate root cause of: {pp.description}",
                "Check logs and metrics for patterns",
                "Implement targeted fix based on findings",
                "Add monitoring to prevent recurrence",
            ],
            "modules": [],
        }


# ── Monitoring Module (Orchestrator) ───────────────────────────────────────

class MonitoringModule:
    """
    Central monitoring system for Helos.

    Records metrics, detects pain-points, identifies improvements,
    and generates reports. Feeds into Recommendation Algorithm Module.

    Usage:
        mon = MonitoringModule()

        # Record metrics (called by other modules)
        mon.record_event("research.query", duration_ms=120, daimon="thoth", success=True)
        mon.record_metric("memory_working_utilization", 0.75, "ratio")

        # Generate insights
        report = mon.generate_report()
        pain_points = mon.identify_pain_points()
        improvements = mon.identify_improvements()
    """

    def __init__(self, helos_home: Path | None = None):
        self.helos_home = helos_home
        self.metrics = MetricStore()
        self.detector = PainPointDetector()
        self.identifier = ImprovementIdentifier()
        self._start_time = datetime.now(timezone.utc).isoformat()
        self._event_count = 0
        self._error_count = 0

    def record_event(self, event_type: str, duration_ms: float = 0,
                     daimon: str = "", success: bool = True,
                     labels: dict[str, str] | None = None) -> None:
        """Record an event processing metric."""
        self._event_count += 1
        if not success:
            self._error_count += 1
            self.metrics.record("error_count", 1, "count",
                                labels={"event_type": event_type, "daimon": daimon})

        self.metrics.record("event_count", 1, "count",
                            labels={"event_type": event_type, "daimon": daimon})

        if duration_ms > 0:
            self.metrics.record("event_latency_ms", duration_ms, "ms",
                                labels={"event_type": event_type, "daimon": daimon})

    def record_metric(self, name: str, value: float, unit: str = "count",
                      labels: dict[str, str] | None = None) -> None:
        """Record an arbitrary metric."""
        self.metrics.record(name, value, unit, labels=labels or {})

    def record_graphiti_query(self, duration_ms: float, success: bool = True) -> None:
        """Record a Graphiti query metric."""
        self.metrics.record("graphiti_query_count", 1, "count",
                            labels={"success": str(success)})
        if duration_ms > 0:
            self.metrics.record("graphiti_latency_ms", duration_ms, "ms")

    def record_circuit_breaker_trip(self, name: str) -> None:
        """Record a circuit breaker trip."""
        self.metrics.record("circuit_breaker_trips", 1, "count",
                            labels={"breaker": name})

    def record_memory_utilization(self, tier: str, utilization: float) -> None:
        """Record memory tier utilization (0.0 - 1.0)."""
        self.metrics.record(f"memory_{tier}_utilization", utilization, "ratio")

    def identify_pain_points(self) -> list[PainPoint]:
        """Run pain-point detection on current metrics."""
        return self.detector.analyze(self.metrics)

    def identify_improvements(self, pain_points: list[PainPoint] | None = None) -> list[ImprovementOpportunity]:
        """Generate improvement opportunities from pain-points."""
        if pain_points is None:
            pain_points = self.identify_pain_points()
        return self.identifier.identify(pain_points)

    def generate_report(self) -> MonitoringReport:
        """Generate a full monitoring report."""
        now = datetime.now(timezone.utc).isoformat()
        pain_points = self.identify_pain_points()
        improvements = self.identify_improvements(pain_points)

        # Compute health score
        health_score = 1.0
        for pp in pain_points:
            if pp.severity == Severity.CRITICAL:
                health_score -= 0.3
            elif pp.severity == Severity.HIGH:
                health_score -= 0.15
            elif pp.severity == Severity.MEDIUM:
                health_score -= 0.05
            elif pp.severity == Severity.LOW:
                health_score -= 0.02
        health_score = max(0.0, health_score)

        if health_score >= 0.8:
            health = "healthy"
        elif health_score >= 0.5:
            health = "degraded"
        else:
            health = "critical"

        # Build metrics summary
        metrics_summary = {}
        for name in self.metrics.all_names():
            metrics_summary[name] = self.metrics.summary(name)

        return MonitoringReport(
            generated_at=now,
            period_start=self._start_time,
            period_end=now,
            metrics_summary=metrics_summary,
            pain_points=pain_points,
            improvements=improvements,
            system_health=health,
            health_score=round(health_score, 2),
        )

    def health(self) -> dict:
        """Quick health check."""
        report = self.generate_report()
        return {
            "status": report.system_health,
            "score": report.health_score,
            "pain_points": len(report.pain_points),
            "improvements": len(report.improvements),
            "events_tracked": self._event_count,
            "errors": self._error_count,
        }
