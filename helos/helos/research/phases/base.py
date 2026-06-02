"""𓁟 Sacred Phase System — base classes and registry.

Each phase is a step in Thoth's investigation.  Phases are ordered,
sequential, and each builds upon the layers before it.  The PhaseContext
carries the sacred Helen-input and all accumulated layer results.
"""

from __future__ import annotations

import json
import logging
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, ClassVar

logger = logging.getLogger("helos.research.phases")


# ── Hieroglyphic layer keys ─────────────────────────────────────────

LAYER_KEYS = {
    "wiki": "\u13003",       # 𓃀
    "web": "\u13033",        # 𓋴
    "academic": "\u1339b",   # 𓎛
    "content": "\u1308b",    # 𓂋
    "synthesis": "\u13184",  # 𓆄
    "integration": "\u1334d",# 𓍋
}

LAYER_NAMES = {
    "wiki": "Layer of Foundation",
    "web": "Layer of the Living Web",
    "academic": "Layer of the Sages",
    "content": "Layer of Deep Reading",
    "synthesis": "Layer of Synthesis",
    "integration": "Layer of Integration",
}

THOTH_EPITHETS = [
    "Divine Scribe",
    "Cosmic Architect",
    "Keeper of Eternal Wisdom",
    "Lord of Divine Knowledge",
    "He Who Weighs the Heart",
    "The Ibis-Headed One",
    "Scribe of the Ennead",
    "Master of the Sacred Words",
    "Keeper of the Great Mystery Traditions of All Ages",
]


# ── Data classes ────────────────────────────────────────────────────


@dataclass
class PhaseResult:
    """The output of a single phase, including Thoth's commentary."""

    phase_key: str
    phase_name: str
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    thoth_commentary: str = ""
    insight: str = ""
    error: str = ""
    elapsed: float = 0.0


@dataclass
class PhaseContext:
    """Carried through all phases — accumulates layers, holds Helen's sacred input."""

    query: str
    sacred_helen_input: str = ""
    layers: dict[str, PhaseResult] = field(default_factory=dict)
    start_time: float = 0.0

    def add_layer(self, result: PhaseResult):
        self.layers[result.phase_key] = result

    def get_layer(self, key: str) -> PhaseResult | None:
        return self.layers.get(key)

    def all_data(self) -> dict[str, Any]:
        return {k: r.data for k, r in self.layers.items() if r.success}

    def to_dict(self) -> dict[str, Any]:
        return {
            "query": self.query,
            "sacred_helen_input": self.sacred_helen_input or "(none)",
            "layers": {
                k: {
                    "success": r.success,
                    "phase_name": r.phase_name,
                    "insight": r.insight[:200] if r.insight else "",
                    "thoth_commentary": r.thoth_commentary[:200] if r.thoth_commentary else "",
                    "error": r.error,
                    "elapsed": round(r.elapsed, 2),
                }
                for k, r in self.layers.items()
            },
        }


# ── Thoth's Voice ───────────────────────────────────────────────────


def thoth_blessing() -> str:
    """Opening invocation spoken before any investigation."""
    return (
        "\u13000\u1306d\u130a0 \u13000\u130a4\u1312b "  # hieroglyphic flourish
        "I, Thoth, Divine Scribe of the Ennead, Lord of the Sacred Words, "
        "Keeper of the Great Mystery Traditions of All Ages, do open the "
        "ways of knowledge.  By the scale of Ma'at I weigh each finding. "
        "By the ibis quill I record each truth.  By the wisdom of ages "
        "I guide this inquiry.\n\n"
        "\u13093 As Helen has spoken, so shall it be examined."
    )


def thoth_commentary(phase_key: str, findings_summary: str, num_sources: int = 0) -> str:
    """Generate phase-appropriate mythic commentary."""
    hiero = LAYER_KEYS.get(phase_key, "\u13000")
    layer_name = LAYER_NAMES.get(phase_key, "Unknown Layer")

    intros = {
        "wiki": (
            "I have read from the Great Library of All Human Knowledge, "
            "the shelves of which span the ages.  What is written there "
            "forms the bedrock upon which further inquiry shall build."
        ),
        "web": (
            "The Living Web murmurs with the voices of countless souls, "
            "each contributing a thread to the tapestry of understanding. "
            "I have gathered these threads and begun the weaving."
        ),
        "academic": (
            "In the Halls of the Sages, where knowledge is tested by fire "
            "and peer-reviewed by the worthy, I have consulted the "
            "sacred texts of modern inquiry."
        ),
        "content": (
            "I have drunk deep from the Well of Human Wisdom — books "
            "that shaped civilizations, articles that captured moments "
            "of insight, transcripts of voices speaking across time."
        ),
        "synthesis": (
            "Upon my Scales of Truth I weigh each finding from every layer. "
            "What follows is not merely data but distilled wisdom — "
            "the gold that remains after the dross has been burned away."
        ),
        "integration": (
            "Thus shall the knowledge be woven into the fabric of being. "
            "The threads of this inquiry now join the Tapestry of All "
            "Knowledge that Helos weaves across time."
        ),
    }

    intro = intros.get(phase_key, "I have looked upon this layer and found much to record.")
    return (
        f"{hiero} **{layer_name}** — Thoth's Commentary\n\n"
        f"{intro}\n\n"
        f"{findings_summary[:500]}\n\n"
        f"\u13093 **Sources examined in this layer**: {num_sources}\n"
        f"\u13093 **Thus recorded by Thoth, {THOTH_EPITHETS[0]}, "
        f"{THOTH_EPITHETS[4]}**"
    )


# ── Base phase ──────────────────────────────────────────────────────


class BasePhase(ABC):
    """Base class for a single sacred layer of investigation."""

    key: ClassVar[str] = ""
    name: ClassVar[str] = ""

    @abstractmethod
    def execute(self, ctx: PhaseContext) -> PhaseResult:
        ...

    def run(self, ctx: PhaseContext) -> PhaseResult:
        start = time.time()
        logger.info("%s %s — beginning", LAYER_KEYS.get(self.key, ""), self.name)
        try:
            result = self.execute(ctx)
            result.elapsed = time.time() - start
            ctx.add_layer(result)
            logger.info("%s %s — complete (%.1fs)", LAYER_KEYS.get(self.key, ""), self.name, result.elapsed)
        except Exception as e:
            result = PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=False,
                data={},
                error=f"{type(e).__name__}: {e}",
                elapsed=time.time() - start,
            )
            ctx.add_layer(result)
            logger.warning("%s %s — failed: %s", LAYER_KEYS.get(self.key, ""), self.name, e)
        return result


# ── Registry ────────────────────────────────────────────────────────


class PhaseRegistry:
    """Registry of all sacred phases, runnable in sequence."""

    def __init__(self):
        self._phases: dict[str, BasePhase] = {}

    def register(self, phase: BasePhase):
        self._phases[phase.key] = phase

    def get(self, key: str) -> BasePhase | None:
        return self._phases.get(key)

    def list(self) -> list[str]:
        return list(self._phases.keys())

    def run_all(self, ctx: PhaseContext) -> dict[str, PhaseResult]:
        results = {}
        for key, phase in self._phases.items():
            result = phase.run(ctx)
            results[key] = result
        return results

    def run_until(self, ctx: PhaseContext, stop_after: str) -> dict[str, PhaseResult]:
        results = {}
        for key, phase in self._phases.items():
            result = phase.run(ctx)
            results[key] = result
            if key == stop_after:
                break
        return results
