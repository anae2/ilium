"""
Helos Project CLI — Command-line interface for project management.

Usage:
    helos project list [--phase P] [--priority P] [--agent A] [--component C]
    helos project show <id>
    helos project create --title T [--description D] [--priority P] [--component C]
    helos project start <id>
    helos project task <project_id> --title T
    helos project complete-task <project_id> <task_id>
    helos project archive <id>
    helos project progress <id>
    helos project ideas [--count N] [--save]
    helos project status
    helos project export --format md|json [--output FILE]
"""

from __future__ import annotations

import json
import logging
import sys
from pathlib import Path
from typing import Any

from helos.projects.store import ProjectStore
from helos.projects.lifecycle import ProjectLifecycle
from helos.projects.models import ProjectPhase, ProjectPriority

logger = logging.getLogger("helos.projects.cli")


# ═══════════════════════════════════════════════════════════════════════════
# Formatting Helpers
# ═══════════════════════════════════════════════════════════════════════════

PHASE_ICONS = {
    "idea": "💡",
    "planning": "📋",
    "in_progress": "🔨",
    "testing": "🧪",
    "complete": "✅",
    "archived": "📦",
}

PRIORITY_ICONS = {
    "critical": "🔴",
    "high": "🟠",
    "normal": "🟡",
    "low": "🟢",
    "wishlist": "⚪",
}


def _phase_icon(phase: str) -> str:
    return PHASE_ICONS.get(phase, "❓")


def _priority_icon(priority: str) -> str:
    return PRIORITY_ICONS.get(priority, "❓")


def _truncate(text: str, max_len: int = 60) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


# ═══════════════════════════════════════════════════════════════════════════
# Command Handlers
# ═══════════════════════════════════════════════════════════════════════════


def cmd_list(args: Any) -> int:
    """List projects with filters."""
    store = ProjectStore()
    projects = store.list_projects(
        phase=args.phase,
        priority=args.priority,
        agent=args.agent,
        component=args.component,
        active_only=args.active,
        done_only=args.done,
    )

    if not projects:
        print("No projects found.")
        return 0

    print(f"\n{'═' * 70}")
    print(f"  PROJECTS ({len(projects)})")
    print(f"{'═' * 70}")
    print(f"  {'ID':<12} {'Phase':<14} {'Priority':<10} {'Progress':<10} Title")
    print(f"  {'─' * 66}")

    for p in projects:
        phase_str = f"{_phase_icon(p.phase)} {p.phase}"
        prio_str = f"{_priority_icon(p.priority)} {p.priority}"
        progress = f"{p.progress_pct:.0f}%" if p.tasks else "—"
        print(f"  {p.id:<12} {phase_str:<14} {prio_str:<10} {progress:<10} {p.title}")

    print(f"{'═' * 70}")
    return 0


def cmd_show(args: Any) -> int:
    """Show project details."""
    store = ProjectStore()
    project = store.get_project(args.project_id)

    if not project:
        print(f"Project not found: {args.project_id}")
        return 1

    print(f"\n{'═' * 60}")
    print(f"  {_phase_icon(project.phase)} {project.title}")
    print(f"{'═' * 60}")
    print(f"  ID:          {project.id}")
    print(f"  Phase:       {project.phase}")
    print(f"  Priority:    {_priority_icon(project.priority)} {project.priority}")
    print(f"  Component:   {project.helos_component or '—'}")
    print(f"  Agent:       {project.agent_owner}")
    print(f"  Branch:      {project.git_branch or '—'}")
    print(f"  Vault Note:  {project.vault_note_path or '—'}")
    print(f"  Created:     {project.created_at[:10]}")
    print(f"  Updated:     {project.updated_at[:10]}")
    if project.completed_at:
        print(f"  Completed:   {project.completed_at[:10]}")
    if project.tags:
        print(f"  Tags:        {', '.join(project.tags)}")
    print(f"\n  Description:")
    print(f"    {project.description or '—'}")

    if project.tasks:
        print(f"\n  Tasks ({sum(1 for t in project.tasks if t.status == 'done')}/{len(project.tasks)}):")
        for task in project.tasks:
            icon = "✅" if task.status == "done" else "⬜"
            agent = f" [{task.agent}]" if task.agent else ""
            print(f"    {icon} {task.title}{agent}")
            if task.description:
                print(f"       {task.description}")

    print(f"\n  Progress: {project.progress_pct}%")
    print(f"{'═' * 60}")
    return 0


def cmd_create(args: Any) -> int:
    """Create a new project."""
    lifecycle = ProjectLifecycle()
    project = lifecycle.create_project(
        title=args.title,
        description=args.description or "",
        priority=args.priority or ProjectPriority.NORMAL.value,
        component=args.component or "",
        agent=args.agent or "helos",
        tags=args.tags.split(",") if args.tags else [],
    )
    print(f"Created project: {project.id} — {project.title}")
    if project.git_branch:
        print(f"  Branch: {project.git_branch}")
    if project.vault_note_path:
        print(f"  Vault:  {project.vault_note_path}")
    return 0


def cmd_start(args: Any) -> int:
    """Start a project (move to IN_PROGRESS)."""
    lifecycle = ProjectLifecycle()
    project = lifecycle.start_project(args.project_id)
    if project:
        print(f"Started: {project.title}")
        return 0
    print(f"Project not found: {args.project_id}")
    return 1


def cmd_add_task(args: Any) -> int:
    """Add a task to a project."""
    lifecycle = ProjectLifecycle()
    task = lifecycle.add_task(
        project_id=args.project_id,
        title=args.title,
        description=args.description or "",
        agent=args.agent or "",
    )
    if task:
        print(f"Added task: {task.id} — {task.title}")
        return 0
    print(f"Project not found: {args.project_id}")
    return 1


