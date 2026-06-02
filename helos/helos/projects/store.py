"""
Helos Project Store — JSON-backed persistence layer.

Stores all projects, ideas, and tasks in a single JSON file.
Atomic writes ensure no corruption on crash.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any

from helos.projects.models import Project, ProjectIdea

logger = logging.getLogger("helos.projects.store")


# ═══════════════════════════════════════════════════════════════════════════
# Storage Path
# ═══════════════════════════════════════════════════════════════════════════

DEFAULT_STORE_PATH = Path("C:/Ilium/helos/projects.json")


# ═══════════════════════════════════════════════════════════════════════════
# Project Store
# ═══════════════════════════════════════════════════════════════════════════


class ProjectStore:
    """
    JSON file-backed store for all Helos projects and ideas.

    Data format:
    {
        "version": "1.0",
        "last_updated": "2026-05-27T...",
        "projects": { id: {...}, ... },
        "ideas": { id: {...}, ... }
    }
    """

    def __init__(self, path: Path | None = None):
        self.path = path or DEFAULT_STORE_PATH
        self._data: dict[str, Any] = {"version": "1.0", "last_updated": "", "projects": {}, "ideas": {}}
        self.load()

    # ── Load / Save ──────────────────────────────────────────────────────

    def load(self) -> None:
        """Load data from JSON file."""
        if self.path.exists():
            try:
                raw = self.path.read_text(encoding="utf-8")
                self._data = json.loads(raw)
                logger.debug(f"Loaded {len(self._data.get('projects', {}))} projects from {self.path}")
            except (json.JSONDecodeError, IOError) as e:
                logger.warning(f"Could not load {self.path}: {e}. Starting fresh.")
                self._data = {"version": "1.0", "last_updated": "", "projects": {}, "ideas": {}}
        else:
            self._data = {"version": "1.0", "last_updated": "", "projects": {}, "ideas": {}}

    def save(self) -> None:
        """Atomically save data to JSON file."""
        from datetime import datetime, timezone
        self._data["last_updated"] = datetime.now(timezone.utc).isoformat()
        content = json.dumps(self._data, indent=2, ensure_ascii=False, default=str) + "\n"

        # Atomic write: write to temp file, then rename
        dir_path = self.path.parent
        dir_path.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=str(dir_path), suffix=".json.tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp_path, self.path)
            logger.debug(f"Saved {len(self._data.get('projects', {}))} projects to {self.path}")
        except Exception:
            # Clean up temp file on failure
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            raise

    # ── Projects ─────────────────────────────────────────────────────────

    def add_project(self, project: Project) -> None:
        """Add a new project."""
        self._data["projects"][project.id] = project.to_dict()
        self.save()
        logger.info(f"Added project: {project.id} — {project.title}")

    def get_project(self, project_id: str) -> Project | None:
        """Get a project by ID."""
        raw = self._data.get("projects", {}).get(project_id)
        if raw:
            return Project.from_dict(raw.copy())
        return None

    def update_project(self, project: Project) -> None:
        """Update an existing project."""
        from datetime import datetime, timezone
        project.updated_at = datetime.now(timezone.utc).isoformat()
        self._data["projects"][project.id] = project.to_dict()
        self.save()

    def delete_project(self, project_id: str) -> bool:
        """Delete a project. Returns True if found and deleted."""
        if project_id in self._data.get("projects", {}):
            del self._data["projects"][project_id]
            self.save()
            logger.info(f"Deleted project: {project_id}")
            return True
        return False

    def list_projects(
        self,
        phase: str | None = None,
        priority: str | None = None,
        agent: str | None = None,
        component: str | None = None,
        active_only: bool = False,
        done_only: bool = False,
    ) -> list[Project]:
        """List projects with optional filters."""
        results = []
        for raw in self._data.get("projects", {}).values():
            proj = Project.from_dict(raw.copy())
            if phase and proj.phase != phase:
                continue
            if priority and proj.priority != priority:
                continue
            if agent and proj.agent_owner != agent:
                continue
            if component and proj.helos_component != component:
                continue
            if active_only and not proj.is_active:
                continue
            if done_only and not proj.is_done:
                continue
            results.append(proj)
        # Sort by priority (critical first), then updated_at
        priority_order = {"critical": 0, "high": 1, "normal": 2, "low": 3, "wishlist": 4}
        results.sort(key=lambda p: (priority_order.get(p.priority, 99), p.created_at), reverse=False)
        return results

    @property
    def projects(self) -> list[Project]:
        """All projects."""
        return [Project.from_dict(raw.copy()) for raw in self._data.get("projects", {}).values()]

    @property
    def project_count(self) -> int:
        return len(self._data.get("projects", {}))

    # ── Ideas ────────────────────────────────────────────────────────────

    def add_idea(self, idea: ProjectIdea) -> None:
        """Add a new project idea."""
        self._data["ideas"][idea.id] = idea.to_dict()
        self.save()

    def get_idea(self, idea_id: str) -> ProjectIdea | None:
        """Get an idea by ID."""
        raw = self._data.get("ideas", {}).get(idea_id)
        if raw:
            return ProjectIdea.from_dict(raw.copy())
        return None

    def update_idea(self, idea: ProjectIdea) -> None:
        """Update an existing idea."""
        self._data["ideas"][idea.id] = idea.to_dict()
        self.save()

    def delete_idea(self, idea_id: str) -> bool:
        """Delete an idea."""
        if idea_id in self._data.get("ideas", {}):
            del self._data["ideas"][idea_id]
            self.save()
            return True
        return False

    def list_ideas(self, status_filter: str | None = None) -> list[ProjectIdea]:
        """List ideas with optional status filter."""
        results = []
        for raw in self._data.get("ideas", {}).values():
            idea = ProjectIdea.from_dict(raw.copy())
            if status_filter and idea.status != status_filter:
                continue
            results.append(idea)
        priority_order = {"critical": 0, "high": 1, "normal": 2, "low": 3, "wishlist": 4}
        results.sort(key=lambda i: (priority_order.get(i.priority, 99), i.created_at))
        return results

    @property
    def ideas(self) -> list[ProjectIdea]:
        """All ideas."""
        return [ProjectIdea.from_dict(raw.copy()) for raw in self._data.get("ideas", {}).values()]

    @property
    def idea_count(self) -> int:
        return len(self._data.get("ideas", {}))

    # ── Summary ──────────────────────────────────────────────────────────

    def summary(self) -> dict[str, Any]:
        """Get a summary of all projects and ideas."""
        projects = self.projects
        ideas = self.ideas

        phase_counts: dict[str, int] = {}
        for p in projects:
            phase_counts[p.phase] = phase_counts.get(p.phase, 0) + 1

        component_gaps: dict[str, int] = {}
        for i in ideas:
            if i.status == "pending":
                comp = i.helos_component or "uncategorized"
                component_gaps[comp] = component_gaps.get(comp, 0) + 1

        active = [p for p in projects if p.is_active]
        done = [p for p in projects if p.is_done]

        total_tasks = sum(len(p.tasks) for p in projects)
        done_tasks = sum(
            1 for p in projects for t in p.tasks if t.status == "done"
        )

        return {
            "total_projects": len(projects),
            "active_projects": len(active),
            "completed_projects": len(done),
            "phase_breakdown": phase_counts,
            "total_tasks": total_tasks,
            "completed_tasks": done_tasks,
            "total_ideas": len(ideas),
            "pending_ideas": sum(1 for i in ideas if i.status == "pending"),
            "component_gaps": component_gaps,
        }
