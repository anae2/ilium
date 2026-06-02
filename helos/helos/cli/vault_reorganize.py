#!/usr/bin/env python3
"""
Vault Reorganization Automation for Ilium Obsidian Vault.

Provides automated vault organization with Helen's UI interaction.
Can be run as:
  - CLI tool: `python -m helos.cli vault reorganize`
  - Hermes command: `/vault reorganize`
  - Daimon event: `vault.reorganize`
  - Scheduled: via scheduler

Usage:
    # Full reorganization (analyze + move + update links)
    python vault_reorganize.py --mode full
    
    # Analyze only (report what would change)
    python vault_reorganize.py --mode analyze
    
    # Interactive mode (Helen approves each change)
    python vault_reorganize.py --mode interactive
    
    # Auto-organize new notes from inbox
    python vault_reorganize.py --mode inbox
    
    # Create missing MOCs
    python vault_reorganize.py --mode mocs
    
    # Archive stale projects
    python vault_reorganize.py --mode archive
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.vault.reorganizer")

# ── Configuration ─────────────────────────────────────────────────────────

VAULT_PATH = Path("C:/Ilium/Ilium Vault")

FOLDER_MAP = {
    "00 Inbox": "Inbox",
    "01 Daily": "Daily",
    "02 Projects": "Projects",
    "03 Areas": "Areas",
    "04 Topics": "Topics",
    "05 People": "People",
    "06 Sources": "Sources",
    "07 Templates": "Templates",
    "08 Attachments": "Attachments",
    "99 Archive": "Archive",
}

TOPIC_FOLDERS = [
    "AI-Systems",
    "Enochian-Magic",
    "Ceremonial-Magic",
    "Esoteric-Studies",
]

AREA_FOLDERS = [
    "Ilium-System",
    "Research-Practice",
    "Esoteric-Practice",
]

PROJECT_FOLDERS = [
    "Ilium-Development",
    "Enochian-Research",
]

TYPE_MARKERS = {
    "daily": ["daily", "journal", "log", "2026-", "2025-"],
    "project": ["project", "implementation", "development", "plan"],
    "topic": ["overview", "guide", "introduction", "concept", "method"],
    "source": ["book:", "article:", "paper:", "source:", "reference:"],
    "person": ["biography", "profile", "about"],
    "moc": ["moc:", "map of content"],
}


# ── Vault Analyzer ────────────────────────────────────────────────────────

class VaultAnalyzer:
    """Analyzes the current state of the vault and recommends changes."""

    def __init__(self, vault_path: Path):
        self.vault_path = vault_path
        self.notes: list[Path] = []
        self.folders: list[Path] = []
        self.issues: list[dict] = []
        self.recommendations: list[dict] = []

    def scan(self):
        """Scan the entire vault."""
        self.notes = []
        self.folders = []

        for root, dirs, files in os.walk(self.vault_path):
            # Skip .obsidian and hidden dirs
            dirs[:] = [d for d in dirs if not d.startswith(".")]

            for d in dirs:
                self.folders.append(Path(root) / d)

            for f in files:
                if f.endswith(".md") and not f.startswith("."):
                    self.notes.append(Path(root) / f)

        logger.info(f"Scanned vault: {len(self.notes)} notes, {len(self.folders)} folders")

    def analyze(self) -> dict:
        """Run all analysis checks."""
        self._check_folder_structure()
        self._check_naming_conventions()
        self._check_orphaned_notes()
        self._check_missing_mocs()
        self._check_frontmatter()
        self._check_dead_links()
        self._check_duplicates()

        return {
            "notes_count": len(self.notes),
            "folders_count": len(self.folders),
            "issues": self.issues,
            "recommendations": self.recommendations,
        }

    def _check_folder_structure(self):
        """Verify expected folder structure exists."""
        expected = list(FOLDER_MAP.keys())
        existing = [f.name for f in self.folders if f.parent == self.vault_path]

        for folder in expected:
            if folder not in existing:
                self.recommendations.append({
                    "type": "create_folder",
                    "path": folder,
                    "reason": "Missing expected top-level folder",
                })

    def _check_naming_conventions(self):
        """Check note naming follows conventions."""
        for note in self.notes:
            name = note.stem

            # Daily notes should be YYYY-MM-DD
            if note.parent.name == "01 Daily":
                if not re.match(r"\d{4}-\d{2}-\d{2}", name):
                    self.issues.append({
                        "type": "naming",
                        "file": str(note.relative_to(self.vault_path)),
                        "issue": f"Daily note doesn't match YYYY-MM-DD format: {name}",
                    })

    def _check_orphaned_notes(self):
        """Find notes not linked from any other note."""
        all_content = ""
        for note in self.notes:
            try:
                all_content += note.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                pass

        for note in self.notes:
            name = note.stem
            # Check if this note is linked from anywhere
            pattern = rf"\[\[{re.escape(name)}(\|.*?)?\]\]"
            if not re.search(pattern, all_content):
                # Skip the home note and index (they're entry points, not orphans)
                if name not in ("_Home", "_Index") and "_README" not in name:
                    self.issues.append({
                        "type": "orphan",
                        "file": str(note.relative_to(self.vault_path)),
                        "issue": "Note is not linked from any other note",
                    })

    def _check_missing_mocs(self):
        """Check that topic folders have MOCs."""
        for topic in TOPIC_FOLDERS:
            topic_path = self.vault_path / "04 Topics" / topic
            if topic_path.exists():
                has_moc = any("MOC" in f.name or "_README" in f.name for f in topic_path.iterdir() if f.is_file())
                if not has_moc:
                    self.recommendations.append({
                        "type": "create_moc",
                        "path": f"04 Topics/{topic}/MOC-{topic}.md",
                        "reason": f"Topic folder '{topic}' has no MOC",
                    })

    def _check_frontmatter(self):
        """Check notes have proper YAML frontmatter."""
        for note in self.notes:
            if note.name.startswith("_"):
                continue  # Skip meta files
            try:
                content = note.read_text(encoding="utf-8", errors="ignore")
                if not content.startswith("---"):
                    self.issues.append({
                        "type": "frontmatter",
                        "file": str(note.relative_to(self.vault_path)),
                        "issue": "Note missing YAML frontmatter",
                    })
            except Exception:
                pass

    def _check_dead_links(self):
        """Find wiki-links pointing to non-existent notes."""
        for note in self.notes:
            try:
                content = note.read_text(encoding="utf-8", errors="ignore")
                links = re.findall(r"\[\[([^\]|]+)", content)
                for link in links:
                    # Skip special links and external links
                    if link.startswith(("http", "file:", "data:")):
                        continue
                    # Check if target exists
                    target = note.parent / f"{link}.md"
                    if not target.exists():
                        self.issues.append({
                            "type": "dead_link",
                            "file": str(note.relative_to(self.vault_path)),
                            "issue": f"Links to non-existent note: [[{link}]]",
                        })
            except Exception:
                pass

    def _check_duplicates(self):
        """Find potential duplicate notes by title similarity."""
        from collections import Counter
        names = [n.stem.lower() for n in self.notes]
        counts = Counter(names)
        for name, count in counts.items():
            if count > 1:
                dupes = [str(n.relative_to(self.vault_path)) for n in self.notes if n.stem.lower() == name]
                self.issues.append({
                    "type": "duplicate",
                    "name": name,
                    "files": dupes,
                    "issue": f"Potential duplicate: {count} notes named '{name}'",
                })

    def get_report(self) -> str:
        """Generate a human-readable report."""
        lines = [
            "# Vault Reorganization Report",
            f"Generated: {datetime.now(timezone.utc).isoformat()}",
            "",
            f"**Notes**: {len(self.notes)}",
            f"**Folders**: {len(self.folders)}",
            f"**Issues**: {len(self.issues)}",
            f"**Recommendations**: {len(self.recommendations)}",
            "",
        ]

        if self.recommendations:
            lines.append("## Recommendations")
            lines.append("")
            for r in self.recommendations:
                lines.append(f"- [{r['type']}] {r['path']} — {r['reason']}")
            lines.append("")

        if self.issues:
            lines.append("## Issues")
            lines.append("")
            for i in self.issues:
                lines.append(f"- [{i['type']}] {i.get('file', i.get('name', ''))}: {i['issue']}")
            lines.append("")

        return "\n".join(lines)


# ── Vault Reorganizer ─────────────────────────────────────────────────────

class VaultReorganizer:
    """Executes vault reorganization based on plans."""

    def __init__(self, vault_path: Path, dry_run: bool = True):
        self.vault_path = vault_path
        self.dry_run = dry_run
        self.changes: list[dict] = []

    def create_folder(self, relative_path: str):
        """Create a folder if it doesn't exist."""
        path = self.vault_path / relative_path
        if path.exists():
            return
        if self.dry_run:
            self.changes.append({"action": "create_folder", "path": str(path), "status": "dry_run"})
            logger.info(f"[DRY RUN] Would create folder: {relative_path}")
        else:
            path.mkdir(parents=True, exist_ok=True)
            self.changes.append({"action": "create_folder", "path": str(path), "status": "created"})
            logger.info(f"Created folder: {relative_path}")

    def move_note(self, source: str, destination: str, update_links: bool = True):
        """Move a note to a new location and optionally update all links to it."""
        src = self.vault_path / source
        dst = self.vault_path / destination

        if not src.exists():
            logger.warning(f"Source note does not exist: {source}")
            return

        if self.dry_run:
            self.changes.append({
                "action": "move",
                "source": source,
                "destination": destination,
                "update_links": update_links,
                "status": "dry_run",
            })
            logger.info(f"[DRY RUN] Would move: {source} → {destination}")
        else:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))

            if update_links:
                self._update_links(source, destination)

            self.changes.append({
                "action": "move",
                "source": source,
                "destination": destination,
                "status": "moved",
            })
            logger.info(f"Moved: {source} → {destination}")

    def _update_links(self, old_path: str, new_path: str):
        """Update all wiki-links pointing to the old path."""
        old_name = Path(old_path).stem
        new_name = Path(new_path).stem

        for root, dirs, files in os.walk(self.vault_path):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                if f.endswith(".md"):
                    filepath = Path(root) / f
                    try:
                        content = filepath.read_text(encoding="utf-8", errors="ignore")
                        # Replace [[Old Name]] with [[New Name]]
                        old_link = f"[[{old_name}]]"
                        new_link = f"[[{new_name}]]"
                        if old_link in content:
                            content = content.replace(old_link, new_link)
                            filepath.write_text(content, encoding="utf-8")
                            logger.debug(f"Updated link in {filepath.name}")
                    except Exception as e:
                        logger.warning(f"Failed to update links in {filepath}: {e}")

    def create_moc(self, topic: str):
        """Create a MOC note for a topic folder."""
        moc_path = self.vault_path / "04 Topics" / topic / f"MOC-{topic}.md"
        if moc_path.exists():
            return

        content = f"""---
type: moc
topic: {topic.replace("-", " ")}
tags: [moc, topic, domain/{topic.lower().split("-")[0]}]
---

# MOC: {topic.replace("-", " ")}

## Overview

<!-- Overview of this knowledge domain -->

## Entry Points

<!-- Key starting notes -->

## Key Notes

<!-- Important notes in this topic -->

## Subtopics

<!-- Clusters of related notes -->

## People

<!-- People associated with this topic -->

## Sources

<!-- Key sources -->

## Open Questions

---

*Created: {datetime.now(timezone.utc).strftime("%Y-%m-%d")}*
*Tags: #moc #topic/{topic.replace("-", "").lower()}*
"""

        if self.dry_run:
            self.changes.append({"action": "create_moc", "path": str(moc_path), "status": "dry_run"})
            logger.info(f"[DRY RUN] Would create MOC: {moc_path}")
        else:
            moc_path.write_text(content, encoding="utf-8")
            self.changes.append({"action": "create_moc", "path": str(moc_path), "status": "created"})
            logger.info(f"Created MOC: {moc_path}")

    def process_inbox(self):
        """Process notes in the inbox: classify and move to appropriate folders."""
        inbox_path = self.vault_path / "00 Inbox"
        if not inbox_path.exists():
            return

        for note in inbox_path.iterdir():
            if not note.name.endswith(".md") or note.name.startswith("_"):
                continue

            try:
                content = note.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue

            # Classify the note
            dest = self._classify_note(note.name, content)
            if dest:
                self.move_note(
                    f"00 Inbox/{note.name}",
                    f"{dest}/{note.name}",
                )

    def _classify_note(self, name: str, content: str) -> str | None:
        """Classify a note based on its content and name."""
        name_lower = name.lower()
        content_lower = content.lower()

        # Daily note
        if re.match(r"\d{4}-\d{2}-\d{2}", name):
            return "01 Daily"

        # Project note
        if any(kw in name_lower for kw in TYPE_MARKERS["project"]):
            return "02 Projects"

        # Source note
        if any(kw in content_lower[:500] for kw in TYPE_MARKERS["source"]):
            return "06 Sources"

        # Person note
        if any(kw in name_lower for kw in TYPE_MARKERS["person"]):
            return "05 People"

        # MOC
        if "moc" in name_lower:
            return "04 Topics"

        # Check for topic keywords
        if any(kw in content_lower[:1000] for kw in ["enochian", "aethyr", "dee", "kelley"]):
            return "04 Topics/Enochian-Magic"
        if any(kw in content_lower[:1000] for kw in ["ai", "agent", "llm", "knowledge graph"]):
            return "04 Topics/AI-Systems"

        # Default: leave in inbox
        return None

    def create_missing_structure(self):
        """Create all missing folders and MOCs."""
        # Create top-level folders
        for folder in FOLDER_MAP:
            self.create_folder(folder)

        # Create topic folders
        for topic in TOPIC_FOLDERS:
            self.create_folder(f"04 Topics/{topic}")

        # Create area folders
        for area in AREA_FOLDERS:
            self.create_folder(f"03 Areas/{area}")

        # Create project folders
        for project in PROJECT_FOLDERS:
            self.create_folder(f"02 Projects/{project}")

        # Create MOCs for topics
        for topic in TOPIC_FOLDERS:
            self.create_moc(topic)


