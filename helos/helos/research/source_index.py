"""ResearchSourceIndex — deduplicated global registry of every source.

Tracks URL, title, topic, status, and which research note it was used in.
All research goes through this index so the system has a single source of
truth about what has been seen, scraped, and incorporated.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.research.source_index")

SOURCE_STATUS = [
    "new",          # discovered but not yet scraped
    "scraped",      # content fetched
    "synthesized",  # included in a synthesis pass
    "incorporated", # written into a vault note / knowledge graph
    "archived",     # associated research note has been archived
    "stale",        # determined to be no longer relevant
]


class ResearchSourceIndex:
    """SQLite-backed index of all research sources encountered."""

    def __init__(self, db_path: str | Path | None = None):
        if db_path is None:
            from helos.kernel.config import config
            db_path = config.helos_home / ".helos" / "research_sources.db"
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._init_db()

    # ── connection management ────────────────────────────────────────

    @property
    def _conn(self) -> sqlite3.Connection:
        if not hasattr(self._local, "conn") or self._local.conn is None:
            self._local.conn = sqlite3.connect(str(self._db_path))
            self._local.conn.row_factory = sqlite3.Row
            self._local.conn.execute("PRAGMA journal_mode=WAL")
            self._local.conn.execute("PRAGMA synchronous=NORMAL")
        return self._local.conn

    def _init_db(self):
        with self._conn as c:
            c.executescript("""
                CREATE TABLE IF NOT EXISTS sources (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    url_hash    TEXT NOT NULL UNIQUE,
                    url         TEXT NOT NULL,
                    title       TEXT DEFAULT '',
                    topic       TEXT DEFAULT 'general',
                    status      TEXT DEFAULT 'new'
                                CHECK(status IN ('new','scraped','synthesized',
                                                 'incorporated','archived','stale')),
                    first_seen  TEXT NOT NULL DEFAULT (datetime('now')),
                    last_seen   TEXT NOT NULL DEFAULT (datetime('now')),
                    note_path   TEXT DEFAULT '',
                    content_hash TEXT DEFAULT '',
                    metadata    TEXT DEFAULT '{}'
                );
                CREATE INDEX IF NOT EXISTS idx_sources_topic   ON sources(topic);
                CREATE INDEX IF NOT EXISTS idx_sources_status  ON sources(status);
                CREATE INDEX IF NOT EXISTS idx_sources_url_hash ON sources(url_hash);
            """)

    # ── core operations ──────────────────────────────────────────────

    def _url_hash(self, url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    def has_source(self, url: str) -> bool:
        """Check if a URL has been seen before."""
        h = self._url_hash(url)
        row = self._conn.execute(
            "SELECT 1 FROM sources WHERE url_hash = ?", (h,)
        ).fetchone()
        return row is not None

    def register(self, url: str, title: str = "", topic: str = "general",
                 note_path: str = "") -> int:
        """Register a source.  Returns its id (existing or new)."""
        h = self._url_hash(url)
        existing = self._conn.execute(
            "SELECT id, status FROM sources WHERE url_hash = ?", (h,)
        ).fetchone()
        if existing:
            self._conn.execute(
                "UPDATE sources SET last_seen = datetime('now'), title = ?, note_path = ? "
                "WHERE url_hash = ?",
                (title or existing["title"], note_path or "", h),
            )
            self._conn.commit()
            return existing["id"]

        self._conn.execute(
            "INSERT INTO sources (url_hash, url, title, topic, note_path) "
            "VALUES (?, ?, ?, ?, ?)",
            (h, url, title, topic, note_path),
        )
        self._conn.commit()
        return self._conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def register_batch(self, sources: list[dict], topic: str = "general",
                       note_path: str = "") -> list[int]:
        """Register multiple sources at once."""
        ids = []
        for s in sources:
            ids.append(self.register(
                url=s.get("url", s.get("href", "")),
                title=s.get("title", s.get("snippet", ""))[:200],
                topic=topic,
                note_path=note_path,
            ))
        return ids

    def set_status(self, source_id: int, status: str):
        """Update the status of a source."""
        assert status in SOURCE_STATUS, f"Invalid status: {status}"
        with self._conn:
            self._conn.execute(
                "UPDATE sources SET status = ?, last_seen = datetime('now') WHERE id = ?",
                (status, source_id),
            )

    def get_unincorporated(self, topic: str | None = None) -> list[dict]:
        """Get sources not yet incorporated."""
        if topic:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE topic = ? AND status IN ('new','scraped','synthesized')",
                (topic,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE status IN ('new','scraped','synthesized')"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_by_topic(self, topic: str) -> list[dict]:
        """Get all sources for a topic."""
        rows = self._conn.execute(
            "SELECT * FROM sources WHERE topic = ? ORDER BY last_seen DESC", (topic,)
        ).fetchall()
        return [dict(r) for r in rows]

    def filter_new(self, urls: list[str]) -> list[str]:
        """Return only URLs that have NOT been seen before."""
        return [u for u in urls if not self.has_source(u)]

    def get_incorporated_urls(self, topic: str | None = None) -> set[str]:
        """Return set of URLs that have status 'incorporated'."""
        if topic:
            rows = self._conn.execute(
                "SELECT url FROM sources WHERE topic = ? AND status = 'incorporated'",
                (topic,),
            )
        else:
            rows = self._conn.execute(
                "SELECT url FROM sources WHERE status = 'incorporated'"
            )
        return {r["url"] for r in rows.fetchall()}

    def mark_incorporated(self, source_id: int, note_path: str = ""):
        """Mark a source as fully incorporated."""
        with self._conn:
            self._conn.execute(
                "UPDATE sources SET status = 'incorporated', note_path = ?, "
                "last_seen = datetime('now') WHERE id = ?",
                (note_path, source_id),
            )

    def mark_archived(self, topic: str, note_path: str = ""):
        """Mark all sources for a note path as archived."""
        with self._conn:
            self._conn.execute(
                "UPDATE sources SET status = 'archived', last_seen = datetime('now') "
                "WHERE note_path = ? OR topic = ?",
                (note_path, topic),
        )

    def get_stale(self, cutoff_days: int = 30,
                  topic: str | None = None) -> list[dict]:
        """Get sources whose associated note hasn't been updated recently."""
        if topic:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE topic = ? "
                "AND last_seen < datetime('now', ?)",
                (topic, f"-{cutoff_days} days"),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE last_seen < datetime('now', ?)",
                (f"-{cutoff_days} days",),
            ).fetchall()
        return [dict(r) for r in rows]

    # ── topic management ─────────────────────────────────────────────

    def list_topics(self) -> list[dict]:
        """List all topics with source counts and last activity."""
        rows = self._conn.execute(
            "SELECT topic, COUNT(*) as total, "
            "SUM(CASE WHEN status = 'incorporated' THEN 1 ELSE 0 END) as incorporated, "
            "MAX(last_seen) as last_active "
            "FROM sources GROUP BY topic ORDER BY last_active DESC"
        ).fetchall()
        return [dict(r) for r in rows]

    # ─── enrichment ──────────────────────────────────────────────────

    def get_topic_summary(self, topic: str) -> dict[str, Any]:
        """Get a summary of all research on a topic."""
        sources = self.get_by_topic(topic)
        incorporated = [s for s in sources if s["status"] == "incorporated"]
        unincorporated = [s for s in sources if s["status"]
                          in ("new", "scraped", "synthesized")]
        return {
            "topic": topic,
            "total_sources": len(sources),
            "incorporated": len(incorporated),
            "unincorporated": len(unincorporated),
            "archived": sum(1 for s in sources if s["status"] == "archived"),
            "last_active": max((s["last_seen"] for s in sources), default=""),
            "note_paths": list(set(s["note_path"] for s in sources if s["note_path"])),
            "urls": [s["url"] for s in incorporated],
        }

    # ─── stats ───────────────────────────────────────────────────────

    def stats(self) -> dict:
        """Global statistics."""
        total = self._conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        by_status = self._conn.execute(
            "SELECT status, COUNT(*) as cnt FROM sources GROUP BY status"
        ).fetchall()
        return {
            "total_sources": total,
            "by_status": {r["status"]: r["cnt"] for r in by_status},
            "topics": self.list_topics(),
        }

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


# Singleton
_index: ResearchSourceIndex | None = None


def get_source_index() -> ResearchSourceIndex:
    global _index
    if _index is None:
        _index = ResearchSourceIndex()
    return _index
