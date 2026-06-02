"""𓁟 Thoth's Multi-Phase Research System — Sacred Layers of Wisdom.

Six phases, each a sacred layer of investigation:
  𓃀 Layer of Foundation — Wikipedia
  𓋴 Layer of the Living Web — General search
  𓎛 Layer of the Sages — Academic journals
  𓂋 Layer of Deep Reading — Source content analysis
  𓆄 Layer of Synthesis — Cross-layer wisdom distillation
  𓍋 Layer of Integration — Ongoing system merge

Helen's input is held sacred — never altered, always preserved as the
guiding star that all phases orient toward.
"""

from helos.research.phases.base import PhaseContext, PhaseResult, PhaseRegistry
from helos.research.phases.phase_wiki import WikiPhase
from helos.research.phases.phase_web import WebPhase
from helos.research.phases.phase_academic import AcademicPhase
from helos.research.phases.phase_content import ContentPhase
from helos.research.phases.phase_synthesis import SynthesisPhase
from helos.research.phases.phase_integration import IntegrationPhase

# The Six Sacred Layers — in order
SACRED_LAYERS = [
    WikiPhase,
    WebPhase,
    AcademicPhase,
    ContentPhase,
    SynthesisPhase,
    IntegrationPhase,
]

__all__ = [
    "PhaseContext",
    "PhaseResult",
    "PhaseRegistry",
    "SACRED_LAYERS",
    "WikiPhase",
    "WebPhase",
    "AcademicPhase",
    "ContentPhase",
    "SynthesisPhase",
    "IntegrationPhase",
]
