"""
Graphiti Knowledge Graph client for Helos.

This is the primary knowledge backend. All agent knowledge operations
(search, store, timeline) go through Graphiti. The Obsidian vault is
a read-optimized reflection for Helen's UI — Graphiti is the source of truth.

Usage:
    from helos.knowledge.graphiti_client import GraphitiClient
    kg = GraphitiClient()
    await kg.initialize()
    results = await kg.search("Enochian Aethyrs")
    await kg.remember("Thoth researched...", source="thoth")
    timeline = await kg.timeline(entity_ids=["..."])
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any, Optional
from pathlib import Path

logger = logging.getLogger("helos.graphiti")

# Default to localhost:3100 (Graphiti service)
GRAPHITI_URL = os.getenv("GRAPHITI_URL", "http://localhost:3100")


class GraphitiClient:
    """
    Synchronous HTTP client for the Graphiti Knowledge Graph service.
    
    All knowledge operations (search, remember, timeline) are routed
    through Graphiti as the single source of truth.
    """

    def __init__(self, base_url: str = GRAPHITI_URL):
        self.base_url = base_url.rstrip("/")
        self._healthy = None  # Cache health status

    async def initialize(self) -> bool:
        """Test connection to the Graphiti service."""
        import urllib.request
        import urllib.error
        try:
            req = urllib.request.urlopen(f"{self.base_url}/health", timeout=5)
            data = json.loads(req.read().decode())
            self._healthy = data.get("status") in ("healthy", "mock")
            backend = data.get("backend", "unknown")
            is_mock = data.get("mock", True)
            logger.info(f"Graphiti connected: backend={backend}, mock={is_mock}")
            return self._healthy
        except Exception as e:
            logger.warning(f"Graphiti connection failed: {e}")
            self._healthy = False
            return False

    @property
    def healthy(self) -> bool:
        return self._healthy is True

    async def search(
        self,
        query: str,
        entity_types: list[str] | None = None,
        num_results: int = 10,
    ) -> list[dict]:
        """
        Search the knowledge graph using semantic + BM25 + graph traversal.
        
        Args:
            query: Natural language search query
            entity_types: Optional list of entity types to filter by
            num_results: Maximum results to return
            
        Returns:
            List of result dicts with uuid, fact, valid_at, source, etc.
        """
        return await self._post("/search", {
            "query": query,
            "entity_types": entity_types or [],
            "num_results": num_results,
        }, "results") or []

    async def remember(
        self,
        content: str,
        source: str = "helos",
        source_description: str = "",
        episode_type: str = "text",
        entity_types: list[str] | None = None,
        reference_time: datetime | None = None,
    ) -> str:
        """
        Store a new episode and extracted entities in the knowledge graph.
        
        This is the primary way agents persist knowledge. The content is
        automatically processed to extract entities and relationships.
        
        Args:
            content: The knowledge content to store
            source: Source identifier (e.g., "thoth", "ptah", "helos")
            source_description: Human-readable source description
            episode_type: Type of episode (text, message, tool_result, etc.)
            entity_types: Optional entity types to focus extraction on
            reference_time: Optional timestamp for the episode
            
        Returns:
            Episode UUID string
        """
        payload = {
            "content": content,
            "source": source,
            "source_description": source_description or f"Helos {source} episode",
            "episode_type": episode_type,
            "entity_types": entity_types or [],
        }
        if reference_time:
            payload["reference_time"] = reference_time.isoformat()

        result = await self._post("/remember", payload, "episode_id")
        return result or "unknown"

    async def timeline(
        self,
        entity_ids: list[str] | None = None,
        start_time: datetime | None = None,
        end_time: datetime | None = None,
        num_results: int = 20,
    ) -> list[dict]:
        """
        Retrieve temporal sequences of facts and entity changes.
        
        Args:
            entity_ids: Filter by specific entity IDs
            start_time: Start of time range
            end_time: End of time range
            num_results: Maximum results
            
        Returns:
            Chronological list of facts with timestamps
        """
        payload = {
            "entity_ids": entity_ids or [],
            "num_results": num_results,
        }
        if start_time:
            payload["start_time"] = start_time.isoformat()
        if end_time:
            payload["end_time"] = end_time.isoformat()

        return await self._post("/timeline", payload, "timeline") or []

    async def status(self) -> dict:
        """Get Graphiti service status."""
        return await self._get("/health") or {"status": "unreachable"}

    # ── HTTP Helpers ───────────────────────────────────────────────────

    async def _get(self, path: str) -> dict | None:
        import urllib.request
        import urllib.error
        url = self.base_url + path
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            logger.error(f"Graphiti GET {path} failed: {e}")
            return None

    async def _post(self, path: str, data: dict, result_key: str = None) -> Any:
        import urllib.request
        import urllib.error
        url = self.base_url + path
        try:
            body = json.dumps(data).encode("utf-8")
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read().decode("utf-8"))
                if result_key:
                    return result.get(result_key)
                return result
        except Exception as e:
            logger.error(f"Graphiti POST {path} failed: {e}")
            return None


# ── Module-level singleton ───────────────────────────────────────────────

_graphiti_client: GraphitiClient | None = None


def get_graphiti_client() -> GraphitiClient:
    """Get or create the module-level GraphitiClient singleton."""
    global _graphiti_client
    if _graphiti_client is None:
        _graphiti_client = GraphitiClient()
    return _graphiti_client
