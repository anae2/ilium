"""
Helos Project Hub API — Project CRUD, idea generation, and co-planning.

Provides the API layer for project management, bridging:
- Helos kernel (projects, ideas, tasks)
- Obsidian vault (project notes, planning notes)
- Co-planning protocol (Helen ↔ Helos collaboration)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from helos.api import ObsidianAPI, CoPlanner, PROJECTS_DIR
from helos.projects.store import ProjectStore
from helos.projects.lifecycle import ProjectLifecycle
from helos.projects.ideas import IdeaGenerator
from helos.projects.models import ProjectPhase, ProjectPriority

logger = logging.getLogger("helos.api.projects")


# ═══════════════════════════════════════════════════════════════════════════
# Project Hub
# ═══════════════════════════════════════════════════════════════════════════


class ProjectHub:
    """
    API layer for project management operations.

    Endpoints conceptually:
        GET  /projects              → list projects
        GET  /projects/{id}         → project detail
        POST /projects              → create project
        PUT  /projects/{id}         → update project
        POST /projects/{id}/start   → start project
        POST /projects/{id}/archive → archive project
        GET  /projects/{id}/progress → progress report
        POST /projects/{id}/tasks   → add task
        PUT  /projects/{id}/tasks/{tid} → complete task
        GET  /ideas                 → list ideas
        POST /ideas/generate        → generate new ideas
        GET  /dashboard             → full dashboard
    """

    def __init__(
        self,
        store: ProjectStore | None = None,
        lifecycle: ProjectLifecycle | None = None,
        ideas: IdeaGenerator | None = None,
        obsidian: ObsidianAPI | None = None,
    ):
        self.store = store or ProjectStore()
        self.lifecycle = lifecycle or ProjectLifecycle(store=self.store)
        self.ideas = ideas or IdeaGenerator()
        self.obsidian = obsidian or ObsidianAPI()
        self.coplanner = CoPlanner(obsidian=self.obsidian)

    # ── Project CRUD ─────────────────────────────────────────────────────

    def list_projects(
        self,
        phase: str | None = None,
        priority: str | None = None,
        agent: str | None = None,
        component: str | None = None,
        active_only: bool = False,
    ) -> list[dict[str, Any]]:
        """List projects with filters."""
        projects = self.store.list_projects(
            phase=phase, priority=priority, agent=agent,
            component=component, active_only=active_only,
        )
        return [self._project_summary(p) for p in projects]

    def get_project(self, project_id: str) -> dict[str, Any] | None:
        """Get full project details."""
        project = self.store.get_project(project_id)
        if not project:
            return None
        return self._project_detail(project)

    def create_project(
        self,
        title: str,
        description: str = "",
        priority: str = "normal",
        component: str = "",
        agent: str = "helos",
        tags: list[str] | None = None,
        idea_id: str = "",
        create_branch: bool = True,
        create_vault_note: bool = True,
    ) -> dict[str, Any]:
        """Create a new project."""
        project = self.lifecycle.create_project(
            title=title,
            description=description,
            priority=priority,
            component=component,
            agent=agent,
            tags=tags or [],
            idea_id=idea_id,
            create_branch=create_branch,
            create_vault_note=create_vault_note,
        )
        return self._project_detail(project)

    def update_project(self, project_id: str, updates: dict[str, Any]) -> dict[str, Any] | None:
        """Update project fields."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        for key, value in updates.items():
            if hasattr(project, key) and key not in ("id", "created_at", "tasks"):
                setattr(project, key, value)

        project.updated_at = datetime.now(timezone.utc).isoformat()
        self.store.update_project(project)
        return self._project_detail(project)

    def start_project(self, project_id: str) -> dict[str, Any] | None:
        """Start a project (move to IN_PROGRESS)."""
        project = self.lifecycle.start_project(project_id)
        if not project:
            return None
        return self._project_detail(project)

    def archive_project(self, project_id: str) -> dict[str, Any] | None:
        """Archive a project."""
        project = self.lifecycle.archive_project(project_id)
        if not project:
            return None
        return self._project_detail(project)

    def delete_project(self, project_id: str) -> bool:
        """Delete a project."""
        return self.store.delete_project(project_id)

    # ── Task Operations ──────────────────────────────────────────────────

    def add_task(
        self,
        project_id: str,
        title: str,
        description: str = "",
        agent: str = "",
    ) -> dict[str, Any] | None:
        """Add a task to a project."""
        task = self.lifecycle.add_task(project_id, title, description, agent)
        if not task:
            return None
        return task.to_dict()

    def complete_task(self, project_id: str, task_id: str) -> dict[str, Any] | None:
        """Mark a task as done."""
        task = self.lifecycle.complete_task(project_id, task_id)
        if not task:
            return None
        return task.to_dict()

    def get_progress(self, project_id: str) -> dict[str, Any] | None:
        """Get project progress."""
        return self.lifecycle.get_progress(project_id)

    # ── Ideas ────────────────────────────────────────────────────────────

    def list_ideas(self, status_filter: str | None = None) -> list[dict[str, Any]]:
        """List project ideas."""
        ideas = self.store.list_ideas(status_filter=status_filter)
        return [i.to_dict() for i in ideas]

    def generate_ideas(self, max_ideas: int = 10, save: bool = True) -> list[dict[str, Any]]:
        """Generate new project ideas from gap analysis."""
        ideas = self.ideas.generate_ideas(max_ideas=max_ideas)
        if save:
            self.ideas.save_ideas(ideas)
        return [i.to_dict() for i in ideas]

    def accept_idea(self, idea_id: str) -> dict[str, Any] | None:
        """Accept an idea and convert it to a project."""
        idea = self.store.get_idea(idea_id)
        if not idea:
            return None

        project = self.lifecycle.create_project(
            title=idea.title,
            description=idea.description,
            priority=idea.priority,
            component=idea.helos_component,
            agent="helos",
            tags=[idea.helos_component] if idea.helos_component else [],
            idea_id=idea.id,
            create_branch=True,
            create_vault_note=True,
        )

        idea.status = "converted"
        idea.converted_to_project_id = project.id
        self.store.update_idea(idea)

        return self._project_detail(project)

    # ── Co-planning ──────────────────────────────────────────────────────

    def sync_planning(self) -> dict[str, Any]:
        """
        Scan Obsidian for co-planning notes and create projects from them.
        Write progress back to Obsidian for active projects.
        """
        results = {"planning_notes_found": 0, "projects_created": 0, "progress_updated": 0}

        # Scan for planning notes
        planning_notes = self.coplanner.scan_planning_notes()
        results["planning_notes_found"] = len(planning_notes)

        for note in planning_notes:
            intent = self.coplanner.parse_planning_intent(note)
            if intent.get("status") in ("draft", "approved"):
                project_id = self.coplanner.create_project_from_plan(intent)
                if project_id:
                    results["projects_created"] += 1

        # Sync progress back to Obsidian
        updated = self.coplanner.sync_all_progress()
        results["progress_updated"] = updated

        return results

    # ── Dashboard ────────────────────────────────────────────────────────

    def dashboard(self) -> dict[str, Any]:
        """Full project management dashboard."""
        store_summary = self.store.summary()
        active_projects = self.store.list_projects(active_only=True)
        pending_ideas = self.store.list_ideas(status_filter="pending")

        return {
            "summary": store_summary,
            "active_projects": [self._project_summary(p) for p in active_projects[:10]],
            "top_ideas": [i.to_dict() for i in pending_ideas[:5]],
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }

    # ── Serialization Helpers ────────────────────────────────────────────

    @staticmethod
    def _project_summary(project) -> dict[str, Any]:
        return {
            "id": project.id,
            "title": project.title,
            "phase": project.phase,
            "priority": project.priority,
            "progress_pct": project.progress_pct,
            "task_count": len(project.tasks),
            "done_count": sum(1 for t in project.tasks if t.status == "done"),
            "component": project.helos_component,
            "agent": project.agent_owner,
            "branch": project.git_branch,
            "vault_note": project.vault_note_path,
            "created": project.created_at[:10],
            "updated": project.updated_at[:10],
        }

    @staticmethod
    def _project_detail(project) -> dict[str, Any]:
        return {
            "id": project.id,
            "title": project.title,
            "description": project.description,
            "phase": project.phase,
            "priority": project.priority,
            "progress_pct": project.progress_pct,
            "tags": project.tags,
            "tasks": [t.to_dict() for t in project.tasks],
            "notes": project.notes,
            "git_branch": project.git_branch,
            "agent_owner": project.agent_owner,
            "vault_note_path": project.vault_note_path,
            "helos_component": project.helos_component,
            "gap_addressed": project.gap_addressed,
            "created_at": project.created_at,
            "updated_at": project.updated_at,
            "completed_at": project.completed_at,
        }
