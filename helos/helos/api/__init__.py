"""
Helos API Layer — Unified interface for Obsidian co-planning and system operations.

This module bridges three systems:
1. **Obsidian Local REST API** — vault read/write, search, tags (port 27123)
2. **Helos Kernel** — agents, memory, research, projects
3. **Co-planning** — Helen plans in Obsidian, Helos executes and reports back

Architecture:
    Helen (Obsidian) ←→ Co-planning API ←→ Helos Kernel
                          ↕
                    Project Hub
                    Research Hub
                    System Hub

The co-planning protocol:
- Helen creates a "Planning" note in Obsidian with a special frontmatter tag
- Helos detects it via vault scan, parses the plan, creates projects/tasks
- Helos writes progress back to Obsidian as structured notes
- Both systems stay in sync via the Local REST API
"""

from __future__ import annotations

import json
import logging
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.api")


# ═══════════════════════════════════════════════════════════════════════════
# Obsidian Local REST API Client
# ═══════════════════════════════════════════════════════════════════════════

OBSIDIAN_API_BASE = "http://127.0.0.1:27123"
OBSIDIAN_API_KEY = ""  # Set from config if auth enabled


@dataclass
class ObsidianNote:
    """Represents a note in the Obsidian vault."""
    path: str
    content: str
    frontmatter: dict[str, Any] = field(default_factory=dict)
    tags: list[str] = field(default_factory=list)
    created: str = ""
    modified: str = ""


class ObsidianAPI:
    """
    Client for the Obsidian Local REST API plugin.

    Provides methods to read, write, search, and manage vault notes.
    The plugin must be installed and running in Obsidian.

    API spec: https://github.com/coddingtonbear/obsidian-local-rest-api
    """

    def __init__(self, base_url: str = OBSIDIAN_API_BASE, api_key: str = ""):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self._available: bool | None = None

    @property
    def is_available(self) -> bool:
        """Check if the Obsidian Local REST API is reachable."""
        if self._available is not None:
            return self._available
        try:
            self._request("GET", "/", timeout=2)
            self._available = True
        except Exception:
            self._available = False
        return self._available

    def _request(
        self,
        method: str,
        path: str,
        data: dict | None = None,
        timeout: int = 10,
    ) -> dict | str:
        """Make a request to the Obsidian API."""
        url = f"{self.base_url}{path}"
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        body = json.dumps(data).encode("utf-8") if data else None
        req = urllib.request.Request(url, data=body, headers=headers, method=method)

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8")
                if resp.headers.get("Content-Type", "").startswith("application/json"):
                    return json.loads(raw)
                return raw
        except urllib.error.HTTPError as e:
            error_body = e.read().decode("utf-8", errors="replace")
            logger.warning(f"Obsidian API error {e.code}: {error_body}")
            raise
        except Exception as e:
            logger.debug(f"Obsidian API request failed: {e}")
            raise

    # ── Vault Operations ─────────────────────────────────────────────────

    def list_files(self, path: str = "") -> list[str]:
        """List files in a vault directory."""
        try:
            result = self._request("GET", f"/vault/{path}")
            if isinstance(result, dict):
                return result.get("files", [])
            return []
        except Exception:
            return []

    def get_note(self, path: str) -> ObsidianNote | None:
        """Read a note from the vault."""
        try:
            content = self._request("GET", f"/vault/{path}")
            if isinstance(content, str):
                frontmatter, body = self._parse_frontmatter(content)
                tags = self._extract_tags(content, frontmatter)
                return ObsidianNote(
                    path=path,
                    content=content,
                    frontmatter=frontmatter,
                    tags=tags,
                )
            return None
        except Exception as e:
            logger.debug(f"Could not read note {path}: {e}")
            return None

    def write_note(self, path: str, content: str) -> bool:
        """Write or update a note in the vault."""
        try:
            self._request("PUT", f"/vault/{path}", data={"content": content})
            return True
        except Exception as e:
            logger.warning(f"Could not write note {path}: {e}")
            return False

    def create_note(self, path: str, content: str) -> bool:
        """Create a new note (fails if exists)."""
        return self.write_note(path, content)

    def delete_note(self, path: str) -> bool:
        """Delete a note."""
        try:
            self._request("DELETE", f"/vault/{path}")
            return True
        except Exception:
            return False

    def search(self, query: str, limit: int = 20) -> list[dict]:
        """Search the vault."""
        try:
            result = self._request("POST", "/search", data={
                "query": query,
                "limit": limit,
            })
            if isinstance(result, list):
                return result
            return result.get("results", [])
        except Exception:
            return []

    def search_by_tag(self, tag: str) -> list[dict]:
        """Search notes by tag."""
        return self.search(f"tag:{tag}")

    # ── Helpers ──────────────────────────────────────────────────────────

    @staticmethod
    def _parse_frontmatter(content: str) -> tuple[dict[str, Any], str]:
        """Parse YAML frontmatter from markdown content."""
        frontmatter = {}
        body = content

        if content.startswith("---"):
            end = content.find("---", 3)
            if end > 0:
                fm_text = content[3:end].strip()
                body = content[end + 3:].strip()
                # Simple YAML parser (handles flat key: value and lists)
                for line in fm_text.splitlines():
                    line = line.strip()
                    if ":" in line and not line.startswith("#"):
                        key, _, value = line.partition(":")
                        key = key.strip()
                        value = value.strip()
                        if value.startswith("[") and value.endswith("]"):
                            # List
                            value = [v.strip().strip("'\"") for v in value[1:-1].split(",") if v.strip()]
                        elif value.lower() == "true":
                            value = True
                        elif value.lower() == "false":
                            value = False
                        frontmatter[key] = value

        return frontmatter, body

    @staticmethod
    def _extract_tags(content: str, frontmatter: dict[str, Any]) -> list[str]:
        """Extract tags from frontmatter and inline #tags."""
        tags = []

        # From frontmatter
        fm_tags = frontmatter.get("tags", [])
        if isinstance(fm_tags, list):
            tags.extend(fm_tags)
        elif isinstance(fm_tags, str):
            tags.extend(t.strip() for t in fm_tags.split(",") if t.strip())

        # Inline tags
        import re
        for match in re.finditer(r"#(\w+)", content):
            tag = match.group(1)
            if tag not in tags:
                tags.append(tag)

        return tags


