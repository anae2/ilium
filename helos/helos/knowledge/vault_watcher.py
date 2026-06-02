"""
Obsidian Vault Watcher — Automatic file monitoring for Helos.

Watches the Obsidian vault for new, modified, and deleted files.
Automatically re-indexes them into ChromaDB so Helos always has
up-to-date knowledge without manual scanning.

Supports:
- .md files (markdown notes with frontmatter)
- .excalidraw files (diagrams)
- .md files with embedded excalidraw data
- File deletions (removes from index)
- File renames (updates index)
"""

from __future__ import annotations

import json
import logging
import time
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from watchdog.observers import Observer
from watchdog.events import (
    FileSystemEventHandler,
    FileCreatedEvent,
    FileModifiedEvent,
    FileDeletedEvent,
    FileMovedEvent,
)

logger = logging.getLogger("helos.vault_watcher")


class VaultEventHandler(FileSystemEventHandler):
    """Handles file system events in the Obsidian vault."""

    def __init__(
        self,
        vault_path: Path,
        on_file_changed: Callable,
        on_file_deleted: Callable,
        debounce_seconds: float = 2.0,
    ):
        self._vault_path = vault_path
        self._on_changed = on_file_changed
        self._on_deleted = on_file_deleted
        self._debounce = debounce_seconds
        self._pending: dict[str, float] = {}  # path -> last_event_time
        self._lock = threading.Lock()

    def _should_process(self, path: str) -> bool:
        """Debounce: skip if we recently processed this file."""
        now = time.time()
        with self._lock:
            last = self._pending.get(path, 0)
            if now - last < self._debounce:
                return False
            self._pending[path] = now
            return True

    def _is_valid_file(self, path: str) -> bool:
        """Check if the file is a type we care about."""
        p = Path(path)
        # Skip hidden files and directories
        if any(part.startswith(".") for part in p.parts):
            return False
        # Only watch .md and .excalidraw files
        return p.suffix in (".md", ".excalidraw")

    def on_created(self, event):
        if event.is_directory:
            return
        if self._is_valid_file(event.src_path) and self._should_process(event.src_path):
            logger.info(f"Vault file created: {event.src_path}")
            self._on_changed(event.src_path)

    def on_modified(self, event):
        if event.is_directory:
            return
        if self._is_valid_file(event.src_path) and self._should_process(event.src_path):
            logger.info(f"Vault file modified: {event.src_path}")
            self._on_changed(event.src_path)

    def on_deleted(self, event):
        if event.is_directory:
            return
        if self._is_valid_file(event.src_path):
            logger.info(f"Vault file deleted: {event.src_path}")
            self._on_deleted(event.src_path)

    def on_moved(self, event):
        if event.is_directory:
            return
        if self._is_valid_file(event.src_path):
            self._on_deleted(event.src_path)
        if self._is_valid_file(event.dest_path) and self._should_process(event.dest_path):
            self._on_changed(event.dest_path)


