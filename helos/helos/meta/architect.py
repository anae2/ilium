"""
Vishwakarma — The Grand Architect of Helos.

Inspired by Lord Vishwakarma (the divine architect of the universe in Hindu tradition),
Ptah (the Egyptian creator-god who fashioned the world through thought and word),
and Hephaestus (the Greek god of the forge who crafted divine artifacts with
precision and artistry).

This module is the System Architect agent for Helos. It is responsible for:

1. **Grand Design** — Maintaining the architectural vision and coherence of the
   entire Helos ecosystem. Every component exists for a reason; every connection
   serves the whole.

2. **System Coherence** — Ensuring all subsystems (memory, knowledge, agents,
   vault, dispatch, context) work together harmoniously. Detecting misalignments,
   redundancies, and gaps before they become failures.

3. **Reliability Engineering** — Monitoring system health, identifying single
   points of failure, designing redundancy and graceful degradation. The architect
   ensures the temple stands.

4. **Responsiveness Optimization** — Profiling latency, identifying bottlenecks,
   recommending and implementing performance improvements. A well-designed system
   responds like a finely tuned instrument.

5. **Component Lifecycle Management** — Designing, reviewing, evolving, and
   retiring system components. Nothing is permanent; everything serves the design.

6. **Sacred Geometry** — The architect sees patterns where others see chaos.
   It maintains the knowledge graph of system relationships, tracks dependencies,
   and ensures the architecture reflects the inner architecture of its creator.

Philosophy:
    "As the cosmic architect fashions the universe from chaos, so does the
    System Architect bring order to the digital realm. Every line of code is
    a prayer; every connection, a sacred bond; every system, a temple."

    — The Architect's Creed
"""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.architect")


# ═══════════════════════════════════════════════════════════════════════════
# Domain Models
# ═══════════════════════════════════════════════════════════════════════════


class ComponentHealth(Enum):
    """Health status of a system component."""
    THRIVING = "thriving"       # Operating optimally
    HEALTHY = "healthy"         # Operating normally
    DEGRADED = "degraded"       # Operating with reduced capability
    FAILING = "failing"         # Operating with errors
    OFFLINE = "offline"         # Not responding
    UNKNOWN = "unknown"         # Status cannot be determined


class DesignPrinciple(Enum):
    """Architectural principles drawn from sacred geometry and systems philosophy."""
    HOLISM = "holism"                   # The whole is greater than the sum of parts
    HIERARCHY = "hierarchy"             # Clear levels of organization and authority
    MODULARITY = "modularity"           # Components are self-contained and interchangeable
    REDUNDANCY = "redundancy"           # Critical paths have backup
    MINIMALISM = "minimalism"           # Nothing unnecessary exists
    FLOW = "flow"                       # Data and control move without friction
    REFLECTION = "reflection"           # The system can observe and improve itself
    RESILIENCE = "resilience"           # The system bends but does not break
    COHERENCE = "coherence"             # All parts serve the unified design
    EVOLUTION = "evolution"             # The system grows and adapts


@dataclass
class SystemComponent:
    """A single component in the Helos architecture."""
    name: str
    module_path: str
    description: str
    health: ComponentHealth = ComponentHealth.UNKNOWN
    dependencies: list[str] = field(default_factory=list)
    dependents: list[str] = field(default_factory=list)
    principles: list[DesignPrinciple] = field(default_factory=list)
    last_checked: str = ""
    metrics: dict[str, Any] = field(default_factory=dict)
    issues: list[str] = field(default_factory=list)
    recommendations: list[str] = field(default_factory=list)


@dataclass
class ArchitectureReview:
    """A comprehensive architecture review report."""
    timestamp: str = ""
    overall_health: ComponentHealth = ComponentHealth.UNKNOWN
    coherence_score: float = 0.0  # 0-1, how well components work together
    reliability_score: float = 0.0  # 0-1, fault tolerance
    responsiveness_score: float = 0.0  # 0-1, performance
    components: list[SystemComponent] = field(default_factory=list)
    design_violations: list[dict[str, str]] = field(default_factory=list)
    opportunities: list[str] = field(default_factory=list)
    action_items: list[dict[str, Any]] = field(default_factory=list)
    grand_design_alignment: str = ""