# ═══════════════════════════════════════════════════════════════════════════
# Co-planning Protocol
# ═══════════════════════════════════════════════════════════════════════════

CO_PLANNING_TAG = "co-planning"
PLANNING_DIR = "Planning"
PROJECTS_DIR = "Projects"
RESEARCH_DIR = "Research"


class CoPlanner:
    """
    Co-planning protocol between Helen (Obsidian) and Helos (API).

    Workflow:
    1. Helen creates a note in Planning/ with tag #co-planning
    2. CoPlanner detects it, parses intent, creates projects/tasks
    3. Helos executes, writes progress back to Projects/ and Research/
    4. Helen reviews progress in Obsidian, adds feedback
    5. Cycle repeats

    Planning note format:
        ---
        title: My Project Idea
        type: project | research | task | reflection
        priority: critical | high | normal | low
        component: agents | memory | knowledge | etc.
        status: draft | approved | in_progress
        ---
        # Content: Helen's description, goals, constraints
    """

    def __init__(self, obsidian: ObsidianAPI | None = None):
        self.obsidian = obsidian or ObsidianAPI()

    def scan_planning_notes(self) -> list[ObsidianNote]:
        """Find all co-planning notes in the Planning directory."""
        notes = []
        try:
            files = self.obsidian.list_files(PLANNING_DIR)
            for f in files:
                if f.endswith(".md"):
                    note = self.obsidian.get_note(f"{PLANNING_DIR}/{f}")
                    if note and CO_PLANNING_TAG in note.tags:
                        notes.append(note)
        except Exception as e:
            logger.debug(f"Could not scan planning notes: {e}")
        return notes

    def parse_planning_intent(self, note: ObsidianNote) -> dict[str, Any]:
        """Parse a planning note into a structured intent."""
        fm = note.frontmatter
        return {
            "title": fm.get("title", Path(note.path).stem),
            "type": fm.get("type", "project"),
            "priority": fm.get("priority", "normal"),
            "component": fm.get("component", ""),
            "status": fm.get("status", "draft"),
            "description": note.content.split("\n\n", 1)[-1] if "\n\n" in note.content else note.content,
            "source_note": note.path,
            "tags": note.tags,
        }

    def create_project_from_plan(self, intent: dict[str, Any]) -> str | None:
        """Create a Helos project from a parsed planning intent."""
        try:
            from helos.projects.lifecycle import ProjectLifecycle
            lc = ProjectLifecycle()
            project = lc.create_project(
                title=intent["title"],
                description=intent["description"],
                priority=intent["priority"],
                component=intent["component"],
                agent="helos",
                tags=intent.get("tags", []),
                create_branch=True,
                create_vault_note=True,
            )
            return project.id
        except Exception as e:
            logger.error(f"Could not create project from plan: {e}")
            return None

    def write_progress_note(self, project_id: str) -> bool:
        """Write a project's current progress back to Obsidian."""
        try:
            from helos.projects.store import ProjectStore
            store = ProjectStore()
            project = store.get_project(project_id)
            if not project:
                return False

            lines = [
                "---",
                f"title: {project.title}",
                f"project_id: {project.id}",
                f"phase: {project.phase}",
                f"priority: {project.priority}",
                f"progress: {project.progress_pct}%",
                f"agent: {project.agent_owner}",
                f"branch: {project.git_branch}",
                f"updated: {project.updated_at}",
                f"tags: [project, helos, {project.phase}]",
                "---",
                "",
                f"# {project.title}",
                "",
                f"**Progress:** {project.progress_pct}% | **Phase:** {project.phase} | **Priority:** {project.priority}",
                "",
                "## Description",
                project.description,
                "",
                "## Tasks",
            ]

            for task in project.tasks:
                icon = "✅" if task.status == "done" else "⬜"
                lines.append(f"{icon} {task.title}")

            lines.extend([
                "",
                "## Progress Log",
                f"- {project.created_at[:10]}: Project created",
            ])
            if project.completed_at:
                lines.append(f"- {project.completed_at[:10]}: Project completed")

            content = "\n".join(lines) + "\n"
            path = f"Projects/{project.slug}.md"
            return self.obsidian.write_note(path, content)
        except Exception as e:
            logger.error(f"Could not write progress note: {e}")
            return False

    def sync_all_progress(self) -> int:
        """Write progress notes for all active projects. Returns count updated."""
        count = 0
        try:
            from helos.projects.store import ProjectStore
            store = ProjectStore()
            for project in store.list_projects():
                if project.is_active:
                    if self.write_progress_note(project.id):
                        count += 1
        except Exception as e:
            logger.error(f"Sync failed: {e}")
        return count