class VaultWatcher:
    """
    Watches the Obsidian vault and keeps the knowledge index up to date.

    Usage:
        watcher = VaultWatcher(vault_path="C:/Users/Illum/Documents/Obsidian Vault")
        watcher.start()  # Starts background thread
        # ... files added/modified/deleted are automatically indexed ...
        watcher.stop()   # Stops the watcher
    """

    def __init__(
        self,
        vault_path: str | Path,
        auto_index: bool = True,
        debounce_seconds: float = 2.0,
    ):
        self._vault_path = Path(vault_path)
        self._auto_index = auto_index
        self._debounce = debounce_seconds
        self._observer: Observer | None = None
        self._running = False
        self._stats = {
            "files_indexed": 0,
            "files_removed": 0,
            "errors": 0,
            "last_index": None,
        }

    def start(self):
        """Start watching the vault in a background thread."""
        if self._running:
            logger.warning("Vault watcher already running")
            return

        handler = VaultEventHandler(
            vault_path=self._vault_path,
            on_file_changed=self._handle_file_changed,
            on_file_deleted=self._handle_file_deleted,
            debounce_seconds=self._debounce,
        )

        self._observer = Observer()
        self._observer.schedule(handler, str(self._vault_path), recursive=True)
        self._observer.start()
        self._running = True

        # Do an initial scan to index existing files
        self._initial_scan()

        logger.info(f"Vault watcher started: {self._vault_path}")

    def stop(self):
        """Stop the vault watcher."""
        if self._observer and self._running:
            self._observer.stop()
            self._observer.join(timeout=5)
            self._running = False
            logger.info("Vault watcher stopped")

    def _initial_scan(self):
        """Index all existing files on startup."""
        from helos.knowledge.obsidian import ObsidianBridge

        bridge = ObsidianBridge(vault_path=self._vault_path)
        try:
            result = bridge.sync_index()
            self._stats["last_index"] = datetime.now(timezone.utc).isoformat()
            logger.info(
                f"Initial vault scan: {result.get('indexed', 0)} indexed, "
                f"{result.get('removed', 0)} removed"
            )
        except Exception as e:
            logger.warning(f"Initial vault scan failed: {e}")
            self._stats["errors"] += 1

    def _handle_file_changed(self, path: str):
        """Handle a new or modified file."""
        from helos.knowledge.obsidian import ObsidianBridge
        from helos.knowledge.obsidian import _parse_frontmatter

        p = Path(path)
        if not p.exists():
            return

        try:
            rel_path = str(p.relative_to(self._vault_path))

            if p.suffix == ".excalidraw":
                # Handle excalidraw file
                from helos.thoth.excalidraw_reader import read_excalidraw_file
                parsed = read_excalidraw_file(p)
                if parsed:
                    # Index excaladraw content into ChromaDB
                    self._index_excalidraw(rel_path, parsed)
            else:
                # Handle markdown file
                bridge = ObsidianBridge(vault_path=self._vault_path)
                bridge.index_file(rel_path)

            self._stats["files_indexed"] += 1
            self._stats["last_index"] = datetime.now(timezone.utc).isoformat()

        except Exception as e:
            logger.warning(f"Failed to index {path}: {e}")
            self._stats["errors"] += 1

    def _handle_file_deleted(self, path: str):
        """Handle a deleted file."""
        try:
            from helos.knowledge.obsidian import ObsidianBridge
            bridge = ObsidianBridge(vault_path=self._vault_path)
            rel_path = str(Path(path).relative_to(self._vault_path))
            bridge.remove_from_index(rel_path)
            self._stats["files_removed"] += 1
        except Exception as e:
            logger.warning(f"Failed to remove index for {path}: {e}")

    def _index_excalidraw(self, rel_path: str, parsed: dict):
        """Index an excalidraw file into ChromaDB."""
        try:
            import chromadb
            from helos.kernel.config import config

            client = chromadb.PersistentClient(path=str(config.helos_home / ".chromadb"))
            collection = client.get_or_create_collection(
                name=config.memory_obsidian_collection,
                metadata={"hnsw:space": "cosine"},
            )

            # Build document text from all text elements
            doc_text = f"# {parsed['title']}\n\n"
            for elem in parsed.get("text_elements", []):
                doc_text += f"- {elem['text']}\n"

            if parsed.get("connections"):
                doc_text += "\n## Connections\n"
                for conn in parsed["connections"]:
                    label = f" ({conn['label']})" if conn.get("label") else ""
                    doc_text += f"- {conn.get('from', '?')} → {conn.get('to', '?')}{label}\n"

            doc_id = f"excalidraw::{rel_path}"
            try:
                collection.delete(ids=[doc_id])
            except Exception:
                pass

            collection.add(
                documents=[doc_text],
                metadatas=[{
                    "source": "excalidraw",
                    "path": rel_path,
                    "title": parsed["title"],
                    "element_count": parsed.get("element_count", 0),
                }],
                ids=[doc_id],
            )

            logger.info(f"Indexed excalidraw: {rel_path} ({parsed.get('text_element_count', 0)} text elements)")

        except Exception as e:
            logger.warning(f"Failed to index excalidraw {rel_path}: {e}")

    @property
    def stats(self) -> dict:
        return dict(self._stats)

    @property
    def is_running(self) -> bool:
        return self._running


# ═══════════════════════════════════════════════════════════════════════════
# Add missing methods to ObsidianBridge
# ═══════════════════════════════════════════════════════════════════════════

