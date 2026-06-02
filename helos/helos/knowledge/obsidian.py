from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.knowledge")

# Regex for Obsidian-style YAML frontmatter
_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
_TAG_RE = re.compile(r"[#@]?(\w+)")


def _parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter from an Obsidian markdown note.

    Returns (metadata_dict, body_without_frontmatter).
    Simple parser — handles flat key: value pairs and list values.
    """
    match = _FRONTMATTER_RE.match(content)
    if not match:
        return {}, content

    raw = match.group(1)
    body = content[match.end():]
    meta: dict[str, Any] = {}

    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" in line:
            key, _, val = line.partition(":")
            key = key.strip()
            val = val.strip().strip("'\"")
            # Handle simple lists: [tag1, tag2]
            if val.startswith("[") and val.endswith("]"):
                inner = val[1:-1]
                meta[key] = [v.strip().strip("'\"") for v in inner.split(",") if v.strip()]
            else:
                meta[key] = val

    return meta, body


def _extract_tags_from_body(body: str) -> list[str]:
    """Extract #tags from markdown body text."""
    return list(set(m.group(1) for m in _TAG_RE.finditer(body) if m.group(1)))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class ObsidianBridge:
    """Bi-directional bridge between Helos and Helena's Obsidian vault.

    Supports:
    - Read/write notes with full frontmatter parsing
    - Sync vault index into ChromaDB for semantic search
    - Detect changes since last sync for incremental indexing
    - Write agent-generated notes back into the vault
    """

    def __init__(self, vault_path: Path | None = None):
        from helos.kernel.config import config
        self.vault_path = vault_path or config.vault_path  # Default to primary Helos vault
        self._index: dict[str, dict] = {}  # path -> {mtime, hash, tags, title}
        self._excalidraw_enabled = True  # Scan for excalidraw files in vault

    # ── basic CRUD ──────────────────────────────────────────────────

    def write_note(self, path: str, content: str,
                   frontmatter: dict[str, Any] | None = None) -> Path:
        """Write a note into the Obsidian vault, optionally with frontmatter."""
        full_path = self.vault_path / path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        if frontmatter:
            fm_lines = ["---"]
            for k, v in frontmatter.items():
                if isinstance(v, list):
                    fm_lines.append(f"{k}: [{', '.join(str(x) for x in v)}]")
                else:
                    fm_lines.append(f"{k}: {v}")
            fm_lines.append("---\n")
            final = "\n".join(fm_lines) + content
        else:
            final = content

        full_path.write_text(final, encoding="utf-8")
        logger.debug("Wrote note: %s", full_path)

        # Auto-commit via shared git module
        try:
            from helos.git import git
            git.auto_commit(agent="scribe", reason=f"vault note: {path}")
        except Exception:
            pass  # Don't fail the write if git is unavailable

        return full_path

    def read_note(self, path: str) -> dict[str, Any] | None:
        """Read a note and return structured data with frontmatter + body."""
        full_path = self.vault_path / path
        if not full_path.exists():
            return None

        raw = full_path.read_text(encoding="utf-8")
        meta, body = _parse_frontmatter(raw)
        title = full_path.stem

        return {
            "path": path,
            "title": title,
            "frontmatter": meta,
            "body": body,
            "tags": meta.get("tags", []) + _extract_tags_from_body(body),
            "modified": datetime.fromtimestamp(
                full_path.stat().st_mtime, tz=timezone.utc
            ).isoformat(),
            "size": full_path.stat().st_size,
        }

    def list_notes(self, subdir: str = "") -> list[Path]:
        """List all markdown notes in the vault or a subdirectory."""
        search_path = self.vault_path / subdir if subdir else self.vault_path
        if search_path.is_dir():
            return sorted(search_path.rglob("*.md"))
        return []

    def delete_note(self, path: str) -> bool:
        """Delete a note from the vault."""
        full_path = self.vault_path / path
        if full_path.exists():
            full_path.unlink()
            logger.info("Deleted note: %s", full_path)
            return True
        return False

    # ── search & discovery ──────────────────────────────────────────

    def search_notes(self, query: str, limit: int = 10) -> list[dict]:
        """Simple full-text search across vault notes (title + body)."""
        results = []
        query_lower = query.lower()
        for note_path in self.list_notes():
            try:
                raw = note_path.read_text(encoding="utf-8", errors="replace")
                meta, body = _parse_frontmatter(raw)
                title = note_path.stem
                score = 0
                if query_lower in title.lower():
                    score += 3
                if query_lower in body.lower():
                    score += 1
                for tag in meta.get("tags", []):
                    if query_lower in str(tag).lower():
                        score += 2
                if score > 0:
                    rel_path = str(note_path.relative_to(self.vault_path))
                    results.append({
                        "path": rel_path,
                        "title": title,
                        "score": score,
                        "tags": meta.get("tags", []),
                        "preview": body[:200].strip(),
                    })
            except Exception:
                continue
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:limit]

    # ── sync / index ────────────────────────────────────────────────

    def scan_vault(self) -> dict[str, Any]:
        """Full scan of the vault — returns structured metadata for every note."""
        notes = []
        for note_path in self.list_notes():
            try:
                raw = note_path.read_text(encoding="utf-8", errors="replace")
                meta, body = _parse_frontmatter(raw)
                rel_path = str(note_path.relative_to(self.vault_path))
                notes.append({
                    "path": rel_path,
                    "title": note_path.stem,
                    "frontmatter": meta,
                    "tags": meta.get("tags", []) + _extract_tags_from_body(body),
                    "body_preview": body[:300],
                    "size": note_path.stat().st_size,
                    "mtime": note_path.stat().st_mtime,
                })
            except Exception as e:
                logger.warning("Failed to scan %s: %s", note_path, e)

        # Also scan for excalidraw files
        excalidraw_notes = []
        if self._excalidraw_enabled:
            try:
                from helos.thoth.excalidraw_reader import scan_vault_for_excalidraw
                excalidraw_files = scan_vault_for_excalidraw(self.vault_path)
                for ef in excalidraw_files:
                    # Convert excalidraw data to note format
                    all_text = ef.get("all_text", "")
                    connections = ef.get("connections", [])
                    # Build a synthetic note
                    content_lines = [f"# {ef['title']}", ""]
                    for elem in ef.get("text_elements", []):
                        content_lines.append(f"- {elem['text']}")
                    if connections:
                        content_lines.append("")
                        content_lines.append("## Connections")
                        for conn in connections:
                            label = f" ({conn['label']})" if conn.get("label") else ""
                            content_lines.append(f"- {conn.get('from', '?')} → {conn.get('to', '?')}{label}")

                    excalidraw_notes.append({
                        "path": ef.get("file_path", ef["title"]),
                        "title": ef["title"],
                        "frontmatter": {"type": "excalidraw", "tags": ["excalidraw", "diagram"]},
                        "tags": ["excalidraw", "diagram"],
                        "body_preview": all_text[:300],
                        "size": len(all_text),
                        "mtime": 0,
                        "excalidraw": True,
                        "element_count": ef.get("element_count", 0),
                        "connection_count": len(connections),
                    })
            except Exception as e:
                logger.warning("Excalidraw scan failed: %s", e)

        return {
            "total_notes": len(notes),
            "total_excalidraw": len(excalidraw_notes),
            "vault_path": str(self.vault_path),
            "scanned_at": _now(),
            "notes": notes,
            "excalidraw": excalidraw_notes,
        }

    def index_to_chromadb(self, collection_name: str | None = None) -> dict[str, Any]:
        """Index all vault notes into ChromaDB for semantic search.

        Stores each note as a document with its path, title, tags, and body
        so that AgentCortex recall() can search across vault knowledge.
        """
        try:
            import chromadb
        except ImportError:
            return {"status": "error", "reason": "chromadb not installed"}

        from helos.kernel.config import config
        client = chromadb.PersistentClient(path=str(config.helos_home / ".chromadb"))
        coll_name = collection_name or config.memory_obsidian_collection

        collection = client.get_or_create_collection(
            name=coll_name,
            metadata={"hnsw:space": "cosine"},
        )

        indexed = 0
        for note_path in self.list_notes():
            try:
                raw = note_path.read_text(encoding="utf-8", errors="replace")
                meta, body = _parse_frontmatter(raw)
                tags = meta.get("tags", []) + _extract_tags_from_body(body)
                title = note_path.stem
                rel_path = str(note_path.relative_to(self.vault_path))

                doc = f"# {title}\n\nPath: {rel_path}\nTags: {', '.join(tags)}\n\n{body}"
                doc_id = f"obsidian::{rel_path}"

                # Upsert: delete old then add
                try:
                    collection.delete(ids=[doc_id])
                except Exception:
                    pass

                collection.add(
                    documents=[doc],
                    metadatas=[{
                        "source": "obsidian",
                        "path": rel_path,
                        "tags": ",".join(tags),
                        "title": title,
                    }],
                    ids=[doc_id],
                )
                indexed += 1
            except Exception as e:
                logger.warning("Failed to index %s: %s", note_path, e)

        logger.info("Indexed %d/%d notes into ChromaDB collection '%s'",
                     indexed, len(self.list_notes()), coll_name)
        return {"status": "ok", "indexed": indexed, "collection": coll_name}

    def sync(self) -> dict[str, Any]:
        """Full vault sync — scan + index into ChromaDB."""
        logger.info("Vault sync triggered for %s", self.vault_path)
        scan = self.scan_vault()
        index = self.index_to_chromadb()
        return {
            "status": "synced",
            "notes_found": scan["total_notes"],
            "notes_indexed": index.get("indexed", 0),
            "collection": index.get("collection", ""),
            "synced_at": _now(),
        }
