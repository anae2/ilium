"""
Graphiti → Obsidian Reflection Layer.

Reads from Graphiti (the knowledge backend) and writes formatted markdown
to the Obsidian vault for Helen's UI. Graphiti is the source of truth;
Obsidian is a read-optimized reflection.

Usage:
    from helos.knowledge.graphiti_to_obsidian import GraphitiToObsidian
    reflector = GraphitiToObsidian()
    await reflector.reflect_search("Enochian")           # Write search results note
    await reflector.reflect_entity("entity-uuid")         # Write entity detail note
    await reflector.reflect_timeline("entity-uuid")       # Write timeline note
    await reflector.reflect_full_sync()                   # Sync all recent knowledge
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("helos.graphiti_to_obsidian")


class GraphitiToObsidian:
    """
    Reflects Graphiti knowledge graph content into Obsidian vault notes.
    
    Directory structure in vault:
        Knowledge/
        ├── Index.md                    # Master index of all knowledge
        ├── Entities/
        │   ├── <entity-name>.md        # Per-entity detail pages
        │   └── ...
        ├── Topics/
        │   ├── <topic-name>.md         # Per-topic synthesis pages
        │   └── ...
        └── Timeline/
            └── <date>.md               # Daily knowledge timeline
    """

    def __init__(self, vault_path: str | Path | None = None, graphiti_url: str | None = None):
        self.vault_path = Path(vault_path) if vault_path else self._default_vault_path()
        self.graphiti_url = graphiti_url or "http://localhost:3100"

    def _default_vault_path(self) -> Path:
        """Default to the Ilium Vault."""
        return Path("C:/Ilium/Ilium Vault")

    def _knowledge_dir(self) -> Path:
        d = self.vault_path / "Knowledge"
        d.mkdir(parents=True, exist_ok=True)
        return d

    async def reflect_search(self, query: str, results: list[dict] | None = None) -> Path:
        """
        Write a search results note to the vault.
        
        Args:
            query: The search query
            results: Pre-fetched results (if None, queries Graphiti)
            
        Returns:
            Path to the created note
        """
        if results is None:
            results = await self._search_graphiti(query)

        safe_name = query.replace(" ", "_").replace("/", "_")[:60]
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        note_path = self._knowledge_dir() / "Topics" / f"search_{safe_name}_{timestamp}.md"
        note_path.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            f"# Search: {query}",
            f"",
            f"> Generated: {datetime.now(timezone.utc).isoformat()}",
            f"> Source: Graphiti Knowledge Graph",
            f"",
            f"## Results ({len(results)})",
            f"",
        ]

        for i, r in enumerate(results, 1):
            fact = r.get("fact", "No content")
            valid_at = r.get("valid_at", "")
            source = r.get("source", "unknown")
            lines.append(f"### {i}. {fact[:80]}")
            lines.append(f"- **Fact:** {fact}")
            if valid_at:
                lines.append(f"- **Valid:** {valid_at}")
            lines.append(f"- **Source:** {source}")
            lines.append("")

        lines.append("---")
        lines.append(f"*Reflected from Graphiti by Helos*")

        note_path.write_text("\n".join(lines), encoding="utf-8")
        logger.info(f"Wrote search reflection: {note_path}")
        return note_path

    async def reflect_entity(self, entity_id: str, entity_data: dict | None = None) -> Path:
        """
        Write an entity detail page to the vault.
        
        Args:
            entity_id: Graphiti entity UUID
            entity_data: Pre-fetched entity data (if None, queries Graphiti)
            
        Returns:
            Path to the created note
        """
        if entity_data is None:
            # Search for the entity by ID
            results = await self._search_graphiti(entity_id, num_results=5)
            entity_data = results[0] if results else {"fact": entity_id}

        name = entity_data.get("fact", entity_id)[:60].replace(" ", "_").replace("/", "_")
        note_path = self._knowledge_dir() / "Entities" / f"{name}.md"
        note_path.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            f"# {entity_data.get('fact', entity_id)}",
            f"",
            f"> Entity ID: `{entity_id}`",
            f"> Reflected: {datetime.now(timezone.utc).isoformat()}",
            f"",
        ]

        if entity_data.get("valid_at"):
            lines.append(f"- **Valid Since:** {entity_data['valid_at']}")
        if entity_data.get("source"):
            lines.append(f"- **Source:** {entity_data['source']}")
        if entity_data.get("source_description"):
            lines.append(f"- **Source Description:** {entity_data['source_description']}")

        lines.append("")
        lines.append("---")
        lines.append("*Reflected from Graphiti by Helos*")

        note_path.write_text("\n".join(lines), encoding="utf-8")
        logger.info(f"Wrote entity reflection: {note_path}")
        return note_path

    async def reflect_timeline(
        self,
        entity_ids: list[str] | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> Path:
        """
        Write a timeline note to the vault.
        
        Args:
            entity_ids: Entity IDs to filter by
            start_time: Start ISO timestamp
            end_time: End ISO timestamp
            
        Returns:
            Path to the created note
        """
        timeline = await self._timeline_graphiti(entity_ids, start_time, end_time)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
        note_path = self._knowledge_dir() / "Timeline" / f"timeline_{timestamp}.md"
        note_path.parent.mkdir(parents=True, exist_ok=True)

        lines = [
            f"# Knowledge Timeline",
            f"",
            f"> Generated: {datetime.now(timezone.utc).isoformat()}",
            f"> Source: Graphiti Knowledge Graph",
            f"",
        ]

        if start_time:
            lines.append(f"- **From:** {start_time}")
        if end_time:
            lines.append(f"- **To:** {end_time}")
        if entity_ids:
            lines.append(f"- **Entities:** {', '.join(entity_ids)}")

        lines.append("")
        lines.append(f"## Timeline ({len(timeline)} facts)")
        lines.append("")

        for item in timeline:
            valid_at = item.get("valid_at", "unknown")
            fact = item.get("fact", "No content")
            source = item.get("source", "unknown")
            lines.append(f"### {valid_at}")
            lines.append(f"{fact}")
            lines.append(f"*{source}*")
            lines.append("")

        lines.append("---")
        lines.append("*Reflected from Graphiti by Helos*")

        note_path.write_text("\n".join(lines), encoding="utf-8")
        logger.info(f"Wrote timeline reflection: {note_path}")
        return note_path

    async def reflect_full_sync(self, max_entities: int = 50) -> list[Path]:
        """
        Full sync: reflect recent knowledge from Graphiti into the vault.
        
        This is the main entry point for keeping the Obsidian vault in sync
        with the Graphiti knowledge base.
        
        Args:
            max_entities: Maximum number of entities to reflect
            
        Returns:
            List of paths to created/updated notes
        """
        written = []

        # 1. Write/update the master index
        index_path = await self._write_master_index(max_entities)
        if index_path:
            written.append(index_path)

        # 2. Search for recent topics and write topic pages
        recent_topics = await self._search_graphiti("*", num_results=max_entities)
        for result in recent_topics:
            entity_id = result.get("uuid", "")
            if entity_id:
                try:
                    p = await self.reflect_entity(entity_id, result)
                    written.append(p)
                except Exception as e:
                    logger.warning(f"Failed to reflect entity {entity_id}: {e}")

        logger.info(f"Full sync complete: {len(written)} notes written to vault")
        return written

    async def _write_master_index(self, max_entities: int = 50) -> Path | None:
        """Write the master Knowledge Index note."""
        try:
            results = await self._search_graphiti("*", num_results=max_entities)
            index_path = self._knowledge_dir() / "Index.md"

            lines = [
                "# Knowledge Index",
                "",
                f"> Last synced: {datetime.now(timezone.utc).isoformat()}",
                f"> Source: Graphiti Knowledge Graph",
                "",
                "## Topics",
                "",
            ]

            seen_topics = set()
            for r in results:
                fact = r.get("fact", "")[:60]
                if fact and fact not in seen_topics:
                    safe_name = fact.replace(" ", "_").replace("/", "_")[:40]
                    lines.append(f"- [[{safe_name}]] — {fact}")
                    seen_topics.add(fact)

            lines.append("")
            lines.append("---")
            lines.append(f"*Auto-reflected from Graphiti by Helos — {len(results)} facts indexed*")

            index_path.write_text("\n".join(lines), encoding="utf-8")
            return index_path
        except Exception as e:
            logger.error(f"Failed to write master index: {e}")
            return None

    # ── Graphiti HTTP Helpers ──────────────────────────────────────────

    async def _search_graphiti(self, query: str, num_results: int = 10) -> list[dict]:
        import urllib.request
        import urllib.error
        url = f"{self.graphiti_url}/search"
        body = json.dumps({"query": query, "entity_types": [], "num_results": num_results}).encode()
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                return data.get("results", [])
        except Exception as e:
            logger.warning(f"Graphiti search failed: {e}")
            return []

    async def _timeline_graphiti(
        self,
        entity_ids: list[str] | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
    ) -> list[dict]:
        import urllib.request
        import urllib.error
        url = f"{self.graphiti_url}/timeline"
        payload = {"entity_ids": entity_ids or [], "num_results": 50}
        if start_time:
            payload["start_time"] = start_time
        if end_time:
            payload["end_time"] = end_time
        body = json.dumps(payload).encode()
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                return data.get("timeline", [])
        except Exception as e:
            logger.warning(f"Graphiti timeline failed: {e}")
            return []


# ── Module-level singleton ───────────────────────────────────────────────

_reflector: GraphitiToObsidian | None = None


def get_reflector() -> GraphitiToObsidian:
    """Get or create the module-level GraphitiToObsidian singleton."""
    global _reflector
    if _reflector is None:
        _reflector = GraphitiToObsidian()
    return _reflector
