"""
Helos Project Lifecycle — Create, manage, and track project progress.

Integrates with:
- helos.git for branch creation and commits
- helos.knowledge.obsidian for vault note generation
- helos.projects.store for persistence
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from helos.projects.models import (
    Project, ProjectIdea, ProjectPhase, ProjectPriority, Task, TaskStatus, _new_id, _now, _slugify
)
from helos.projects.store import ProjectStore

logger = logging.getLogger("helos.projects.lifecycle")


# ═══════════════════════════════════════════════════════════════════════════
# Project Lifecycle
# ═══════════════════════════════════════════════════════════════════════════


class ProjectLifecycle:
    """
    Manages the full project lifecycle from idea to completion.

    Workflow:
    1. Idea generated → stored in ideas list
    2. Idea accepted → converted to project, branch created, vault note written
    3. Tasks added → tracked in project
    4. Tasks completed → progress updated
    5. All tasks done → project marked complete
    """

    def __init__(self, store: ProjectStore | None = None, vault_path: Path | None = None):
        self.store = store or ProjectStore()
        self.vault_path = vault_path or Path("C:/Ilium/helos/vault")

    # ── Project CRUD ─────────────────────────────────────────────────────

    def create_project(
        self,
        title: str,
        description: str = "",
        priority: str = ProjectPriority.NORMAL.value,
        component: str = "",
        agent: str = "helos",
        tags: list[str] | None = None,
        idea_id: str = "",
        create_branch: bool = True,
        create_vault_note: bool = True,
    ) -> Project:
        """
        Create a new project.

        Args:
            title: Project title
            description: What this project accomplishes
            priority: critical, high, normal, low, wishlist
            component: Which Helos subsystem (agents, memory, knowledge, etc.)
            agent: Owning agent
            tags: Free-form tags
            idea_id: Source idea ID if converted from idea
            create_branch: Whether to create a git branch
            create_vault_note: Whether to create a vault note

        Returns:
            The created Project
        """
        project = Project(
            id=_new_id("proj"),
            title=title,
            description=description,
            phase=ProjectPhase.PLANNING.value,
            priority=priority,
            tags=tags or [],
            agent_owner=agent,
            helos_component=component,
            idea_id=idea_id,
        )

        # Create git branch
        if create_branch:
            branch_name = f"helos/project-{project.slug}"
            try:
                from helos.git import git
                git.branch_create(branch_name, checkout=False)
                project.git_branch = branch_name
                logger.info(f"Created branch: {branch_name}")
            except Exception as e:
                logger.warning(f"Could not create branch {branch_name}: {e}")

        # Create vault note
        if create_vault_note:
            note_path = self._create_vault_note(project)
            project.vault_note_path = str(note_path)

        # Save
        self.store.add_project(project)

        # Update source idea if applicable
        if idea_id:
            idea = self.store.get_idea(idea_id)
            if idea:
                idea.status = "converted"
                idea.converted_to_project_id = project.id
                self.store.update_idea(idea)

        # Commit
        try:
            from helos.git import git
            git.commit(
                message=f"Create project: {title}",
                change_type=git.ChangeType.FEAT if hasattr(git, 'ChangeType') else None,
                agent=agent,
                scope="projects",
            )
        except Exception:
            pass

        logger.info(f"Created project: {project.id} — {title}")
        return project

    def start_project(self, project_id: str) -> Project | None:
        """Move a project from PLANNING to IN_PROGRESS."""
        project = self.store.get_project(project_id)
        if not project:
            logger.warning(f"Project not found: {project_id}")
            return None

        project.phase = ProjectPhase.IN_PROGRESS.value
        project.updated_at = _now()
        self.store.update_project(project)

        # Switch to project branch
        if project.git_branch:
            try:
                from helos.git import git
                git._run(["checkout", project.git_branch], check=False)
            except Exception:
                pass

        logger.info(f"Started project: {project.title}")
        return project

    def complete_project(self, project_id: str) -> Project | None:
        """Mark a project as COMPLETE."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        project.phase = ProjectPhase.COMPLETE.value
        project.completed_at = _now()
        project.updated_at = _now()
        self.store.update_project(project)

        logger.info(f"Completed project: {project.title}")
        return project

    def archive_project(self, project_id: str) -> Project | None:
        """Archive a completed project."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        project.phase = ProjectPhase.ARCHIVED.value
        project.updated_at = _now()
        self.store.update_project(project)

        logger.info(f"Archived project: {project.title}")
        return project

    # ── Task Management ──────────────────────────────────────────────────

    def add_task(
        self,
        project_id: str,
        title: str,
        description: str = "",
        agent: str = "",
    ) -> Task | None:
        """Add a task to a project."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        task = Task(
            title=title,
            description=description,
            project_id=project_id,
            agent=agent or project.agent_owner,
        )
        project.tasks.append(task)
        self.store.update_project(project)
        logger.info(f"Added task to {project.title}: {title}")
        return task

    def complete_task(self, project_id: str, task_id: str) -> Task | None:
        """Mark a task as done."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        for task in project.tasks:
            if task.id == task_id:
                task.status = TaskStatus.DONE.value
                task.completed_at = _now()
                self.store.update_project(project)
                logger.info(f"Completed task: {task.title}")

                # Check if all tasks are done
                if project.progress_pct == 100:
                    logger.info(f"All tasks complete for: {project.title}")

                return task

        return None

    def get_progress(self, project_id: str) -> dict[str, Any] | None:
        """Get detailed progress for a project."""
        project = self.store.get_project(project_id)
        if not project:
            return None

        total = len(project.tasks)
        done = sum(1 for t in project.tasks if t.status == TaskStatus.DONE.value)
        in_progress = sum(1 for t in project.tasks if t.status == TaskStatus.IN_PROGRESS.value)
        todo = sum(1 for t in project.tasks if t.status == TaskStatus.TODO.value)

        return {
            "project_id": project.id,
            "title": project.title,
            "phase": project.phase,
            "progress_pct": project.progress_pct,
            "total_tasks": total,
            "done": done,
            "in_progress": in_progress,
            "todo": todo,
            "git_branch": project.git_branch,
            "vault_note": project.vault_note_path,
        }

    # ── Vault Note ───────────────────────────────────────────────────────

    def _create_vault_note(self, project: Project) -> Path:
        """Create a project note in the vault."""
        note_dir = self.vault_path / "Projects"
        note_dir.mkdir(parents=True, exist_ok=True)

        note_path = note_dir / f"{project.slug}.md"

        # Build note content
        lines = [
            "---",
            f"title: {project.title}",
            f"project_id: {project.id}",
            f"phase: {project.phase}",
            f"priority: {project.priority}",
            f"agent_owner: {project.agent_owner}",
            f"created: {project.created_at}",
            f"updated: {project.updated_at}",
            f"tags: [{', '.join(project.tags) if project.tags else ''}]",
            f"helos_component: {project.helos_component}",
            f"git_branch: {project.git_branch}",
            f"status: active",
            "---",
            "",
            f"# {project.title}",
            "",
            "## Overview",
            project.description,
            "",
            "## Goals",
            f"- [ ] Complete all tasks",
            "",
            "## Tasks",
        ]

        if project.tasks:
            for task in project.tasks:
                checkbox = "- [x]" if task.status == TaskStatus.DONE.value else "- [ ]"
                lines.append(f"{checkbox} {task.title}")
                if task.description:
                    lines.append(f"  - {task.description}")
        else:
            lines.append("_No tasks yet._")

        lines.extend([
            "",
            "## Progress",
            f"**{project.progress_pct}%** complete",
            "",
            "## Notes",
            "",
            "## Related Research",
            "",
            "## Progress Log",
            f"- {project.created_at[:10]}: Project created",
        ])

        content = "\n".join(lines) + "\n"
        note_path.write_text(content, encoding="utf-8")
        logger.info(f"Created vault note: {note_path}")
        return note_path

    def update_vault_note(self, project_id: str) -> None:
        """Regenerate a project's vault note from current data."""
        project = self.store.get_project(project_id)
        if not project:
            return
        self._create_vault_note(project)
