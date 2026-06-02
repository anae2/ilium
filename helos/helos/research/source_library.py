"""
Source Library — enhanced source index with quality scoring, study tracking,
Memory Module integration, and time-travel support.

Replaces the basic ResearchSourceIndex with a full source lifecycle management
system that integrates with MemoryModule, Graphiti, and the event system.

Key additions over ResearchSourceIndex:
  - Quality scoring (authority, depth, freshness, citations, technical)
  - Study progress tracking (reads, notes, quotes, extracts)
  - MemoryModule integration (all operations emit memory events)
  - Graphiti timeline support (source history as temporal chain)
  - Source collections/lists (curated groups of sources)
  - Re-ranking based on accumulated study data
  - Full-text excerpts and annotations per source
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

logger = logging.getLogger("helos.research.source_library")


# ── Quality Scoring ─────────────────────────────────────────────────────────

QUALITY_WEIGHTS = {
    "authority": 0.30,
    "depth": 0.25,
    "freshness": 0.20,
    "citations": 0.15,
    "technical": 0.10,
}

SOURCE_STATUS = [
    "discovered",     # found but not yet evaluated
    "queued",         # queued for scraping
    "scraped",        # content fetched
    "reading",        # actively being read/analyzed
    "studied",        # deep analysis complete
    "incorporated",   # written into vault / knowledge graph
    "archived",       # no longer active
    "superseded",     # replaced by a newer/better source
]

STUDY_STATUS = [
    "unread",         # never opened
    "skimmed",        # quickly scanned
    "partial",        # partially read
    "read",           # fully read
    "annotated",      # read with notes/highlights
    "mastered",       # deeply analyzed and cross-referenced
]


class SourceQualityScorer:
    """Scores sources on a 0.0-1.0 scale using weighted multi-factor analysis."""

    @staticmethod
    def score_authority(url: str, title: str = "", metadata: dict | None = None) -> float:
        """Score source authority based on domain, venue, author."""
        url_lower = url.lower()
        score = 0.5  # default

        # Academic/high-authority domains
        if any(d in url_lower for d in [".edu/", "arxiv.org", "doi.org", "semanticscholar"]):
            score = 0.9
        elif any(d in url_lower for d in ["github.com", "gitlab.com"]):
            score = 0.8
        elif any(d in url_lower for d in ["docs.", "documentation"]):
            score = 0.75
        elif "medium.com" in url_lower or "substack.com" in url_lower:
            score = 0.55
        elif any(d in url_lower for d in ["wikipedia.org", "wiki"]):
            score = 0.7
        elif any(d in url_lower for d in ["news.", "blog."]):
            score = 0.4

        # Boost for known high-quality venues
        if metadata:
            venue = metadata.get("venue", "").lower()
            if venue in ["nature", "science", "ieee", "acm", "neurips", "icml", "iclr"]:
                score = min(1.0, score + 0.2)
            authors = metadata.get("authors", [])
            if len(authors) > 0:
                score = min(1.0, score + 0.05)

        return min(1.0, max(0.0, score))

    @staticmethod
    def score_depth(content: str = "", metadata: dict | None = None) -> float:
        """Score content depth based on length, structure, detail."""
        if not content:
            return 0.3  # unknown — moderate

        length = len(content)
        # Word count estimates
        words = len(content.split())

        if words > 10000:
            score = 0.95
        elif words > 5000:
            score = 0.85
        elif words > 2000:
            score = 0.7
        elif words > 500:
            score = 0.5
        else:
            score = 0.3

        # Structural indicators
        headers = content.count("\n#") + content.count("\n##")
        if headers > 5:
            score = min(1.0, score + 0.1)
        if "\n```" in content or "def " in content or "class " in content:
            score = min(1.0, score + 0.1)  # code blocks indicate detail

        return min(1.0, max(0.0, score))

    @staticmethod
    def score_freshness(date_str: str = "", metadata: dict | None = None) -> float:
        """Score recency. More recent = higher score."""
        if not date_str:
            return 0.5  # unknown

        try:
            if "T" in date_str:
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            else:
                dt = datetime.strptime(date_str[:19], "%Y-%m-%d %H:%M:%S")
                dt = dt.replace(tzinfo=timezone.utc)

            now = datetime.now(timezone.utc)
            age_days = (now - dt).days

            if age_days < 30:
                return 1.0
            elif age_days < 90:
                return 0.9
            elif age_days < 365:
                return 0.75
            elif age_days < 730:
                return 0.55
            else:
                return max(0.2, 0.55 - (age_days - 730) / 3650)
        except Exception:
            return 0.5

    @staticmethod
    def score_citations(url: str = "", metadata: dict | None = None) -> float:
        """Score based on citation count or reference quality."""
        if not metadata:
            return 0.5

        cite_count = metadata.get("citation_count", 0)
        if cite_count > 100:
            return 1.0
        elif cite_count > 50:
            return 0.9
        elif cite_count > 20:
            return 0.75
        elif cite_count > 5:
            return 0.6
        elif cite_count > 0:
            return 0.45

        ref_count = metadata.get("reference_count", 0)
        if ref_count > 50:
            return 0.8
        elif ref_count > 20:
            return 0.7
        elif ref_count > 5:
            return 0.55

        return 0.4

    @staticmethod
    def score_technical(content: str = "", metadata: dict | None = None) -> float:
        """Score technical detail level."""
        if not content:
            return 0.3

        score = 0.3

        # Code indicators
        if "```" in content:
            score += 0.2
        if any(kw in content for kw in ["def ", "class ", "import ", "function", "const "]):
            score += 0.15

        # Data tables
        if "|" in content and "---" in content:
            score += 0.1

        # Methodology sections
        if any(kw in content.lower() for kw in ["methodology", "implementation", "architecture", "benchmark"]):
            score += 0.15

        # API docs
        if any(kw in content for kw in ["GET ", "POST ", "endpoint", "parameter", "returns"]):
            score += 0.1

        return min(1.0, score)

    @classmethod
    def compute(cls, url: str = "", title: str = "", content: str = "",
                date_str: str = "", metadata: dict | None = None) -> dict:
        """Compute full quality breakdown."""
        scores = {
            "authority": cls.score_authority(url, title, metadata),
            "depth": cls.score_depth(content, metadata),
            "freshness": cls.score_freshness(date_str, metadata),
            "citations": cls.score_citations(url, metadata),
            "technical": cls.score_technical(content, metadata),
        }
        composite = sum(scores[k] * QUALITY_WEIGHTS[k] for k in scores)
        return {
            "composite": round(composite, 3),
            "factors": {k: round(v, 3) for k, v in scores.items()},
            "tier": cls._tier(composite),
        }

    @staticmethod
    def _tier(score: float) -> str:
        if score >= 0.8:
            return "S"
        elif score >= 0.65:
            return "A"
        elif score >= 0.5:
            return "B"
        elif score >= 0.35:
            return "C"
        return "D"


# ── Source Library ───────────────────────────────────────────────────────────

class SourceLibrary:
    """
    Central source management system for all research operations.

    Every research mode (scan, deep, focused, meta, etc.) registers sources here.
    The library tracks:
      - Quality scores (auto-computed on registration)
      - Study progress (unread → skimmed → partial → read → annotated → mastered)
      - Memory references (Graphiti episode IDs for time-travel)
      - Content excerpts (user notes, key quotes, AI extracts)
      - Collections (curated source lists per topic/project)

    All mutations emit MemoryModule events for consolidation and audit.
    """

    def __init__(self, db_path: str | Path | None = None):
        if db_path is None:
            try:
                from helos.kernel.config import config
                db_path = config.helos_home / ".helos" / "source_library.db"
            except Exception:
                db_path = Path("C:/Ilium/Helos/helos/.helos/source_library.db")
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()
        self._memory_callback: Any = None  # MemoryModule store callback
        self._init_db()

    # ── Memory Integration ──────────────────────────────────────────────

    def set_memory_callback(self, callback):
        """Set callback for MemoryModule integration. Called on source mutations.

        callback(entry_type: str, content: str, tags: list[str], metadata: dict) -> None
        """
        self._memory_callback = callback

    def _emit_memory(self, entry_type: str, content: str, tags: list[str] | None = None,
                     metadata: dict | None = None):
        """Emit to MemoryModule if callback is set."""
        if self._memory_callback:
            try:
                import asyncio
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.ensure_future(
                        self._memory_callback(entry_type, content, tags or [], metadata or {})
                    )
                else:
                    loop.run_until_complete(
                        self._memory_callback(entry_type, content, tags or [], metadata or {})
                    )
            except Exception as e:
                logger.debug("Memory callback error: %s", e)

    # ── Connection ───────────────────────────────────────────────────────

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
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    url_hash        TEXT NOT NULL UNIQUE,
                    url             TEXT NOT NULL,
                    title           TEXT DEFAULT '',
                    source_type     DEFAULT ''
                                        CHECK(source_type IN (
                                            'paper','article','documentation','code',
                                            'blog','news','book','thesis','report',
                                            'video','podcast','thread','other'
                                        )),
                    topic           TEXT DEFAULT 'general',
                    status          TEXT DEFAULT 'discovered'
                                        CHECK(status IN (
                                            'discovered','queued','scraped',
                                            'reading','studied','incorporated',
                                            'archived','superseded'
                                        )),
                    study_status    TEXT DEFAULT 'unread'
                                        CHECK(study_status IN (
                                            'unread','skimmed','partial','read',
                                            'annotated','mastered'
                                        )),
                    quality_composite   REAL DEFAULT 0.0,
                    quality_authority   REAL DEFAULT 0.0,
                    quality_depth       REAL DEFAULT 0.0,
                    quality_freshness   REAL DEFAULT 0.0,
                    quality_citations   REAL DEFAULT 0.0,
                    quality_technical   REAL DEFAULT 0.0,
                    quality_tier        TEXT DEFAULT 'D',
                    study_count     INTEGER DEFAULT 0,
                    first_seen      TEXT NOT NULL DEFAULT (datetime('now')),
                    last_seen       TEXT NOT NULL DEFAULT (datetime('now')),
                    last_studied    TEXT DEFAULT '',
                    published_date  TEXT DEFAULT '',
                    note_path       TEXT DEFAULT '',
                    content_hash    TEXT DEFAULT '',
                    collection      TEXT DEFAULT '',
                    graphiti_episode_id TEXT DEFAULT '',
                    metadata        TEXT DEFAULT '{}'
                );

                CREATE TABLE IF NOT EXISTS excerpts (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id       INTEGER NOT NULL REFERENCES sources(id),
                    text            TEXT NOT NULL,
                    excerpt_type    DEFAULT 'note'
                                        CHECK(excerpt_type IN (
                                            'note','quote','summary','extract','highlight'
                                        )),
                    timestamp       TEXT NOT NULL DEFAULT (datetime('now')),
                    page_ref        TEXT DEFAULT '',
                    tags            TEXT DEFAULT '[]'
                );

                CREATE TABLE IF NOT EXISTS study_log (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_id       INTEGER NOT NULL REFERENCES sources(id),
                    action          TEXT NOT NULL
                                        CHECK(action IN (
                                            'discovered','scraped','read_started',
                                            'read_progress','read_complete',
                                            'noted','quoted','analyzed',
                                            'incorporated','archived','re_ranked'
                                        )),
                    timestamp       TEXT NOT NULL DEFAULT (datetime('now')),
                    detail          TEXT DEFAULT '',
                    session_id      TEXT DEFAULT ''
                );

                CREATE TABLE IF NOT EXISTS collections (
                    id              INTEGER PRIMARY KEY AUTOINCREMENT,
                    name            TEXT NOT NULL,
                    topic           TEXT DEFAULT 'general',
                    description     TEXT DEFAULT '',
                    sort_order      TEXT DEFAULT 'quality'
                                        CHECK(sort_order IN ('quality','date','manual','study_progress')),
                    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
                    updated_at      TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS collection_sources (
                    collection_id   INTEGER NOT NULL REFERENCES collections(id),
                    source_id       INTEGER NOT NULL REFERENCES sources(id),
                    added_at        TEXT NOT NULL DEFAULT (datetime('now')),
                    sort_index      INTEGER DEFAULT 0,
                    note            TEXT DEFAULT '',
                    PRIMARY KEY (collection_id, source_id)
                );

                CREATE INDEX IF NOT EXISTS idx_src_topic        ON sources(topic);
                CREATE INDEX IF NOT EXISTS idx_src_status       ON sources(status);
                CREATE INDEX IF NOT EXISTS idx_src_study        ON sources(study_status);
                CREATE INDEX IF NOT EXISTS idx_src_quality      ON sources(quality_composite DESC);
                CREATE INDEX IF NOT EXISTS idx_src_tier         ON sources(quality_tier);
                CREATE INDEX IF NOT EXISTS idx_src_collection   ON sources(collection);
                CREATE INDEX IF NOT EXISTS idx_src_url_hash     ON sources(url_hash);
                CREATE INDEX IF NOT EXISTS idx_excerpts_source  ON excerpts(source_id);
                CREATE INDEX IF NOT EXISTS idx_study_source     ON study_log(source_id);
                CREATE INDEX IF NOT EXISTS idx_study_session    ON study_log(session_id);
            """)

    # ── Core Operations ──────────────────────────────────────────────────

    def _url_hash(self, url: str) -> str:
        return hashlib.sha256(url.encode()).hexdigest()[:16]

    def register(self, url: str, title: str = "", topic: str = "general",
                 source_type: str = "other", content: str = "",
                 published_date: str = "", metadata: dict | None = None,
                 collection: str = "") -> dict:
        """
        Register a source. Auto-computes quality scores.
        Returns the source record (existing or new).
        """
        h = self._url_hash(url)
        now = datetime.now(timezone.utc).isoformat()[:19]

        # Compute quality
        quality = SourceQualityScorer.compute(
            url=url, title=title, content=content,
            date_str=published_date or now,
            metadata=metadata,
        )

        existing = self._conn.execute(
            "SELECT id, quality_composite FROM sources WHERE url_hash = ?", (h,)
        ).fetchone()

        meta_json = json.dumps(metadata or {})

        if existing:
            # Update existing
            self._conn.execute(
                """UPDATE sources SET last_seen = ?,
                    title = ?, topic = ?, source_type = ?,
                    quality_composite = ?, quality_authority = ?,
                    quality_depth = ?, quality_freshness = ?,
                    quality_citations = ?, quality_technical = ?,
                    quality_tier = ?, metadata = ?, collection = COALESCE(?, collection)
                WHERE url_hash = ?""",
                (
                    now, title or "", topic, source_type,
                    quality["composite"], quality["factors"]["authority"],
                    quality["factors"]["depth"], quality["factors"]["freshness"],
                    quality["factors"]["citations"], quality["factors"]["technical"],
                    quality["tier"], meta_json, collection, h,
                ),
            )
            source_id = existing["id"]
            # Log re-ranking if quality changed significantly
            if abs(existing["quality_composite"] - quality["composite"]) > 0.1:
                self._log_study(source_id, "re_ranked",
                                f"Quality updated: {existing['quality_composite']:.2f} -> {quality['composite']:.2f}")
        else:
            # Insert new
            self._conn.execute(
                """INSERT INTO sources (
                    url_hash, url, title, source_type, topic,
                    status, study_status,
                    quality_composite, quality_authority, quality_depth,
                    quality_freshness, quality_citations, quality_technical,
                    quality_tier, published_date, metadata, collection
                ) VALUES (?, ?, ?, ?, ?, 'discovered', 'unread',
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    h, url, title, source_type, topic,
                    quality["composite"], quality["factors"]["authority"],
                    quality["factors"]["depth"], quality["factors"]["freshness"],
                    quality["factors"]["citations"], quality["factors"]["technical"],
                    quality["tier"], published_date, meta_json, collection,
                ),
            )
            source_id = self._conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            self._log_study(source_id, "discovered", f"Registered, quality={quality['composite']:.2f}")

        self._conn.commit()

        # Emit to memory
        self._emit_memory(
            "source_discovered",
            f"Source registered: {title or url[:80]} (quality: {quality['composite']:.2f}, tier: {quality['tier']})",
            tags=["source", "research", topic],
            metadata={"source_id": source_id, "url": url, "quality": quality, "topic": topic},
        )

        return self.get_source(source_id)

    def register_batch(self, sources: list[dict], topic: str = "general",
                       collection: str = "") -> list[dict]:
        """Register multiple sources at once. Returns list of source records."""
        results = []
        for s in sources:
            record = self.register(
                url=s.get("url", s.get("href", "")),
                title=s.get("title", s.get("snippet", ""))[:300],
                topic=s.get("topic", topic),
                source_type=s.get("source_type", "other"),
                content=s.get("content", ""),
                published_date=s.get("published_date", ""),
                metadata=s.get("metadata"),
                collection=collection,
            )
            results.append(record)
        return results

    def get_source(self, source_id: int) -> dict | None:
        row = self._conn.execute("SELECT * FROM sources WHERE id = ?", (source_id,)).fetchone()
        return dict(row) if row else None

    def get_source_by_url(self, url: str) -> dict | None:
        h = self._url_hash(url)
        row = self._conn.execute("SELECT * FROM sources WHERE url_hash = ?", (h,)).fetchone()
        return dict(row) if row else None

    def has_source(self, url: str) -> bool:
        h = self._url_hash(url)
        row = self._conn.execute("SELECT 1 FROM sources WHERE url_hash = ?", (h,)).fetchone()
        return row is not None

    # ── Study Tracking ───────────────────────────────────────────────────

    def _log_study(self, source_id: int, action: str, detail: str = "",
                   session_id: str = ""):
        now = datetime.now(timezone.utc).isoformat()[:19]
        self._conn.execute(
            "INSERT INTO study_log (source_id, action, timestamp, detail, session_id) VALUES (?, ?, ?, ?, ?)",
            (source_id, action, now, detail, session_id),
        )

    def update_study(self, source_id: int, study_status: str | None = None,
                     status: str | None = None, note: str = "",
                     session_id: str = "") -> dict | None:
        """Update study progress. Called by research modes as they process sources."""
        src = self.get_source(source_id)
        if not src:
            return None

        now = datetime.now(timezone.utc).isoformat()[:19]
        updates = ["last_studied = ?", "study_count = study_count + 1"]
        params: list[Any] = [now]

        detail_parts = []
        if study_status and study_status != src["study_status"]:
            updates.append("study_status = ?")
            params.append(study_status)
            detail_parts.append(f"study_status: {src['study_status']} -> {study_status}")

            # Map study_status to action
            action_map = {
                "unread": "discovered",
                "skimmed": "read_started",
                "partial": "read_progress",
                "read": "read_complete",
                "annotated": "noted",
                "mastered": "analyzed",
            }
            action = action_map.get(study_status, "read_progress")
            self._log_study(source_id, action, note, session_id)

        if status and status != src["status"]:
            updates.append("status = ?")
            params.append(status)
            detail_parts.append(f"status: {src['status']} -> {status}")
            action_map = {
                "queued": "discovered", "scraped": "scraped",
                "reading": "read_started", "studied": "analyzed",
                "incorporated": "incorporated", "archived": "archived",
            }
            action = action_map.get(status, "read_progress")
            self._log_study(source_id, action, note, session_id)

        if detail_parts:
            self._log_study(source_id, "read_progress", "; ".join(detail_parts), session_id)

        params.append(source_id)
        self._conn.execute(
            f"UPDATE sources SET {', '.join(updates)} WHERE id = ?", params
        )
        self._conn.commit()

        # Emit memory event for significant study milestones
        if study_status in ("read", "annotated", "mastered") or status == "incorporated":
            self._emit_memory(
                "source_studied",
                f"Source [{src['id']}]: {src['title'][:80]} — study_status={study_status}, status={status}",
                tags=["source", "study", src.get("topic", "general")],
                metadata={
                    "source_id": source_id,
                    "study_status": study_status or src["study_status"],
                    "status": status or src["status"],
                    "note": note,
                },
            )

        return self.get_source(source_id)

    def add_excerpt(self, source_id: int, text: str, excerpt_type: str = "note",
                    page_ref: str = "", tags: list[str] | None = None):
        """Add a note, quote, or highlight to a source."""
        self._conn.execute(
            "INSERT INTO excerpts (source_id, text, excerpt_type, page_ref, tags) VALUES (?, ?, ?, ?, ?)",
            (source_id, text, excerpt_type, page_ref, json.dumps(tags or [])),
        )
        self._conn.commit()
        self._emit_memory(
            "source_excerpt",
            f"Excerpt added to source [{source_id}]: {text[:100]}... ({excerpt_type})",
            tags=["source", "excerpt"] + (tags or []),
            metadata={"source_id": source_id, "type": excerpt_type},
        )

    def get_excerpts(self, source_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM excerpts WHERE source_id = ? ORDER BY timestamp DESC", (source_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    def get_study_history(self, source_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT * FROM study_log WHERE source_id = ? ORDER BY timestamp DESC", (source_id,)
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Ranking & Filtering ──────────────────────────────────────────────

    def get_by_topic(self, topic: str, order_by: str = "quality",
                     status_filter: str | None = None) -> list[dict]:
        query = "SELECT * FROM sources WHERE topic = ?"
        params: list[Any] = [topic]
        if status_filter:
            query += " AND status = ?"
            params.append(status_filter)
        if order_by == "quality":
            query += " ORDER BY quality_composite DESC"
        elif order_by == "date":
            query += " ORDER BY last_seen DESC"
        elif order_by == "study":
            query += " ORDER BY study_status ASC, quality_composite DESC"
        rows = self._conn.execute(query, params).fetchall()
        return [dict(r) for r in rows]

    def get_stale(self, cutoff_days: int = 30, topic: str | None = None) -> list[dict]:
        if topic:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE topic = ? "
                "AND last_studied < datetime('now', ?) "
                "AND status NOT IN ('archived','incorporated','superseded')",
                (topic, f"-{cutoff_days} days"),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE last_studied < datetime('now', ?) "
                "AND status NOT IN ('archived','incorporated','superseded')",
                (f"-{cutoff_days} days",),
            ).fetchall()
        return [dict(r) for r in rows]

    def get_study_queue(self, limit: int = 20) -> list[dict]:
        """Get sources prioritized for study: unread high-quality first."""
        rows = self._conn.execute(
            "SELECT * FROM sources WHERE status = 'scraped' "
            "AND study_status IN ('unread','skimmed','partial') "
            "ORDER BY quality_composite DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]

    def get_unincorporated(self, topic: str | None = None) -> list[dict]:
        if topic:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE topic = ? AND status IN ('discovered','queued','scraped','reading','studied')",
                (topic,),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM sources WHERE status IN ('discovered','queued','scraped','reading','studied')"
            ).fetchall()
        return [dict(r) for r in rows]

    def search_sources(self, query: str, limit: int = 20) -> list[dict]:
        q = f"%{query.lower()}%"
        rows = self._conn.execute(
            "SELECT * FROM sources WHERE LOWER(title) LIKE ? OR LOWER(url) LIKE ? OR LOWER(topic) LIKE ? "
            "ORDER BY quality_composite DESC LIMIT ?",
            (q, q, q, limit),
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Collections ──────────────────────────────────────────────────────

    def create_collection(self, name: str, topic: str = "general",
                         description: str = "",
                         sort_order: str = "quality") -> int:
        now = datetime.now(timezone.utc).isoformat()[:19]
        self._conn.execute(
            "INSERT INTO collections (name, topic, description, sort_order, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
            (name, topic, description, sort_order, now, now),
        )
        self._conn.commit()
        cid = self._conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        self._emit_memory(
            "collection_created",
            f"Source collection created: {name} (topic: {topic})",
            tags=["source", "collection", topic],
            metadata={"collection_id": cid, "name": name, "topic": topic},
        )
        return cid

    def add_to_collection(self, collection_id: int, source_id: int, note: str = ""):
        now = datetime.now(timezone.utc).isoformat()[:19]
        self._conn.execute(
            "INSERT OR IGNORE INTO collection_sources (collection_id, source_id, added_at) VALUES (?, ?, ?)",
            (collection_id, source_id, now),
        )
        self._conn.execute(
            "UPDATE collections SET updated_at = ? WHERE id = ?", (now, collection_id)
        )
        self._conn.commit()

    def get_collection_sources(self, collection_id: int) -> list[dict]:
        rows = self._conn.execute(
            "SELECT s.*, cs.note, cs.sort_index FROM sources s "
            "JOIN collection_sources cs ON cs.source_id = s.id "
            "WHERE cs.collection_id = ? ORDER BY cs.sort_index ASC",
            (collection_id,),
        ).fetchall()
        return [dict(r) for r in rows]

    # ── Stats & Reporting ────────────────────────────────────────────────

    def stats(self) -> dict:
        total = self._conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        by_status = self._conn.execute(
            "SELECT status, COUNT(*) as cnt FROM sources GROUP BY status"
        ).fetchall()
        by_tier = self._conn.execute(
            "SELECT quality_tier, COUNT(*) as cnt FROM sources GROUP BY quality_tier ORDER BY quality_tier"
        ).fetchall()
        by_study = self._conn.execute(
            "SELECT study_status, COUNT(*) as cnt FROM sources GROUP BY study_status"
        ).fetchall()
        topics = self._conn.execute(
            "SELECT topic, COUNT(*) as total FROM sources GROUP BY topic ORDER BY total DESC LIMIT 20"
        ).fetchall()
        unread_count = self._conn.execute(
            "SELECT COUNT(*) FROM sources WHERE study_status IN ('unread','skimmed')"
        ).fetchone()[0]
        return {
            "total_sources": total,
            "by_status": {r["status"]: r["cnt"] for r in by_status},
            "by_tier": {r["quality_tier"]: r["cnt"] for r in by_tier},
            "by_study": {r["study_status"]: r["cnt"] for r in by_study},
            "unread_count": unread_count,
            "topics": {r["topic"]: r["total"] for r in topics},
        }

    def timeline(self, source_id: int | None = None, topic: str | None = None,
                 limit: int = 30) -> list[dict]:
        """Get study history as a timeline for Graphiti time-travel."""
        if source_id:
            rows = self._conn.execute(
                "SELECT s.url, s.title, sl.action, sl.timestamp, sl.detail, sl.session_id "
                "FROM study_log sl JOIN sources s ON s.id = sl.source_id "
                "WHERE sl.source_id = ? ORDER BY sl.timestamp DESC LIMIT ?",
                (source_id, limit),
            ).fetchall()
        elif topic:
            rows = self._conn.execute(
                "SELECT s.url, s.title, sl.action, sl.timestamp, sl.detail, sl.session_id "
                "FROM study_log sl JOIN sources s ON s.id = sl.source_id "
                "WHERE s.topic = ? ORDER BY sl.timestamp DESC LIMIT ?",
                (topic, limit),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT s.url, s.title, sl.action, sl.timestamp, sl.detail, sl.session_id "
                "FROM study_log sl JOIN sources s ON s.id = sl.source_id "
                "ORDER BY sl.timestamp DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [dict(r) for r in rows]

    def filter_new(self, urls: list[str]) -> list[str]:
        return [u for u in urls if not self.has_source(u)]

    def set_graphiti_episode(self, source_id: int, episode_id: str):
        """Link a source to its Graphiti episode for time-travel queries."""
        self._conn.execute(
            "UPDATE sources SET graphiti_episode_id = ? WHERE id = ?",
            (episode_id, source_id),
        )
        self._conn.commit()

    def close(self):
        if hasattr(self._local, "conn") and self._local.conn:
            self._local.conn.close()
            self._local.conn = None


# ── Module-level singleton ──────────────────────────────────────────────────

_library: SourceLibrary | None = None


def get_source_library() -> SourceLibrary:
    global _library
    if _library is None:
        _library = SourceLibrary()
    return _library
