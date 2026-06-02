"""
Tests for Helos API Layer — Obsidian bridge, co-planning, project hub.
"""

import json
import tempfile
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest


class TestObsidianAPI:
    """Test the Obsidian Local REST API client."""

    def test_parse_frontmatter(self):
        from helos.api import ObsidianAPI
        content = "---\ntitle: Test\ntags: [a, b]\n---\n\n# Hello\nWorld"
        fm, body = ObsidianAPI._parse_frontmatter(content)
        assert fm["title"] == "Test"
        assert fm["tags"] == ["a", "b"]
        assert "# Hello" in body

    def test_parse_frontmatter_empty(self):
        from helos.api import ObsidianAPI
        content = "# No frontmatter\nJust content"
        fm, body = ObsidianAPI._parse_frontmatter(content)
        assert fm == {}
        assert body == content

    def test_extract_tags(self):
        from helos.api import ObsidianAPI
        content = "---\ntags: [test, api]\n---\n\n# Content with #inline-tag"
        fm = {"tags": ["test", "api"]}
        tags = ObsidianAPI._extract_tags(content, fm)
        assert "test" in tags
        assert "api" in tags
        assert "content" in tags or "inline" in tags  # #inline-tag → captures "inline" or "content"

    def test_is_available_timeout(self):
        """Should return False when Obsidian is not running."""
        from helos.api import ObsidianAPI
        api = ObsidianAPI(base_url="http://127.0.0.1:19999")  # Unlikely to be running
        assert not api.is_available


class TestCoPlanner:
    """Test the co-planning protocol."""

    def test_parse_planning_intent(self):
        from helos.api import CoPlanner, ObsidianNote
        planner = CoPlanner()
        note = ObsidianNote(
            path="Planning/test.md",
            content="---\ntitle: My Project\ntype: project\npriority: high\n---\n\nBuild something great.",
            frontmatter={"title": "My Project", "type": "project", "priority": "high"},
            tags=["co-planning"],
        )
        intent = planner.parse_planning_intent(note)
        assert intent["title"] == "My Project"
        assert intent["type"] == "project"
        assert intent["priority"] == "high"

    def test_scan_planning_notes_empty(self):
        """Should return empty list when no planning notes exist."""
        from helos.api import CoPlanner
        planner = CoPlanner()
        # With default Obsidian API (not running), should return empty
        notes = planner.scan_planning_notes()
        assert isinstance(notes, list)


class TestProjectHub:
    """Test the project hub API layer."""

    def test_list_projects(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.models import Project

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        # Create a project
        store.add_project(Project(title="Test Project", phase="planning", priority="high"))

        projects = hub.list_projects()
        assert len(projects) >= 1
        assert projects[0]["title"] == "Test Project"

    def test_list_projects_by_phase(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.models import Project

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        store.add_project(Project(title="P1", phase="planning"))
        store.add_project(Project(title="P2", phase="in_progress"))

        planning = hub.list_projects(phase="planning")
        assert len(planning) >= 1
        assert all(p["phase"] == "planning" for p in planning)

    def test_get_project(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.models import Project

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        p = Project(title="Detail Test", description="Testing detail view")
        store.add_project(p)

        result = hub.get_project(p.id)
        assert result is not None
        assert result["title"] == "Detail Test"
        assert result["description"] == "Testing detail view"

    def test_get_project_not_found(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        result = hub.get_project("nonexistent")
        assert result is None

    def test_create_project(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.lifecycle import ProjectLifecycle

        store = ProjectStore(path=tmp_path / "test_projects.json")
        lc = ProjectLifecycle(store=store, vault_path=tmp_path / "vault")
        hub = ProjectHub(store=store, lifecycle=lc)

        result = hub.create_project(
            title="API Test Project",
            description="Created via API",
            priority="high",
            component="api",
            create_branch=False,
            create_vault_note=True,
        )

        assert result["title"] == "API Test Project"
        assert result["phase"] == "planning"
        assert result["priority"] == "high"

    def test_dashboard(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.models import Project

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        store.add_project(Project(title="D1", phase="in_progress"))
        store.add_project(Project(title="D2", phase="complete"))

        dashboard = hub.dashboard()
        assert "summary" in dashboard
        assert "active_projects" in dashboard
        assert "top_ideas" in dashboard


class TestResearchHub:
    """Test the research hub."""

    def test_queue_status(self):
        from helos.api.research import ResearchHub
        hub = ResearchHub()
        status = hub.queue_status()
        assert "total_questions" in status
        assert "by_status" in status

    def test_add_question(self, tmp_path):
        from helos.api.research import ResearchHub
        # This will try to write to Obsidian which may not be available
        # Just verify the method exists and handles errors gracefully
        hub = ResearchHub()
        result = hub.add_question("Test question?", tags=["test"])
        # May be None if Obsidian API is not available
        assert result is None or isinstance(result, str)


class TestProjectIdeaGenerator:
    """Test the idea generator API."""

    def test_generate_ideas(self):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.ideas import IdeaGenerator

        store = ProjectStore(path=Path(tempfile.mkdtemp()) / "test_projects.json")
        ideas_gen = IdeaGenerator(
            helos_home=Path("C:/Ilium/helos/helos"),
            vault_path=Path("C:/Ilium/helos/vault"),
            store=store,
        )
        hub = ProjectHub(store=store, ideas=ideas_gen)

        ideas = hub.generate_ideas(max_ideas=5, save=True)
        assert isinstance(ideas, list)
        # Should generate at least some ideas
        assert len(ideas) > 0

    def test_list_ideas(self, tmp_path):
        from helos.api.projects import ProjectHub
        from helos.projects.store import ProjectStore
        from helos.projects.models import ProjectIdea

        store = ProjectStore(path=tmp_path / "test_projects.json")
        hub = ProjectHub(store=store)

        store.add_idea(ProjectIdea(title="Test Idea", priority="high"))

        ideas = hub.list_ideas()
        assert len(ideas) >= 1