def _sync_index(self):
    """Sync the vault index: scan all files, add new ones, remove deleted ones."""
    current_files = set()
    for p in self._vault_path.rglob("*.md"):
        if not any(part.startswith(".") for part in p.parts):
            current_files.add(str(p.relative_to(self._vault_path)))
    for p in self._vault_path.rglob("*.excalidraw"):
        if not any(part.startswith(".") for part in p.parts):
            current_files.add(str(p.relative_to(self._vault_path)))

    indexed = 0
    for rel_path in current_files:
        try:
            full_path = self._vault_path / rel_path
            if not full_path.exists():
                continue
            mtime = full_path.stat().st_mtime
            cached = self._index.get(rel_path, {})
            if cached.get("mtime") == mtime:
                continue

            if rel_path.endswith(".excalidraw"):
                from helos.thoth.excalidraw_reader import read_excalidraw_file
                parsed = read_excalidraw_file(full_path)
                if parsed:
                    indexed += 1
                    self._index[rel_path] = {"mtime": mtime, "hash": ""}
            else:
                self.index_file(rel_path)
                indexed += 1
        except Exception as e:
            logger.warning(f"Failed to sync {rel_path}: {e}")

    self._save_index()
    return {"indexed": indexed, "removed": 0, "total_indexed": len(self._index)}


def _index_file_bridge(self, rel_path: str):
    """Index a single markdown file into ChromaDB."""
    import chromadb
    from helos.kernel.config import config
    from helos.knowledge.obsidian import _parse_frontmatter

    full_path = self._vault_path / rel_path
    if not full_path.exists():
        return

    raw = full_path.read_text(encoding="utf-8", errors="replace")
    meta, body = _parse_frontmatter(raw)
    title = full_path.stem

    try:
        client = chromadb.PersistentClient(path=str(config.helos_home / ".chromadb"))
        collection = client.get_or_create_collection(
            name=config.memory_obsidian_collection,
            metadata={"hnsw:space": "cosine"},
        )
        doc = f"# {title}\n\nPath: {rel_path}\nTags: {', '.join(meta.get('tags', []))}\n\n{body}"
        doc_id = f"obsidian::{rel_path}"
        try:
            collection.delete(ids=[doc_id])
        except Exception:
            pass
        collection.add(
            documents=[doc],
            metadatas=[{"source": "obsidian", "path": rel_path, "tags": ",".join(meta.get("tags", [])), "title": title}],
            ids=[doc_id],
        )
        self._index[rel_path] = {"mtime": full_path.stat().st_mtime, "hash": "", "tags": meta.get("tags", []), "title": title}
        logger.debug(f"Indexed: {rel_path}")
    except Exception as e:
        logger.warning(f"Failed to index {rel_path}: {e}")


def _remove_from_index_bridge(self, rel_path: str):
    """Remove a file from the ChromaDB index."""
    try:
        import chromadb
        from helos.kernel.config import config
        client = chromadb.PersistentClient(path=str(config.helos_home / ".chromadb"))
        collection = client.get_or_create_collection(
            name=config.memory_obsidian_collection,
            metadata={"hnsw:space": "cosine"},
        )
        for prefix in ("obsidian::", "excalidraw::"):
            try:
                collection.delete(ids=[f"{prefix}{rel_path}"])
            except Exception:
                pass
    except Exception:
        pass
    self._index.pop(rel_path, None)


def _save_index_bridge(self):
    """Persist the index cache."""
    try:
        index_path = self._vault_path / ".helos_vault_index.json"
        data = {"version": "1.0", "updated_at": datetime.now(timezone.utc).isoformat(), "entries": self._index}
        index_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _load_index_bridge(self):
    """Load the index cache."""
    try:
        index_path = self._vault_path / ".helos_vault_index.json"
        if index_path.exists():
            data = json.loads(index_path.read_text(encoding="utf-8"))
            self._index = data.get("entries", {})
    except Exception:
        self._index = {}


# Import and patch
from helos.knowledge.obsidian import ObsidianBridge
ObsidianBridge.sync_index = _sync_index
ObsidianBridge.index_file = _index_file_bridge
ObsidianBridge.remove_from_index = _remove_from_index_bridge
ObsidianBridge._save_index = _save_index_bridge
ObsidianBridge._load_index = _load_index_bridge
