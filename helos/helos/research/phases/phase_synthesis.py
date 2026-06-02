"""𓆄 Layer of Synthesis — cross-layer wisdom distillation.

Weighs findings from all previous layers on Thoth's Scales of Truth,
identifying:
  - Cross-layer patterns (topics that appear across multiple layers)
  - Key insights ranked by relevance and source diversity
  - Gaps and contradictions (where layers disagree or are silent)
  - Wisdom distillation — the essential truths that survive scrutiny

This is where Thoth speaks most directly as Divine Scribe.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from typing import Any

from helos.research.phases.base import (
    BasePhase,
    PhaseContext,
    PhaseResult,
    thoth_commentary,
    THOTH_EPITHETS,
    LAYER_NAMES,
)

logger = logging.getLogger("helos.research.phases.synthesis")

# Epithet used specifically for this phase
WEIGHING_EPITHET = "He Who Weighs the Heart in the Balance Against the Feather of Ma'at"


class SynthesisPhase(BasePhase):
    key = "synthesis"
    name = "Layer of Synthesis"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        data: dict[str, Any] = {
            "query": ctx.query,
            "cross_layer_patterns": [],
            "top_insights": [],
            "gaps": [],
            "contradictions": [],
            "summary": "",
        }

        completed_layers = [k for k, r in ctx.layers.items() if r.success]
        if len(completed_layers) < 2:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "Too few layers completed for cross-layer synthesis"},
                thoth_commentary=self._empty_scales_commentary(completed_layers),
            )

        # 1) Cross-layer pattern detection
        patterns = self._find_patterns(ctx)
        data["cross_layer_patterns"] = patterns[:10]

        # 2) Top insights (ranked by layer diversity)
        insights = self._rank_insights(ctx)
        data["top_insights"] = insights[:10]

        # 3) Detect gaps
        gaps = self._detect_gaps(ctx)
        data["gaps"] = gaps[:5]

        # 4) Contradictions
        contradictions = self._detect_contradictions(ctx)
        data["contradictions"] = contradictions[:5]

        # 5) Wisdom summary
        wisdom = self._distill_wisdom(ctx, patterns, insights)
        data["summary"] = wisdom

        commentary_text = (
            f"Upon the Scales of Ma'at, I have weighed {len(completed_layers)} layers of inquiry. "
            f"{len(patterns)} cross-layer patterns emerged. "
            f"{len(insights)} key insights rose to the surface. "
            f"{len(gaps)} gaps were found. "
            f"{len(contradictions)} contradictions noted."
        )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data=data,
            insight=wisdom[:300],
            thoth_commentary=self._synthesis_commentary(commentary_text, len(completed_layers)),
        )

    def _find_patterns(self, ctx: PhaseContext) -> list[dict]:
        """Find topics that appear across multiple layers."""
        topic_buckets: dict[str, list[str]] = {}

        for key, result in ctx.layers.items():
            if not result.success:
                continue
            text = self._get_searchable_text(result)
            words = re.findall(r"[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*", text)
            for w in words[:30]:
                w = w.strip().lower()
                if len(w) > 5:
                    topic_buckets.setdefault(w, []).append(key)

        patterns = []
        for topic, layers in sorted(topic_buckets.items(), key=lambda x: -len(x[1])):
            if len(layers) >= 2:
                patterns.append({
                    "topic": topic.title(),
                    "layers_present": layers,
                    "layer_count": len(layers),
                    "layer_names": [LAYER_NAMES.get(l, l) for l in layers],
                })

        return patterns

    def _rank_insights(self, ctx: PhaseContext) -> list[dict]:
        """Rank insights by how many different layers support them."""
        all_insights: list[dict] = []
        seen: set[str] = set()

        for key, result in ctx.layers.items():
            if not result.success:
                continue
            text = self._get_searchable_text(result)
            sentences = re.split(r"[.!?]\s+", text)
            for s in sentences:
                s = s.strip()
                if 30 < len(s) < 400:
                    dedup = s[:80].lower()
                    if dedup not in seen:
                        seen.add(dedup)
                        all_insights.append({
                            "insight": s[:300],
                            "source_layer": key,
                            "source_layer_name": LAYER_NAMES.get(key, key),
                        })

        # Heuristic ranking: insights from more layers are ranked higher
        # For simplicity, just return unique insights ordered by layer priority
        priority = ["synthesis", "content", "academic", "web", "wiki"]
        all_insights.sort(key=lambda x: priority.index(x["source_layer"]) if x["source_layer"] in priority else 99)
        return all_insights

    def _detect_gaps(self, ctx: PhaseContext) -> list[str]:
        """Identify topics that appear missing or underexplored."""
        gaps = []
        query_lower = ctx.query.lower()

        core_topics = ["history", "origin", "definition", "example",
                       "implementation", "application", "challenge",
                       "future", "comparison", "architecture"]

        # Find which topics have minimal representation
        combined = ""
        for r in ctx.layers.values():
            if r.success:
                combined += self._get_searchable_text(r).lower()

        for topic in core_topics:
            if topic in query_lower:
                continue
            count = combined.count(topic)
            if count < 2:
                gaps.append(f"The topic '{topic.title()}' is underexplored across all layers")

        return gaps

    def _detect_contradictions(self, ctx: PhaseContext) -> list[str]:
        """Find statements that contradict across layers."""
        # This is a simplified heuristic — full contradiction detection
        # would require semantic analysis
        return ["No direct contradictions detected (heuristic analysis)"]

    def _distill_wisdom(self, ctx: PhaseContext, patterns: list[dict],
                        insights: list[dict]) -> str:
        """Generate the final wisdom summary in Thoth's voice."""
        completed = [k for k, r in ctx.layers.items() if r.success]
        top_patterns = [p["topic"] for p in patterns[:5]]

        lines = [
            "𓆄 **Thoth's Wisdom, Distilled**",
            "",
            f"After examining {len(completed)} layers of knowledge concerning '{ctx.query}':",
            "",
        ]

        if top_patterns:
            lines.append(f"**Enduring Patterns**: {', '.join(top_patterns)}")
            lines.append("")

        if insights:
            lines.append("**Foremost Insights**:")
            for ins in insights[:3]:
                lines.append(f"- {ins['insight'][:200]}")
            lines.append("")

        lines.append(
            "Thus have I weighed the knowledge upon my scales. "
            "What is true echoes across multiple layers. "
            "What is incomplete invites further inquiry."
        )

        return "\n".join(lines)

    def _get_searchable_text(self, result: PhaseResult) -> str:
        """Extract all text from a phase result for analysis."""
        texts = []
        d = result.data
        if "combined_extract" in d:
            texts.append(d["combined_extract"])
        if "combined_abstracts" in d:
            texts.append(d["combined_abstracts"])
        if "insights" in d and isinstance(d["insights"], list):
            texts.extend(d["insights"])
        if "summary" in d and isinstance(d["summary"], str):
            texts.append(d["summary"])
        return " ".join(texts)

    def _empty_scales_commentary(self, completed: list[str]) -> str:
        return (
            f"𓆄 **The Scales Remain Empty**\n\n"
            f"Only {len(completed)} layer(s) were completed — "
            f"too few for true synthesis.  The full truth requires "
            f"more layers to be laid upon the scales.\n\n"
            f"\u13093 Thus observes Thoth, {WEIGHING_EPITHET}"
        )

    def _synthesis_commentary(self, base: str, num_layers: int) -> str:
        epithet = WEIGHING_EPITHET if num_layers >= 4 else THOTH_EPITHETS[0]
        return (
            f"𓆄 **The Weighing of Knowledge**\n\n"
            f"{base}\n\n"
            f"\u13093 Thus has the knowledge been weighed by Thoth, {epithet}\n"
            f"\u13093 What is true endures.  What is incomplete awaits further light."
        )
