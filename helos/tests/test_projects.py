"""
Tests for Helos Project Management System.
"""

import json
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def tmp_store(tmp_path):
    """Create a temporary project store."""
    from helos.projects.store import ProjectStore
    store_path = tmp_path / "projects.json"
    return ProjectStore(path=store_path)


@pytest.fixture
def populated_store(tmp_store):
    """Create a store with some test data."""
    from helos.projects.models import Project, Task, ProjectIdea, _new_id

    # Add a project
    p1 = Project(
        id=_new_id("proj"),
        title="Test Project Alpha",
        description="First test project",
        phase="planning",
        priority="high",
        agent_owner="helos",
        helos_component="agents",
        tags=["test", "alpha"],
    )
    p1.tasks.append(Task(title="Task 1", project_id=p1.id, status="done"))
    p1.tasks.append(Task(title="Task 2", project_id=p1.id, status="todo"))
    tmp_store.add_project(p1)

    # Add another project
    p2 = Project(
        id=_new_id("proj"),
        title="Test Project Beta",
        description="Second test project",
        phase="in_progress",
        priority="normal",
        agent_owner="thoth",
        helos_component="knowledge",
    )
    tmp_store.add_project(p2)

    # Add an idea
    idea = ProjectIdea(
        title="Clean up dead code",
        description="Remove unused modules",
        priority="high",
        helos_component="agents",
        suggested_by="helos-ideas",
    )
    tmp_store.add_idea(idea)

    return tmp_store


class TestProjectModel:
    def test_create_project(self):
        from helos.projects.models import Project
        p = Project(title="Test", description="A test project")
        assert p.title == "Test"
        assert p.phase == "idea"
        assert p.id.startswith("proj-")

    def test_project_progress(self):
        from helos.projects.models import Project, Task
        p = Project(title="Test")
        assert p.progress_pct == 0.0

        p.tasks.append(Task(title="T1", status="done"))
        p.tasks.append(Task(title="T2", status="todo"))
        assert p.progress_pct == 50.0

    def test_project_slug(self):
        from helos.projects.models import Project
        p = Project(title="My Great Project!")
        assert p.slug == "my-great-project"

    def test_project_is_active(self):
        from helos.projects.models import Project
        p = Project(title="Test", phase="in_progress")
        assert p.is_active

        p.phase = "complete"
        assert not p.is_active

    def test_task_serialization(self):
        from helos.projects.models import Task
        t = Task(title="Test task", project_id="proj-123", status="done")
        d = t.to_dict()
        assert d["title"] == "Test task"
        assert d["status"] == "done"

        t2 = Task.from_dict(d)
        assert t2.title == "Test task"
        assert t2.project_id == "proj-123"

    def test_project_serialization(self):
        from helos.projects.models import Project, Task
        p = Project(title="Test", description="Desc")
        p.tasks.append(Task(title="T1"))

        d = p.to_dict()
        assert d["title"] == "Test"
        assert len(d["tasks"]) == 1

        p2 = Project.from_dict(d)
        assert p2.title == "Test"
        assert len(p2.tasks) == 1


class TestProjectStore:
    def test_add_and_get_project(self, tmp_store):
        from helos.projects.models import Project
        p = Project(title="Stored Project")
        tmp_store.add_project(p)

        loaded = tmp_store.get_project(p.id)
        assert loaded is not None
        assert loaded.title == "Stored Project"

    def test_update_project(self, tmp_store):
        from helos.projects.models import Project
        p = Project(title="Original")
        tmp_store.add_project(p)

        p.title = "Updated"
        tmp_store.update_project(p)

        loaded = tmp_store.get_project(p.id)
        assert loaded.title == "Updated"

    def test_delete_project(self, tmp_store):
        from helos.projects.models import Project
        p = Project(title="To Delete")
        tmp_store.add_project(p)

        assert tmp_store.delete_project(p.id)
        assert tmp_store.get_project(p.id) is None

    def test_list_projects_by_phase(self, populated_store):
        planning = populated_store.list_projects(phase="planning")
        assert len(planning) >= 1
        assert all(p.phase == "planning" for p in planning)

    def test_list_projects_by_priority(self, populated_store):
        high = populated_store.list_projects(priority="high")
        assert len(high) >= 1
        assert all(p.priority == "high" for p in high)

    def test_list_projects_by_agent(self, populated_store):
        thoth = populated_store.list_projects(agent="thoth")
        assert len(thoth) >= 1

    def test_add_and_list_ideas(self, tmp_store):
        from helos.projects.models import ProjectIdea
        idea = ProjectIdea(title="Test Idea", priority="critical")
        tmp_store.add_idea(idea)

        ideas = tmp_store.list_ideas()
        assert len(ideas) >= 1
        assert any(i.title == "Test Idea" for i in ideas)

    def test_summary(self, populated_store):
        summary = populated_store.summary()
        assert summary["total_projects"] >= 2
        assert summary["total_ideas"] >= 1
        assert "phase_breakdown" in summary

    def test_atomic_write(self, tmp_store):
        """Store should survive a write and reload."""
        from helos.projects.models import Project
        p = Project(title="Persist Test")
        tmp_store.add_project(p)

        # Reload from disk
        from helos.projects.store import ProjectStore
        store2 = ProjectStore(path=tmp_store.path)
        loaded = store2.get_project(p.id)
        assert loaded is not None
        assert loaded.title == "Persist Test"


