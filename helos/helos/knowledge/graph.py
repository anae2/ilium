"""Knowledge Graph — NetworkX DiGraph with JSON file persistence.

Persists to ``config.research_path / "knowledge_graph.json"`` so the
graph survives across Python process boundaries.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import networkx as nx

logger = logging.getLogger("helos.knowledge.graph")


class KnowledgeGraph:
    """Directed graph of research nodes and source citations."""

    def __init__(self, persistence_path: Path | None = None):
        self._graph: nx.DiGraph = nx.DiGraph()
        self._persistence_path: Path | None = persistence_path
        if persistence_path is not None:
            self.load()

    # ---- mutations ---------------------------------------------------------

    def add_node(self, node_id: str, **attrs):
        self._graph.add_node(node_id, **attrs)
        self._save()

    def add_edge(self, source: str, target: str, **attrs):
        self._graph.add_edge(source, target, **attrs)
        self._save()

    # ---- queries -----------------------------------------------------------

    def query(self, node_id: str) -> dict[str, Any] | None:
        if node_id not in self._graph:
            return None
        return {
            "attrs": dict(self._graph.nodes[node_id]),
            "neighbors": list(self._graph.neighbors(node_id)),
            "predecessors": list(self._graph.predecessors(node_id)),
        }

    def search(self, query: str) -> list[str]:
        q = query.lower()
        return [
            n for n in self._graph.nodes
            if q in n.lower()
            or q in str(self._graph.nodes[n].get("summary", "")).lower()
        ]

    def all_nodes(self) -> list[dict]:
        return [
            {"id": n, **attrs}
            for n, attrs in self._graph.nodes(data=True)
        ]

    def all_edges(self) -> list[dict]:
        return [
            {"source": u, "target": v, **d}
            for u, v, d in self._graph.edges(data=True)
        ]

    def __len__(self) -> int:
        return self._graph.number_of_nodes()

    # ---- persistence -------------------------------------------------------

    def _persistence_path(self) -> Path | None:
        return self._persistence_path

    def _save(self):
        if not self._persistence_path:
            return
        try:
            data = nx.node_link_data(self._graph)
            self._persistence_path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception as e:
            logger.warning("KnowledgeGraph save failed: %s", e)

    def load(self):
        if not self._persistence_path or not self._persistence_path.exists():
            return
        try:
            data = json.loads(self._persistence_path.read_text(encoding="utf-8"))
            self._graph = nx.node_link_graph(data, directed=True, multigraph=False)
            logger.info("KnowledgeGraph loaded: %d nodes, %d edges",
                        self._graph.number_of_nodes(), self._graph.number_of_edges())
        except Exception as e:
            logger.warning("KnowledgeGraph load failed (starting fresh): %s", e)
            self._graph = nx.DiGraph()

    def clear(self):
        self._graph.clear()
        self._save()


# ---------------------------------------------------------------------------
# Singleton with auto-persistence
# ---------------------------------------------------------------------------

from helos.kernel.config import config as _cfg

_graph_path = _cfg.research_path / "knowledge_graph.json"
knowledge_graph = KnowledgeGraph(persistence_path=_graph_path)
