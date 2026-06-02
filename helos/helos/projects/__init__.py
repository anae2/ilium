"""
Helos Project Management System.

Manages projects to make Helos the best possible AI assistant for Helen.
Includes idea generation, lifecycle management, and Obsidian integration.
"""

from helos.projects.models import (
    Project, ProjectIdea, ProjectPhase, ProjectPriority, Task, TaskStatus,
)
from helos.projects.store import ProjectStore
from helos.projects.lifecycle import ProjectLifecycle
from helos.projects.ideas import IdeaGenerator
from helos.projects.cli import handle as handle_project_command

__all__ = [
    "Project", "ProjectIdea", "ProjectPhase", "ProjectPriority", "Task", "TaskStatus",
    "ProjectStore", "ProjectLifecycle", "IdeaGenerator",
    "handle_project_command",
]