class TestProjectLifecycle:
    def test_create_project(self, tmp_path):
        from helos.projects.lifecycle import ProjectLifecycle
        from helos.projects.store import ProjectStore

        store = ProjectStore(path=tmp_path / "test_projects.json")
        lc = ProjectLifecycle(store=store, vault_path=tmp_path / "vault")

        p = lc.create_project(
            title="Lifecycle Test",
            description="Testing lifecycle",
            priority="high",
            component="agents",
            create_branch=False,  # Don't create real branches in tests
            create_vault_note=True,
        )

        assert p.id
        assert p.title == "Lifecycle Test"
        assert p.phase == "planning"
        assert p.vault_note_path

        # Vault note should exist
        vault_note = Path(p.vault_note_path)
        assert vault_note.exists()

    def test_add_and_complete_task(self, tmp_path):
        from helos.projects.lifecycle import ProjectLifecycle
        from helos.projects.store import ProjectStore

        store = ProjectStore(path=tmp_path / "test_projects.json")
        lc = ProjectLifecycle(store=store, vault_path=tmp_path / "vault")

        p = lc.create_project(title="Task Test", create_branch=False, create_vault_note=False)
        task = lc.add_task(p.id, title="Test Task")

        assert task is not None
        assert task.title == "Test Task"

        completed = lc.complete_task(p.id, task.id)
        assert completed is not None
        assert completed.status == "done"

    def test_get_progress(self, tmp_path):
        from helos.projects.lifecycle import ProjectLifecycle
        from helos.projects.store import ProjectStore

        store = ProjectStore(path=tmp_path / "test_projects.json")
        lc = ProjectLifecycle(store=store, vault_path=tmp_path / "vault")

        p = lc.create_project(title="Progress Test", create_branch=False, create_vault_note=False)
        lc.add_task(p.id, title="T1")
        lc.add_task(p.id, title="T2")
        # Reload project from store to get tasks
        p = store.get_project(p.id)
        assert p is not None
        assert len(p.tasks) == 2
        lc.complete_task(p.id, p.tasks[0].id)

        progress = lc.get_progress(p.id)
        assert progress["total_tasks"] == 2
        assert progress["done"] == 1
        assert progress["todo"] == 1


class TestProjectIdeaGenerator:
    def test_generate_ideas(self):
        """Idea generator should produce some ideas."""
        from helos.projects.ideas import IdeaGenerator
        gen = IdeaGenerator(
            helos_home=Path("C:/Ilium/helos/helos"),
            vault_path=Path("C:/Ilium/helos/vault"),
        )
        ideas = gen.generate_ideas(max_ideas=5)
        # Should generate at least some ideas (dead code, test gaps, etc.)
        assert isinstance(ideas, list)

    def test_prioritize_ideas(self):
        """Critical ideas should come first."""
        from helos.projects.ideas import IdeaGenerator
        from helos.projects.models import ProjectIdea

        gen = IdeaGenerator()
        ideas = [
            ProjectIdea(title="Low", priority="low"),
            ProjectIdea(title="Critical", priority="critical"),
            ProjectIdea(title="Normal", priority="normal"),
            ProjectIdea(title="High", priority="high"),
        ]
        sorted_ideas = gen._prioritize_ideas(ideas)
        assert sorted_ideas[0].title == "Critical"
        assert sorted_ideas[-1].title == "Low"

    def test_deduplicate_ideas(self):
        """Duplicate ideas should be removed."""
        from helos.projects.ideas import IdeaGenerator
        from helos.projects.models import ProjectIdea

        gen = IdeaGenerator()
        ideas = [
            ProjectIdea(title="Same Title"),
            ProjectIdea(title="Same Title"),
            ProjectIdea(title="Different"),
        ]
        unique = gen._deduplicate_ideas(ideas)
        assert len(unique) == 2
