"""Research Protocol — formal phase definitions and mode specs.

Each protocol defines a sequence of phases. Each phase declares which
skills it requires and a suggested timeout. Agents (especially Thoth)
reference these protocols to know what steps to take and in what order.

This module re-exports the new ResearchMode-based protocols from modes.py
for backward compatibility.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

# Re-export for backward compatibility
from helos.research.modes import (
    ResearchMode,
    PhaseStep,
    MODES,
    MODE_PRIORITY,
    detect_mode,
    get_mode,
    SCAN_MODE,
    DEEP_MODE,
    EXPLORER_MODE,
    MONITOR_MODE,
    COMPARE_MODE,
    SYNTHESIZE_MODE,
    EXTRACT_MODE,
    HARVEST_MODE,
    AUDIT_MODE,
    TIMELINE_MODE,
    FOCUSED_MODE,
    META_MODE,
)

# Legacy type alias
ResearchMode = ResearchMode

# Legacy protocol dict (for code that uses protocols["quick"])
# Maps old string names to new mode objects
protocols: dict[str, ResearchMode] = {
    "quick": SCAN_MODE,
    "deep": DEEP_MODE,
    "minimal": SCAN_MODE,  # Minimal is now handled by scan with fewer results
    "comprehensive": DEEP_MODE,  # Comprehensive is now deep mode
    "focused": FOCUSED_MODE,  # Focused mode for single-source deep analysis
    "meta": META_MODE,  # Meta-research for learning from similar projects
    "harvest": HARVEST_MODE,
    "explorer": EXPLORER_MODE,
    "monitor": MONITOR_MODE,
    "compare": COMPARE_MODE,
    "synthesize": SYNTHESIZE_MODE,
    "extract": EXTRACT_MODE,
    "audit": AUDIT_MODE,
    "timeline": TIMELINE_MODE,
}

# Keep ResearchPhase for backward compatibility
@dataclass(frozen=True)
class ResearchPhase:
    name: str
    description: str
    required_skills: list[str] = field(default_factory=list)
    timeout_s: int = 60


# Keep ResearchProtocol for backward compatibility
@dataclass(frozen=True)
class ResearchProtocol:
    name: str
    description: str
    mode: str = "quick"
    phases: list[ResearchPhase] = field(default_factory=list)


def _phase_to_legacy(phase: PhaseStep) -> ResearchPhase:
    """Convert new PhaseStep to legacy ResearchPhase."""
    return ResearchPhase(
        name=phase.name,
        description=phase.description,
        required_skills=phase.required_skills,
        timeout_s=phase.timeout_s,
    )


# Build legacy protocol objects for code that accesses .phases directly
def _build_legacy_protocol(mode: ResearchMode) -> ResearchProtocol:
    return ResearchProtocol(
        name=mode.name,
        description=mode.description,
        mode=mode.name,
        phases=[_phase_to_legacy(p) for p in mode.pipeline],
    )
