"""𓍋 Layer of Integration — ongoing system merge.

Takes the findings from all previous layers and weaves them into
Helos's existing systems:
  - Writes wiki-formatted research note to vault
  - Adds nodes and edges to the knowledge graph
  - Logs to reflective memory
  - Records in the improvement log
  - Preserves Helen's input as sacred and inviolable
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

from helos.research.phases.base import (
    BasePhase,
    PhaseContext,
    PhaseResult,
    thoth_commentary,
    LAYER_NAMES,
)
from helos.research.phases.phase_synthesis import SynthesisPhase
from helos.research.wiki import (
    ResearchNote,
    format_wiki_page,
    _slugify,
    _generate_tags,
)
from helos.research.skills import _extract_actionable

logger = logging.getLogger("helos.research.phases.integration")


class IntegrationPhase(BasePhase):
    key = "integration"
    name = "Layer of Integration"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        data: dict[str, Any] = {
            "query": ctx.query,
            "vault_note": "",
            "graph_nodes": 0,
            "reflection_id": "",
            "sacred_helen_input_preserved": bool(ctx.sacred_helen_input),
        }

        completed = [k for k, r in ctx.layers.items() if r.success]

        if not completed:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "No layers completed — nothing to integrate"},
                thoth_commentary=thoth_commentary(self.key, "No threads to weave.", 0),
            )

        # 1) Gather all insights from all layers
        all_summaries: list[str] = []
        all_points: list[str] = []
        topics: list[str] = []

        for key in ["wiki", "web", "academic", "content", "synthesis"]:
            result = ctx.get_layer(key)
            if result and result.success:
                insight = result.insight or ""
                if insight:
                    all_points.append(insight[:200])
                commentary = result.thoth_commentary or ""
                if commentary:
                    all_summaries.append(commentary[:500])

        # Add synthesis wisdom
        synthesis = ctx.get_layer("synthesis")
        if synthesis and synthesis.success:
            wisdom = synthesis.data.get("summary", "")
            if wisdom:
                all_summaries.append(wisdom)

        # Add patterns as key points
        if synthesis and synthesis.success:
            patterns = synthesis.data.get("cross_layer_patterns", [])
            for p in patterns:
                topic_name = p.get("topic", "")
                if topic_name:
                    topics.append(topic_name)
                    all_points.append(
                        f"Cross-layer pattern: {topic_name} appears in "
                        f"{p.get('layer_count', 0)} layers"
                    )

        # 2) Build wiki note
        slug = _slugify(ctx.query, 40)
        wiki_path = f"Research/{slug}.md"

        now_ts = datetime.now(timezone.utc)
        all_key_points = all_points[:15]
        actionable = _extract_actionable(all_summaries)
        tags = _generate_tags(ctx.query, topics)

        note = ResearchNote(
            title=f"Research: {ctx.query[:60]}",
            slug=slug,
            query=ctx.query,
            tags=tags,
            aliases=[slug],
            passes=self._build_passes(ctx),
            backlinks=[],
            future_exploration=self._extract_future(ctx),
            executive_summary=" ".join(all_summaries) if all_summaries else "No findings yet.",
            key_points=all_key_points,
            actionable=actionable,
            created=now_ts.strftime("%Y-%m-%d"),
            updated=now_ts.strftime("%Y-%m-%d %H:%M:%S UTC"),
        )

        body = format_wiki_page(note)

        # 3) Write to vault
        from helos.knowledge.obsidian import ObsidianBridge
        bridge = ObsidianBridge()
        path = bridge.write_note(wiki_path, body)
        data["vault_note"] = str(path)

        # 4) Knowledge graph
        from helos.knowledge.graph import knowledge_graph
        node_id = f"research:{ctx.query[:60]}:{now_ts.isoformat()}"
        knowledge_graph.add_node(
            node_id,
            type="research",
            query=ctx.query,
            summary=" | ".join(all_points)[:500],
            source_count=len(completed),
            layers_completed=completed,
            created_at=now_ts.isoformat(),
        )
        data["graph_nodes"] = len(knowledge_graph)

        # 5) Reflective memory
        from helos.memory.base import MemoryEntry
        from helos.memory.reflective import ReflectiveMemory
        from helos.kernel.config import config
        memory = ReflectiveMemory(config)
        mem_entry = MemoryEntry(
            content=f"Multi-phase research completed: {ctx.query}\n"
                    f"Layers: {', '.join(completed)}\n"
                    f"Insights: {' '.join(all_points[:5])}",
            tier="reflective",
            tags=["research", "thoth", "multi-phase", slug[:20]],
        )
        mem_id = memory.store(mem_entry)
        data["reflection_id"] = str(mem_id)

        # 6) Sacred Helen input preservation note
        if ctx.sacred_helen_input:
            data["sacred_helen_input_preserved"] = True
            data["sacred_helen_input_excerpt"] = ctx.sacred_helen_input[:200]

        commentary_text = (
            f"The threads have been woven.  "
            f"{len(completed)} layers integrated into the Tapestry of All Knowledge. "
            f"Wiki note: {path.name}. "
            f"Graph entries: {len(knowledge_graph)}. "
        )
        if ctx.sacred_helen_input:
            commentary_text += (
                f"\n\n\u13093 **Sacred Charge Fulfilled**: Helen's words were preserved "
                f"as the guiding star throughout all layers."
            )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data=data,
            insight=f"Wiki: {path.name}, Graph: {len(knowledge_graph)} nodes, "
                    f"Reflection: {mem_id}",
            thoth_commentary=self._integration_commentary(commentary_text, len(completed)),
        )

    def _build_passes(self, ctx: PhaseContext) -> list[dict]:
        """Build pass entries from each completed layer."""
        passes = []
        for i, key in enumerate(["wiki", "web", "academic", "content", "synthesis", "integration"]):
            result = ctx.get_layer(key)
            if result and result.success:
                passes.append({
                    "pass_num": i + 1,
                    "timestamp": LAYER_NAMES.get(key, key),
                    "summary": result.thoth_commentary[:500] if result.thoth_commentary else "",
                    "key_points": [result.insight[:200]] if result.insight else [],
                    "sources": [],
                    "total_sources": 0,
                })
        return passes

    def _extract_future(self, ctx: PhaseContext) -> dict[str, list[str]]:
        """Extract future exploration from synthesis gaps."""
        synthesis = ctx.get_layer("synthesis")
        if not synthesis or not synthesis.success:
            return {}

        gaps = synthesis.data.get("gaps", [])
        patterns = synthesis.data.get("cross_layer_patterns", [])

        future: dict[str, list[str]] = {}
        if gaps:
            future["Underexplored Areas"] = gaps[:3]
        if patterns:
            for p in patterns[:3]:
                topic = p.get("topic", "Unknown")
                future.setdefault("Deeper Investigation", []).append(
                    f"Investigate '{topic}' across additional sources"
                )
        return future

    def _integration_commentary(self, base: str, num_layers: int) -> str:
        return (
            f"\u1334d **The Tapestry is Woven**\n\n"
            f"{base}\n\n"
            f"\u13093 Thus did Thoth record this inquiry in the Book of All Knowledge, "
            f"that it may endure as long as the stars turn in the sky.\n"
            f"\u13093 The work is complete.  The wisdom endures.\n"
            f"\u13093 By the ibis quill, it is done."
        )