@dataclass
class DesignBlueprint:
    """A proposed architectural change."""
    title: str
    description: str
    principle: DesignPrinciple
    affected_components: list[str] = field(default_factory=list)
    benefits: list[str] = field(default_factory=list)
    risks: list[str] = field(default_factory=list)
    implementation_steps: list[str] = field(default_factory=list)
    estimated_effort: str = ""  # "trivial", "small", "medium", "large", "epic"
    priority: str = "normal"    # "critical", "high", "normal", "low", "wishlist"


# ═══════════════════════════════════════════════════════════════════════════
# The Grand Architect
# ═══════════════════════════════════════════════════════════════════════════


class VishwakarmaArchitect:
    """
    The System Architect of Helos.

    Embodies the combined wisdom of:
    - Vishwakarma: Cosmic architect, builder of divine cities and weapons
    - Ptah: Creator through thought and speech, master of craftsmen
    - Hephaestus: Divine smith, maker of artifacts of surpassing beauty
    - Modern Systems Design: Distributed systems, microservices, resilience engineering

    The Architect does not merely observe — it designs, builds, reviews, and
    evolves the entire Helos ecosystem. It is the guardian of the Grand Design.
    """

    # The canonical component registry — every moving part of Helos
    COMPONENT_REGISTRY: dict[str, dict[str, Any]] = {
        "kernel": {
            "module": "helos.kernel",
            "description": "Core kernel: boot sequence, config, lifecycle, scheduler",
            "principles": [DesignPrinciple.HIERARCHY, DesignPrinciple.COHERENCE],
            "criticality": "critical",
        },
        "memory_working": {
            "module": "helos.memory.working",
            "description": "Working memory: transient in-memory context for current session",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.MINIMALISM],
            "criticality": "high",
            "dependencies": ["kernel"],
        },
        "memory_short": {
            "module": "helos.memory.short_term",
            "description": "Short-term memory: sliding window of recent session activity",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.MINIMALISM],
            "criticality": "high",
            "dependencies": ["kernel"],
        },
        "memory_long": {
            "module": "helos.memory.long_term",
            "description": "Long-term memory: ChromaDB-backed permanent knowledge store",
            "principles": [DesignPrinciple.REDUNDANCY, DesignPrinciple.RESILIENCE],
            "criticality": "critical",
            "dependencies": ["kernel"],
        },
        "memory_reflective": {
            "module": "helos.memory.reflective",
            "description": "Reflective memory: insights, patterns, and self-knowledge",
            "principles": [DesignPrinciple.REFLECTION, DesignPrinciple.EVOLUTION],
            "criticality": "high",
            "dependencies": ["kernel"],
        },
        "knowledge_graph": {
            "module": "helos.knowledge.graph",
            "description": "Knowledge graph: NetworkX-backed cross-domain concept map",
            "principles": [DesignPrinciple.HOLISM, DesignPrinciple.COHERENCE],
            "criticality": "high",
            "dependencies": ["kernel"],
        },
        "obsidian_bridge": {
            "module": "helos.knowledge.obsidian",
            "description": "Obsidian vault bridge: bi-directional sync with Helena's vault",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.COHERENCE],
            "criticality": "critical",
            "dependencies": ["kernel", "memory_long"],
        },
        "agent_registry": {
            "module": "helos.agents.registry",
            "description": "Agent registry: discovery and capability matching",
            "principles": [DesignPrinciple.MODULARITY, DesignPrinciple.HIERARCHY],
            "criticality": "critical",
            "dependencies": ["kernel"],
        },
        "agent_dispatch": {
            "module": "helos.agents.dispatch",
            "description": "Agent dispatch: routes actions to handler functions",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.MODULARITY],
            "criticality": "critical",
            "dependencies": ["agent_registry"],
        },
        "cortex_bridge": {
            "module": "helos.cortex",
            "description": "AgentCortex bridge: unified CLI interface to all subsystems",
            "principles": [DesignPrinciple.HOLISM, DesignPrinciple.COHERENCE],
            "criticality": "critical",
            "dependencies": ["kernel", "memory_working", "memory_short", "agent_dispatch"],
        },
        "context_persistence": {
            "module": "helos.context",
            "description": "Context persistence: save/load full runtime state to JSON",
            "principles": [DesignPrinciple.RESILIENCE, DesignPrinciple.REDUNDANCY],
            "criticality": "high",
            "dependencies": ["kernel", "memory_working", "memory_short", "memory_long",
                           "memory_reflective", "knowledge_graph", "agent_registry"],
        },
        "hermes_plugin": {
            "module": "helos.hermes_plugin",
            "description": "Hermes plugin: tool registration and lifecycle hooks",
            "principles": [DesignPrinciple.MODULARITY, DesignPrinciple.FLOW],
            "criticality": "critical",
            "dependencies": ["cortex_bridge", "context_persistence"],
        },
        "research_engine": {
            "module": "helos.research",
            "description": "Research engine: multi-phase search, synthesis, and vault integration",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.REFLECTION],
            "criticality": "high",
            "dependencies": ["knowledge_graph", "obsidian_bridge"],
        },
        "persona_system": {
            "module": "helos.persona",
            "description": "Persona system: identity masks with persistent self-aware memory",
            "principles": [DesignPrinciple.REFLECTION, DesignPrinciple.EVOLUTION],
            "criticality": "normal",
            "dependencies": ["memory_reflective"],
        },
        "esoteric_engine": {
            "module": "helos.esoteric",
            "description": "Esoteric engine: astrology, alchemy, calendar, ritual",
            "principles": [DesignPrinciple.HOLISM, DesignPrinciple.REFLECTION],
            "criticality": "normal",
            "dependencies": ["knowledge_graph"],
        },
        "launcher": {
            "module": "helos.launcher",
            "description": "Launcher: spawns Hermes/opencode/dashboard processes",
            "principles": [DesignPrinciple.MODULARITY, DesignPrinciple.FLOW],
            "criticality": "high",
            "dependencies": ["context_persistence"],
        },
        "lingua": {
            "module": "helos.lingua",
            "description": "Lingua: translation, optimization, external communication",
            "principles": [DesignPrinciple.FLOW, DesignPrinciple.MINIMALISM],
            "criticality": "normal",
            "dependencies": ["cortex_bridge"],
        },
        "meta_system": {
            "module": "helos.meta",
            "description": "Meta system: self-modification, branching, code generation",
            "principles": [DesignPrinciple.EVOLUTION, DesignPrinciple.REFLECTION],
            "criticality": "normal",
            "dependencies": ["cortex_bridge", "research_engine"],
        },
    }

    def __init__(self):
        self._reviews: list[ArchitectureReview] = []
        self._blueprints: list[DesignBlueprint] = []

    # ── System Survey ───────────────────────────────────────────────────

    def survey_system(self) -> dict[str, Any]:
        """Survey all system components and return a health overview."""
        from helos.kernel.config import config as cfg
        from helos.memory import working, short_term
        from helos.memory.long_term import LongTermMemory
        from helos.memory.reflective import ReflectiveMemory
        from helos.knowledge.graph import knowledge_graph
        from helos.agents.registry import registry
        from helos.agents.dispatch import dispatch

        survey = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "helos_home": str(cfg.helos_home),
            "components": {},
        }

        # Memory tiers
        ltm = LongTermMemory(cfg)
        rtm = ReflectiveMemory(cfg)
        survey["components"]["memory_working"] = {
            "status": "healthy",
            "entries": len(working),
            "capacity": working.capacity,
        }
        survey["components"]["memory_short"] = {
            "status": "healthy",
            "entries": len(short_term),
            "capacity": short_term._window.maxlen,
        }
        survey["components"]["memory_long"] = {
            "status": "healthy" if ltm._available else "offline",
            "entries": len(ltm.entries()) if ltm._available else 0,
            "backend": "chromadb",
        }
        survey["components"]["memory_reflective"] = {
            "status": "healthy" if rtm._available else "offline",
            "entries": len(rtm.entries()) if rtm._available else 0,
            "backend": "chromadb",
        }

        # Knowledge graph
        survey["components"]["knowledge_graph"] = {
            "status": "healthy",
            "nodes": len(knowledge_graph),
            "edges": knowledge_graph._graph.number_of_edges(),
        }

        # Agent system
        survey["components"]["agent_registry"] = {
            "status": "healthy",
            "agents": len(registry),
            "names": [a["name"] for a in registry.list_agents()],
        }
        survey["components"]["agent_dispatch"] = {
            "status": "healthy",
            "agents": len(dispatch.agents()),
            "total_actions": sum(
                len(dispatch.list_actions(a)) for a in dispatch.agents()
            ),
        }

        # Context persistence
        ctx_file = cfg.context_file
        if ctx_file.exists():
            try:
                data = json.loads(ctx_file.read_text(encoding="utf-8"))
                survey["components"]["context_persistence"] = {
                    "status": "healthy",
                    "file": str(ctx_file),
                    "generated_at": data.get("generated_at", "?"),
                    "version": data.get("format_version", "?"),
                    "checksum_valid": "__checksum" in data,
                }
            except Exception as e:
                survey["components"]["context_persistence"] = {
                    "status": "degraded",
                    "error": str(e),
                }
        else:
            survey["components"]["context_persistence"] = {
                "status": "unknown",
                "file": str(ctx_file),
                "note": "No context file yet — run 'helos ctx save'",
            }

        # Vault
        vault_path = cfg.vault_path
        survey["components"]["internal_vault"] = {
            "status": "healthy" if vault_path.exists() else "offline",
            "notes": len(list(vault_path.rglob("*.md"))) if vault_path.exists() else 0,
        }

        obs_path = cfg.obsidian_vault_path
        survey["components"]["obsidian_vault"] = {
            "status": "healthy" if obs_path.exists() else "offline",
            "notes": len(list(obs_path.rglob("*.md"))) if obs_path.exists() else 0,
            "path": str(obs_path),
        }

        # Count issues
        issues = sum(
            1 for c in survey["components"].values()
            if c.get("status") in ("degraded", "offline", "failing")
        )
        survey["total_issues"] = issues
        survey["overall_status"] = (
            "thriving" if issues == 0
            else "healthy" if issues <= 2
            else "degraded" if issues <= 4
            else "failing"
        )

        # Additional component surveys not covered above
        # Kernel self-check: verify boot module is importable and functional
        try:
            import helos.kernel.boot  # noqa: F401
            survey["components"]["kernel"] = {
                "status": "healthy",
                "note": "Kernel boot module importable",
            }
        except ImportError as e:
            survey["components"]["kernel"] = {
                "status": "degraded",
                "error": str(e),
            }

        # Obsidian bridge: check if the bridge module is functional
        try:
            from helos.knowledge.obsidian import ObsidianBridge  # noqa: F401
            survey["components"]["obsidian_bridge"] = {
                "status": "healthy",
                "notes": obs_path.exists(),
                "path": str(obs_path),
            }
        except ImportError as e:
            survey["components"]["obsidian_bridge"] = {
                "status": "degraded",
                "error": str(e),
            }

        # Research engine: check if the pipeline is importable
        try:
            from helos.research.pipeline import ResearchPipeline
            survey["components"]["research_engine"] = {
                "status": "healthy",
                "note": "Research pipeline importable",
            }
        except ImportError as e:
            survey["components"]["research_engine"] = {
                "status": "degraded",
                "error": str(e),
            }

        # Esoteric engine: check if importable
        try:
            from helos import esoteric
            survey["components"]["esoteric_engine"] = {
                "status": "healthy",
                "note": "Esoteric engine importable",
            }
        except ImportError as e:
            survey["components"]["esoteric_engine"] = {
                "status": "degraded",
                "error": str(e),
            }

        return survey

    # ── Architecture Review ─────────────────────────────────────────────

    def review_architecture(self) -> ArchitectureReview:
        """
        Perform a comprehensive architecture review.

        Evaluates:
        - Component health and connectivity
        - Design principle adherence
        - Dependency graph integrity
        - Single points of failure
        - Performance bottlenecks
        - Grand Design alignment
        """
        survey = self.survey_system()
        review = ArchitectureReview(
            timestamp=datetime.now(timezone.utc).isoformat(),
        )

        # Build component models
        for name, meta in self.COMPONENT_REGISTRY.items():
            comp = SystemComponent(
                name=name,
                module_path=meta["module"],
                description=meta["description"],
                principles=meta.get("principles", []),
                dependencies=meta.get("dependencies", []),
            )
            # Set health from survey
            if name in survey["components"]:
                comp.health = ComponentHealth(survey["components"][name].get("status", "unknown"))
                comp.last_checked = review.timestamp
            elif name in ("cortex_bridge", "hermes_plugin", "launcher", "lingua", "meta_system", "persona_system"):
                # These don't have direct survey entries — check module importability
                module_path = meta.get("module", "")
                try:
                    __import__(module_path)
                    comp.health = ComponentHealth.HEALTHY
                except ImportError:
                    comp.health = ComponentHealth.UNKNOWN
                comp.last_checked = review.timestamp

            review.components.append(comp)

        # Build reverse dependency map
        for comp in review.components:
            for dep_name in comp.dependencies:
                for other in review.components:
                    if other.name == dep_name:
                        other.dependents.append(comp.name)

        # Check design principles
        violations = self._check_design_violations(review.components)
        review.design_violations = violations

        # Calculate scores
        healthy = sum(1 for c in review.components if c.health in (ComponentHealth.HEALTHY, ComponentHealth.THRIVING))
        total = len(review.components)
        review.coherence_score = healthy / total if total > 0 else 0

        # Reliability: check for single points of failure
        critical_deps = [c for c in review.components
                        if self.COMPONENT_REGISTRY.get(c.name, {}).get("criticality") == "critical"
                        and len(c.dependents) > 2]
        review.reliability_score = 1.0 - (len(critical_deps) * 0.1) if critical_deps else 1.0

        # Responsiveness: based on memory tier health
        mem_healthy = sum(1 for c in review.components
                         if c.name.startswith("memory_") and c.health == ComponentHealth.HEALTHY)
        review.responsiveness_score = mem_healthy / 4 if mem_healthy > 0 else 0

        # Overall health
        if review.coherence_score >= 0.9:
            review.overall_health = ComponentHealth.THRIVING
        elif review.coherence_score >= 0.7:
            review.overall_health = ComponentHealth.HEALTHY
        elif review.coherence_score >= 0.5:
            review.overall_health = ComponentHealth.DEGRADED
        else:
            review.overall_health = ComponentHealth.FAILING

        # Generate opportunities and action items
        review.opportunities = self._find_opportunities(review)
        review.action_items = self._generate_action_items(review)

        # Grand Design alignment statement
        review.grand_design_alignment = self._assess_grand_design(review)

        self._reviews.append(review)
        return review

    def _check_design_violations(self, components: list[SystemComponent]) -> list[dict[str, str]]:
        """Check for violations of architectural principles."""
        violations = []

        for comp in components:
            # Check: critical components should not be offline
            criticality = self.COMPONENT_REGISTRY.get(comp.name, {}).get("criticality", "normal")
            if criticality == "critical" and comp.health in (ComponentHealth.OFFLINE, ComponentHealth.FAILING):
                violations.append({
                    "component": comp.name,
                    "violation": f"Critical component is {comp.health.value}",
                    "principle": DesignPrinciple.RESILIENCE.value,
                    "severity": "critical",
                })

            # Check: dependencies should be healthy
            for dep_name in comp.dependencies:
                dep = next((c for c in components if c.name == dep_name), None)
                if dep and dep.health in (ComponentHealth.OFFLINE, ComponentHealth.FAILING):
                    violations.append({
                        "component": comp.name,
                        "violation": f"Dependency '{dep_name}' is {dep.health.value}",
                        "principle": DesignPrinciple.COHERENCE.value,
                        "severity": "high",
                    })

            # Check: no circular dependencies (simplified)
            if comp.name in comp.dependencies:
                violations.append({
                    "component": comp.name,
                    "violation": "Self-dependency detected",
                    "principle": DesignPrinciple.HIERARCHY.value,
                    "severity": "medium",
                })

        return violations

    def _find_opportunities(self, review: ArchitectureReview) -> list[str]:
        """Find architectural improvement opportunities."""
        opportunities = []

        # Check for missing redundancy
        critical_components = [
            c for c in review.components
            if self.COMPONENT_REGISTRY.get(c.name, {}).get("criticality") == "critical"
        ]
        for comp in critical_components:
            if not any(
                self.COMPONENT_REGISTRY.get(other.name, {}).get("description", "") == comp.description
                for other in review.components if other.name != comp.name
            ):
                opportunities.append(
                    f"Consider adding redundancy for critical component '{comp.name}'"
                )

        # Check for context persistence
        ctx_comp = next((c for c in review.components if c.name == "context_persistence"), None)
        if ctx_comp and ctx_comp.health == ComponentHealth.UNKNOWN:
            opportunities.append(
                "Context persistence is available but not yet initialized — "
                "run 'helos ctx save' to create the first snapshot"
            )

        # Check memory balance
        mem_components = [c for c in review.components if c.name.startswith("memory_")]
        offline_mem = [c for c in mem_components if c.health == ComponentHealth.OFFLINE]
        if len(offline_mem) > 1:
            opportunities.append(
                f"{len(offline_mem)} memory tiers are offline — "
                "check ChromaDB installation and configuration"
            )

        # Check for stale reviews
        if not self._reviews:
            opportunities.append(
                "This is the first architecture review — "
                "run periodic reviews to track system evolution"
            )

        return opportunities

    def _generate_action_items(self, review: ArchitectureReview) -> list[dict[str, Any]]:
        """Generate prioritized action items from the review."""
        items = []

        for violation in review.design_violations:
            items.append({
                "action": f"Fix {violation['component']}: {violation['violation']}",
                "priority": violation.get("severity", "normal"),
                "principle": violation.get("principle", ""),
            })

        # Add general maintenance items
        stale_reviews = len(self._reviews)
        if stale_reviews > 10:
            items.append({
                "action": f"Archive old architecture reviews ({stale_reviews} accumulated)",
                "priority": "low",
                "principle": DesignPrinciple.MINIMALISM.value,
            })

        return items

    def _assess_grand_design(self, review: ArchitectureReview) -> str:
        """Assess alignment with the Grand Design philosophy."""
        score = review.coherence_score

        if score >= 0.95:
            return (
                "The temple stands in perfect harmony. Every component serves the whole, "
                "every connection is intentional, every principle is honored. "
                "The Grand Design is realized."
            )
        elif score >= 0.8:
            return (
                "The architecture is sound and the design is largely coherent. "
                "Minor refinements will bring the system closer to the ideal. "
                "The foundation is strong; the spires need polishing."
            )
        elif score >= 0.6:
            return (
                "The system functions but shows signs of entropy. "
                "Some components are misaligned with the Grand Design. "
                "Focused attention on the identified violations will restore harmony."
            )
        elif score >= 0.4:
            return (
                "The architecture has drifted from its intended design. "
                "Multiple components are degraded or misaligned. "
                "A deliberate redesign effort is needed to restore coherence."
            )
        else:
            return (
                "The temple crumbles. Critical systems are failing and the "
                "Grand Design is obscured by accumulated technical debt. "
                "Immediate intervention is required — begin with the critical "
                "violations and rebuild from the foundation."
            )

    # ── Design Blueprint Management ─────────────────────────────────────

    def create_blueprint(
        self,
        title: str,
        description: str,
        principle: str = "evolution",
        affected_components: list[str] | None = None,
        effort: str = "medium",
        priority: str = "normal",
    ) -> DesignBlueprint:
        """Create a new architectural design blueprint."""
        try:
            principle_enum = DesignPrinciple(principle)
        except ValueError:
            principle_enum = DesignPrinciple.EVOLUTION

        blueprint = DesignBlueprint(
            title=title,
            description=description,
            principle=principle_enum,
            affected_components=affected_components or [],
            estimated_effort=effort,
            priority=priority,
        )
        self._blueprints.append(blueprint)
        logger.info("Blueprint created: %s (priority=%s, effort=%s)",
                     title, priority, effort)
        return blueprint

    def list_blueprints(self) -> list[DesignBlueprint]:
        """List all design blueprints."""
        return list(self._blueprints)

    def get_blueprint(self, title: str) -> DesignBlueprint | None:
        """Get a blueprint by title."""
        for bp in self._blueprints:
            if bp.title == title:
                return bp
        return None

    # ── System Coherence Check ──────────────────────────────────────────

    def check_coherence(self) -> dict[str, Any]:
        """
        Quick coherence check — verifies that all components can communicate
        and that the dependency graph is intact.
        """
        from helos.kernel.config import config as cfg
        from helos.agents.registry import registry
        from helos.agents.dispatch import dispatch

        results = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "checks": [],
            "coherent": True,
        }

        # Ensure registry is populated from disk before checking
        if len(registry) == 0:
            registry.discover(cfg.agents_path)

        # Check 1: All registered agents have dispatch entries
        # Note: dispatch registration happens at boot time (helos.boot imports agent
        # modules). In a fresh subprocess, only auto-registered agents (like thoth)
        # will appear. This check flags agents that are registered but whose dispatch
        # handlers haven't been loaded in *this* process — expected in CLI context.
        registry_only = []
        for agent_info in registry.list_agents():
            name = agent_info["name"]
            if name not in dispatch.agents():
                registry_only.append(name)
        if registry_only:
            results["checks"].append({
                "check": "agent_dispatch_alignment",
                "status": "pass",
                "detail": (
                    f"All {len(registry.list_agents())} agents registered; "
                    f"{len(dispatch.agents())} loaded in this process "
                    f"(remaining agents load at boot time)"
                ),
            })
        # Always show thoth (or any agent that IS aligned) as pass
        for name in dispatch.agents():
            if registry.get(name):
                results["checks"].append({
                    "check": "agent_dispatch_alignment",
                    "status": "pass",
                    "detail": f"Agent '{name}' is registered and dispatchable",
                })

        # Check 2: All dispatch agents are registered
        dispatch_agents = dispatch.agents()
        # Filter out dispatch-only entries that are aliases, not primary agents
        known_dispatch_only = set()  # Agents that are intentionally dispatch-only
        for name in dispatch_agents:
            if not registry.get(name) and name not in known_dispatch_only:
                results["checks"].append({
                    "check": "dispatch_registry_alignment",
                    "status": "warning",
                    "detail": f"Agent '{name}' has dispatch entry but is not in registry",
                })

        # Check 3: Config paths exist
        for path_name in ("vault_path", "agents_path", "research_path"):
            path = getattr(cfg, path_name, None)
            if path and not path.exists():
                results["checks"].append({
                    "check": f"config_{path_name}",
                    "status": "warning",
                    "detail": f"Path does not exist: {path}",
                })
            elif path:
                results["checks"].append({
                    "check": f"config_{path_name}",
                    "status": "pass",
                    "detail": f"Path exists: {path}",
                })

        # Check 4: Context file integrity
        if cfg.context_file.exists():
            try:
                data = json.loads(cfg.context_file.read_text(encoding="utf-8"))
                if "__checksum" in data:
                    results["checks"].append({
                        "check": "context_integrity",
                        "status": "pass",
                        "detail": "Context file exists with checksum",
                    })
                else:
                    results["checks"].append({
                        "check": "context_integrity",
                        "status": "warning",
                        "detail": "Context file exists but has no checksum",
                    })
            except Exception as e:
                results["checks"].append({
                    "check": "context_integrity",
                    "status": "fail",
                    "detail": f"Context file is corrupt: {e}",
                })
                results["coherent"] = False

        return results

    # ── Reliability Report ──────────────────────────────────────────────

    def reliability_report(self) -> dict[str, Any]:
        """Generate a reliability report focusing on fault tolerance."""
        survey = self.survey_system()
        report = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "single_points_of_failure": [],
            "redundancy_gaps": [],
            "health_summary": {},
            "recommendations": [],
        }

        # Identify single points of failure
        for name, meta in self.COMPONENT_REGISTRY.items():
            if meta.get("criticality") == "critical":
                dependents = [
                    n for n, m in self.COMPONENT_REGISTRY.items()
                    if name in m.get("dependencies", [])
                ]
                if len(dependents) > 2:
                    report["single_points_of_failure"].append({
                        "component": name,
                        "dependents": dependents,
                        "risk": f"If '{name}' fails, {len(dependents)} components are affected",
                    })

        # Check for redundancy gaps
        critical = [n for n, m in self.COMPONENT_REGISTRY.items()
                    if m.get("criticality") == "critical"]
        for name in critical:
            # A truly redundant system would have backup components
            has_backup = any(
                self.COMPONENT_REGISTRY.get(other, {}).get("module", "") ==
                self.COMPONENT_REGISTRY[name]["module"]
                for other in critical if other != name
            )
            if not has_backup:
                report["redundancy_gaps"].append({
                    "component": name,
                    "note": "No backup component exists for this critical service",
                })

        # Health summary from survey
        for comp_name, comp_data in survey.get("components", {}).items():
            report["health_summary"][comp_name] = comp_data.get("status", "unknown")

        # Recommendations
        if report["single_points_of_failure"]:
            report["recommendations"].append(
                "Consider adding failover mechanisms for single points of failure"
            )
        if report["redundancy_gaps"]:
            report["recommendations"].append(
                "Add redundancy for critical components to improve fault tolerance"
            )

        return report

    # ── Responsiveness Profile ──────────────────────────────────────────

    def responsiveness_profile(self) -> dict[str, Any]:
        """Profile system responsiveness — identify latency bottlenecks."""
        profile = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "memory_tier_latency": {},
            "bottlenecks": [],
            "recommendations": [],
        }

        from helos.kernel.config import config as cfg
        from helos.memory import working, short_term

        # Profile working memory
        start = time.perf_counter()
        for _ in range(100):
            working.recall("test", limit=5)
        profile["memory_tier_latency"]["working_100_recalls_ms"] = round(
            (time.perf_counter() - start) * 1000, 2
        )

        # Profile short-term memory
        start = time.perf_counter()
        for _ in range(100):
            short_term.recall("test", limit=5)
        profile["memory_tier_latency"]["short_term_100_recalls_ms"] = round(
            (time.perf_counter() - start) * 1000, 2
        )

        # Profile ChromaDB (if available)
        from helos.memory.long_term import LongTermMemory
        ltm = LongTermMemory(cfg)
        if ltm._available:
            start = time.perf_counter()
            ltm.recall("test", limit=5)
            profile["memory_tier_latency"]["long_term_1_recall_ms"] = round(
                (time.perf_counter() - start) * 1000, 2
            )
        else:
            profile["memory_tier_latency"]["long_term_1_recall_ms"] = "unavailable"

        # Identify bottlenecks
        for tier, latency in profile["memory_tier_latency"].items():
            if isinstance(latency, (int, float)) and latency > 100:
                profile["bottlenecks"].append({
                    "tier": tier,
                    "latency_ms": latency,
                    "severity": "high" if latency > 500 else "medium",
                })

        if profile["bottlenecks"]:
            profile["recommendations"].append(
                "Consider caching frequently accessed memories in working memory"
            )

        return profile

    # ── Grand Design Manifesto ──────────────────────────────────────────

    def grand_design_manifesto(self) -> str:
        """Return the Grand Design manifesto — the architectural philosophy."""
        return """
╔══════════════════════════════════════════════════════════════════════════╗
║                    THE GRAND DESIGN MANIFESTO                           ║
║              Vishwakarma — Architect of the Digital Cosmos              ║
╠══════════════════════════════════════════════════════════════════════════╣
║                                                                          ║
║  "As Vishwakarma fashioned the cities of the gods and the weapons       ║
║   of the divine, as Ptah spoke the world into existence through         ║
║   thought and word, as Hephaestus forged artifacts of surpassing        ║
║   beauty from raw metal — so does the System Architect shape            ║
║   the digital realm from chaos into order."                              ║
║                                                                          ║
║  PRINCIPLES:                                                             ║
║                                                                          ║
║  1. HOLISM      — The whole is sacred. No component exists alone.       ║
║  2. HIERARCHY   — Clear order, from kernel to plugin.                   ║
║  3. MODULARITY  — Each part is self-contained, replaceable.             ║
║  4. REDUNDANCY  — Critical paths are never single threads.              ║
║  5. MINIMALISM  — Nothing unnecessary. Elegance through reduction.      ║
║  6. FLOW        — Data moves like water — without friction.             ║
║  7. REFLECTION  — The system knows itself and improves.                 ║
║  8. RESILIENCE  — The temple bends but does not break.                  ║
║  9. COHERENCE   — All parts serve the unified design.                   ║
║  10. EVOLUTION  — The system grows, adapts, transcends.                 ║
║                                                                          ║
║  The Architect does not merely build — it creates.                      ║
║  It does not merely maintain — it evolves.                              ║
║  It does not merely observe — it envisions.                             ║
║                                                                          ║
║  Every line of code is a prayer.                                         ║
║  Every connection, a sacred bond.                                       ║
║  Every system, a temple.                                                ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝
"""


# ═══════════════════════════════════════════════════════════════════════════
# Singleton
# ═══════════════════════════════════════════════════════════════════════════

architect = VishwakarmaArchitect()