def cmd_complete_task(args: Any) -> int:
    """Mark a task as done."""
    lifecycle = ProjectLifecycle()
    task = lifecycle.complete_task(args.project_id, args.task_id)
    if task:
        print(f"Completed: {task.title}")
        return 0
    print(f"Task or project not found")
    return 1


def cmd_archive(args: Any) -> int:
    """Archive a project."""
    lifecycle = ProjectLifecycle()
    project = lifecycle.archive_project(args.project_id)
    if project:
        print(f"Archived: {project.title}")
        return 0
    print(f"Project not found: {args.project_id}")
    return 1


def cmd_progress(args: Any) -> int:
    """Show project progress."""
    lifecycle = ProjectLifecycle()
    progress = lifecycle.get_progress(args.project_id)
    if not progress:
        print(f"Project not found: {args.project_id}")
        return 1

    print(f"\n  {progress['title']}")
    print(f"  Phase: {progress['phase']}")
    print(f"  Progress: {progress['progress_pct']}%")
    print(f"  Tasks: {progress['done']}/{progress['total_tasks']} done, "
          f"{progress['in_progress']} in progress, {progress['todo']} todo")
    return 0


def cmd_ideas(args: Any) -> int:
    """Generate project ideas."""
    from helos.projects.ideas import IdeaGenerator

    gen = IdeaGenerator()
    ideas = gen.generate_ideas(max_ideas=args.count or 10)

    if not ideas:
        print("No new ideas generated. The system looks healthy!")
        return 0

    print(f"\n{'═' * 70}")
    print(f"  PROJECT IDEAS ({len(ideas)} generated)")
    print(f"{'═' * 70}")

    for i, idea in enumerate(ideas, 1):
        status = ""
        if idea.status == "duplicate":
            status = " [DUPLICATE]"
        elif idea.status == "converted":
            status = " [IN PROGRESS]"

        print(f"\n  {i}. {_priority_icon(idea.priority)} {idea.title}{status}")
        print(f"     Component: {idea.helos_component or '—'} | "
              f"Effort: {idea.effort_estimate or '—'} | "
              f"By: {idea.suggested_by}")
        print(f"     {idea.description[:80]}")
        if idea.rationale:
            print(f"     Why: {idea.rationale[:80]}")

    print(f"\n{'═' * 70}")

    # Save ideas if requested
    if args.save:
        added = gen.save_ideas(ideas)
        print(f"  Saved {added} new ideas to project store.")

    return 0


def cmd_status(args: Any) -> int:
    """Show project management dashboard."""
    store = ProjectStore()
    summary = store.summary()

    print(f"\n{'═' * 60}")
    print(f"  HELOS PROJECT DASHBOARD")
    print(f"{'═' * 60}")
    print(f"  Projects: {summary['total_projects']} total, "
          f"{summary['active_projects']} active, "
          f"{summary['completed_projects']} completed")
    print(f"  Tasks:    {summary['completed_tasks']}/{summary['total_tasks']} completed")

    if summary['phase_breakdown']:
        print(f"\n  By Phase:")
        for phase, count in sorted(summary['phase_breakdown'].items()):
            print(f"    {_phase_icon(phase)} {phase}: {count}")

    if summary['component_gaps']:
        print(f"\n  Ideas by Component:")
        for comp, count in sorted(summary['component_gaps'].items(), key=lambda x: -x[1]):
            print(f"    {comp}: {count} ideas")

    print(f"\n  Pending Ideas: {summary['pending_ideas']}")
    print(f"{'═' * 60}")
    return 0


def cmd_export(args: Any) -> int:
    """Export projects to file or stdout."""
    store = ProjectStore()
    fmt = args.format or "json"

    if fmt == "json":
        data = {
            "projects": [p.to_dict() for p in store.projects],
            "ideas": [i.to_dict() for i in store.ideas],
        }
        output = json.dumps(data, indent=2, default=str)
    else:
        # Markdown export
        lines = ["# Helos Projects Export\n"]
        for p in store.projects:
            lines.append(f"## {p.title}")
            lines.append(f"- **ID**: {p.id}")
            lines.append(f"- **Phase**: {p.phase}")
            lines.append(f"- **Priority**: {p.priority}")
            lines.append(f"- **Progress**: {p.progress_pct}%")
            lines.append(f"- **Description**: {p.description}")
            lines.append("")

        if store.ideas:
            lines.append("## Project Ideas\n")
            for idea in store.ideas:
                lines.append(f"### {idea.title}")
                lines.append(f"- **Priority**: {idea.priority}")
                lines.append(f"- **Component**: {idea.helos_component}")
                lines.append(f"- **Description**: {idea.description}")
                lines.append("")

        output = "\n".join(lines)

    if args.output:
        Path(args.output).write_text(output, encoding="utf-8")
        print(f"Exported to {args.output}")
    else:
        print(output)

    return 0


# ═══════════════════════════════════════════════════════════════════════════
# Main Handler
# ═══════════════════════════════════════════════════════════════════════════

def handle(args: Any) -> int:
    """Route project subcommand to handler."""
    action = getattr(args, "project_action", None) or getattr(args, "action", None)

    handlers = {
        "list": cmd_list,
        "show": cmd_show,
        "create": cmd_create,
        "start": cmd_start,
        "task": cmd_add_task,
        "complete-task": cmd_complete_task,
        "archive": cmd_archive,
        "progress": cmd_progress,
        "ideas": cmd_ideas,
        "status": cmd_status,
        "export": cmd_export,
    }

    handler = handlers.get(action)
    if handler:
        return handler(args)

    print(f"Unknown project action: {action}")
    return 1
