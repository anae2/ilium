"""ResearchArchiver — summarize, archive, and cull old research notes.

Scans vault/Research/ and applies lifecycle policies:
  1. Empty notes (0 sources, no key points) → cull (move to quarantine)
  2. Old notes with content → generate summary → move to vault/Archive/Research/<topic>/
  3. Stale sources in the index → mark as archived

The goal is to keep the active Research directory focused on current,
actionable investigations while preserving the full history in Archive/.
"""

from __future__ import annotations

import logging
import re
import shutil
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

from helos.research.source_index import get_source_index

logger = logging.getLogger("helos.research.archiver")


class ResearchArchiver:
    """Lifecycle manager for research notes."""

    def __init__(self, vault_path: Path | None = None):
        if vault_path is None:
            from helos.kernel.config import config
            vault_path = config.vault_path
        self.vault_path = vault_path
        self.archive_root = vault_path / "Archive" / "Research"
        self.quarantine_root = vault_path / "Archive" / "Quarantine"
        self._index = get_source_index()

    # ── public API ───────────────────────────────────────────────────

    def run_policy(self, cutoff_days: int = 30,
                   dry_run: bool = False) -> dict[str, Any]:
        """Run the full archival policy.

        Returns a report of what was done (or would be done in dry_run).
        """
        report: dict[str, Any] = {
            "cutoff_days": cutoff_days,
            "dry_run": dry_run,
            "culled": [],
            "archived": [],
            "quarantined": [],
            "errors": [],
        }

        # Phase 1: Cull empty notes
        empty = self._find_empty_notes()
        for note_path in empty:
            try:
                info = self._cull_note(note_path, dry_run)
                report["culled"].append(info)
            except Exception as e:
                report["errors"].append(f"cull {note_path.name}: {e}")

        # Phase 2: Archive old notes with content
        old = self._find_old_notes(cutoff_days)
        for note_path, age_days in old:
            try:
                info = self._archive_note(note_path, dry_run)
                report["archived"].append(info)
            except Exception as e:
                report["errors"].append(f"archive {note_path.name}: {e}")

        # Phase 3: Mark stale sources
        stale = self._index.get_stale(cutoff_days)
        if not dry_run:
            for s in stale:
                self._index.set_status(s["id"], "archived")
        report["sources_marked_archived"] = len(stale)

        report["total_culled"] = len(report["culled"])
        report["total_archived"] = len(report["archived"])
        report["total_errors"] = len(report["errors"])

        return report

    def summarize_note(self, path: Path) -> str:
        """Generate a short archival summary of a research note."""
        body = path.read_text(encoding="utf-8")
        lines = body.split("\n")

        # Try to extract existing summary
        es = self._extract_block(body, "Executive Summary")
        if es:
            return es[:500]

        # Fall back: extract query, sources, key points
        query = self._extract_line(lines, "Query")
        sources = self._extract_line(lines, "Total Sources")
        points = self._extract_key_points(body)
        passes = len(re.findall(r"^## Pass \d+", body, re.MULTILINE))

        parts = [f"Research: {query or path.stem}"]
        if sources:
            parts.append(f"Sources: {sources}")
        parts.append(f"Passes: {passes}")
        if points:
            parts.append(f"Key points: {'; '.join(points[:3])}")

        return " | ".join(parts)

    def quarantine_empty(self, dry_run: bool = False) -> list[dict]:
        """Find and quarantine notes with 0 sources and no content."""
        results = []
        for note_path in self._find_empty_notes():
            results.append(self._cull_note(note_path, dry_run))
        return results

    def archive_topic(self, topic: str, cutoff_days: int = 30,
                      dry_run: bool = False) -> list[dict]:
        """Archive all notes for a specific topic."""
        results = []
        research_dir = self.vault_path / "Research"
        if not research_dir.is_dir():
            return results

        for note_path in sorted(research_dir.glob("*.md")):
            body = note_path.read_text(encoding="utf-8")
            if topic.lower() in body.lower():
                info = self._archive_note(note_path, dry_run, topic)
                results.append(info)
        return results

    def list_stale(self, cutoff_days: int = 30) -> list[dict]:
        """List notes that would be archived (without doing it)."""
        return [
            {"path": str(p.relative_to(self.vault_path)), "age_days": round(d, 1)}
            for p, d in self._find_old_notes(cutoff_days)
        ]

    def list_empty(self) -> list[Path]:
        """List empty research notes."""
        return self._find_empty_notes()

    # ── internal ─────────────────────────────────────────────────────

    def _find_empty_notes(self) -> list[Path]:
        """Find research notes with 0 sources and no key points."""
        research_dir = self.vault_path / "Research"
        if not research_dir.is_dir():
            return []

        empty = []
        for note_path in sorted(research_dir.glob("*.md")):
            body = note_path.read_text(encoding="utf-8")
            sources_match = re.search(r"(?:\*\*)?(?:Total Sources|Sources Found)(?:\*\*)?[:\s]*(\d+)", body)
            total_sources = int(sources_match.group(1)) if sources_match else 0
            if total_sources == 0 or "No findings" in body:
                # Double-check: does it have any real content?
                key_points = self._extract_key_points(body)
                executive_summary = self._extract_block(body, "Executive Summary")
                has_content = bool(key_points) or (
                    executive_summary and "No findings" not in executive_summary
                    and "No summary" not in executive_summary
                )
                if not has_content:
                    empty.append(note_path)
        return empty

    def _find_old_notes(self, cutoff_days: int) -> list[tuple[Path, float]]:
        """Find notes older than cutoff that have content."""
        research_dir = self.vault_path / "Research"
        if not research_dir.is_dir():
            return []

        cutoff = datetime.now(timezone.utc) - timedelta(days=cutoff_days)
        old = []
        for note_path in sorted(research_dir.glob("*.md")):
            mtime = datetime.fromtimestamp(note_path.stat().st_mtime, tz=timezone.utc)
            age = (datetime.now(timezone.utc) - mtime).total_seconds() / 86400
            if mtime < cutoff:
                # Skip notes that are already empty (handled by cull)
                body = note_path.read_text(encoding="utf-8")
                if "No findings" not in body or self._extract_key_points(body):
                    old.append((note_path, age))
        return old

    def _cull_note(self, note_path: Path, dry_run: bool) -> dict:
        """Move an empty note to quarantine."""
        rel = note_path.relative_to(self.vault_path)
        dest = self.quarantine_root / rel

        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(note_path), str(dest))
            logger.info("Culled empty note: %s → %s", rel, dest)

        return {
            "path": str(rel),
            "action": "culled",
            "destination": str(dest.relative_to(self.vault_path)) if not dry_run else "(dry run)",
        }

    def _archive_note(self, note_path: Path, dry_run: bool,
                      topic_hint: str | None = None) -> dict:
        """Move a note to archive, creating a summary placeholder."""
        rel = note_path.relative_to(self.vault_path)
        body = note_path.read_text(encoding="utf-8")

        # Determine topic from body or guess from directory
        topic = topic_hint or self._guess_topic(body, note_path.stem)

        # Generate summary
        summary = self.summarize_note(note_path)

        # Build archive path: Archive/Research/<topic>/<filename>
        dest = self.archive_root / topic / note_path.name

        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(note_path), str(dest))

            # Write a stub back pointing to the archive
            stub_path = note_path
            stub_content = (
                f"# {note_path.stem} (archived)\n\n"
                f"This research has been archived.\n\n"
                f"**Archived to**: `{dest.relative_to(self.vault_path)}`\n"
                f"**Archived on**: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}\n\n"
                f"**Summary**: {summary}\n\n"
                f"---\n\n*Original note moved to Archive on {datetime.now(timezone.utc).strftime('%Y-%m-%d')}*"
            )
            stub_path.write_text(stub_content, encoding="utf-8")

            # Mark sources in the index
            self._index.mark_archived(topic, note_path=str(rel))

            logger.info("Archived: %s → %s (summary: %s)", rel,
                        dest.relative_to(self.vault_path), summary[:80])

        return {
            "path": str(rel),
            "topic": topic,
            "summary": summary[:200],
            "destination": str(dest.relative_to(self.vault_path)) if not dry_run else "(dry run)",
            "action": "archived",
        }

    @staticmethod
    def _extract_block(body: str, heading: str) -> str:
        pattern = rf"## {heading}[ \t]*\n(.*?)(?=\n## |\Z)"
        m = re.search(pattern, body, re.DOTALL)
        return m.group(1).strip()[:500] if m else ""

    @staticmethod
    def _extract_line(lines: list[str], key: str) -> str:
        for line in lines:
            if line.strip().startswith(f"- **{key}**"):
                return line.split("**", 2)[-1].strip() if "**" in line else ""
        return ""

    @staticmethod
    def _extract_key_points(body: str) -> list[str]:
        block = re.search(r"## Key Points[ \t]*\n(.*?)(?=\n## |\Z)", body, re.DOTALL)
        if not block:
            return []
        return re.findall(r"^- (.+)", block.group(1), re.MULTILINE)

    @staticmethod
    def _guess_topic(body: str, fallback: str) -> str:
        """Guess research topic from tags or content."""
        # Try YAML frontmatter tags
        tags_m = re.search(r"^tags:\s*\[(.+)\]", body, re.MULTILINE)
        if tags_m:
            tags = [t.strip() for t in tags_m.group(1).split(",")]
            research_tags = [t for t in tags if t != "research"]
            if research_tags:
                return research_tags[0]

        # Try future exploration headings
        fe_m = re.findall(r"### (.+)", body)
        if fe_m:
            return fe_m[0].strip().lower().replace(" ", "-")

        return fallback.split("_")[0] if "_" in fallback else fallback[:30]