# ── CLI Interface ─────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Ilium Vault Reorganizer")
    parser.add_argument("--mode", choices=["analyze", "full", "interactive", "inbox", "mocs", "archive"],
                       default="analyze", help="Reorganization mode")
    parser.add_argument("--dry-run", action="store_true", default=True,
                       help="Show what would be done without making changes")
    parser.add_argument("--execute", action="store_true",
                       help="Actually execute changes (overrides --dry-run)")
    args = parser.parse_args()

    dry_run = not args.execute
    vault_path = VAULT_PATH

    if not vault_path.exists():
        print(f"Vault path does not exist: {vault_path}")
        return

    print(f"\n{'='*60}")
    print(f"  Ilium Vault Reorganizer")
    print(f"  Mode: {args.mode}")
    print(f"  Dry run: {dry_run}")
    print(f"  Vault: {vault_path}")
    print(f"{'='*60}\n")

    analyzer = VaultAnalyzer(vault_path)
    reorganizer = VaultReorganizer(vault_path, dry_run=dry_run)

    if args.mode == "analyze":
        analyzer.scan()
        report = analyzer.analyze()
        print(analyzer.get_report())

    elif args.mode == "full":
        analyzer.scan()
        report = analyzer.analyze()

        # Create missing structure
        reorganizer.create_missing_structure()

        # Process inbox
        reorganizer.process_inbox()

        print(f"\nChanges: {len(reorganizer.changes)}")
        for c in reorganizer.changes:
            print(f"  [{c['status']}] {c['action']}: {c.get('path', c.get('source', ''))}")

    elif args.mode == "inbox":
        reorganizer.process_inbox()
        print(f"Processed {len(reorganizer.changes)} inbox items")

    elif args.mode == "mocs":
        for topic in TOPIC_FOLDERS:
            reorganizer.create_moc(topic)
        print(f"Created/verified {len(TOPIC_FOLDERS)} MOCs")

    elif args.mode == "interactive":
        analyzer.scan()
        report = analyzer.analyze()

        print(analyzer.get_report())
        print("\nRecommendations:")
        for i, rec in enumerate(analyzer.recommendations):
            print(f"  {i+1}. [{rec['type']}] {rec['path']}")

        if analyzer.recommendations:
            response = input("\nExecute all recommendations? (y/n/s) ")
            if response.lower() == "y":
                reorganizer.create_missing_structure()
                print(f"Executed {len(reorganizer.changes)} changes")
            elif response.lower() == "s":
                for i, rec in enumerate(analyzer.recommendations):
                    resp = input(f"  Execute #{i+1}: {rec['path']}? (y/n) ")
                    if resp.lower() == "y":
                        reorganizer.create_folder(rec["path"])


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    main()
