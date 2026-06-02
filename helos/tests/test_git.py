"""
Tests for Helos Git — the shared version control module.

Tests verify that the GitGovernance module correctly manages
commits, branches, and auto-commit behavior.
"""

import subprocess
import tempfile
from pathlib import Path

import pytest


@pytest.fixture
def git_repo(tmp_path):
    """Create a temporary git repo for testing."""
    # Initialize git
    subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.email", "test@test.com"],
        cwd=tmp_path, check=True, capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.name", "Test"],
        cwd=tmp_path, check=True, capture_output=True,
    )

    # Create initial file and commit
    (tmp_path / "hello.py").write_text('print("hello")\n')
    subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "init"],
        cwd=tmp_path, check=True, capture_output=True,
    )

    return tmp_path


def test_status_clean(git_repo):
    """Status reports clean when no changes."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)
    status = g.status()

    assert status.is_clean
    assert status.current_branch == "main"
    assert len(status.staged) == 0
    assert len(status.modified) == 0


def test_status_detects_modified(git_repo):
    """Status detects modified files."""
    from helos.git import GitGovernance

    # Modify a file
    (git_repo / "hello.py").write_text('print("modified")\n')

    g = GitGovernance(workdir=git_repo)
    status = g.status()

    assert not status.is_clean or len(status.staged) > 0


def test_branch_create(git_repo):
    """Branch creation works."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)
    g.branch_create("kali/test-branch", checkout=True)

    result = subprocess.run(
        ["git", "branch", "--show-current"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    assert result.stdout.strip() == "kali/test-branch"


def test_branch_exists(git_repo):
    """Branch existence check works."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)

    assert g.branch_exists("main")
    assert not g.branch_exists("nonexistent")


def test_commit_creates_commit(git_repo):
    """Commit creates a git commit with proper message."""
    from helos.git import GitGovernance, ChangeType

    # Make a change
    (git_repo / "new.py").write_text('print("new")\n')

    g = GitGovernance(workdir=git_repo)
    commit_hash = g.commit(
        files=["new.py"],
        message="add new file",
        change_type=ChangeType.FEAT,
        agent="test",
    )

    assert commit_hash
    assert len(commit_hash) == 40  # Full SHA-1

    # Verify commit message
    result = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    assert "feat" in result.stdout
    assert "add new file" in result.stdout


def test_commit_conventional_format(git_repo):
    """Commit messages follow conventional format."""
    from helos.git import GitGovernance, ChangeType

    (git_repo / "feat.py").write_text("# feature\n")

    g = GitGovernance(workdir=git_repo)
    g.commit(
        files=["feat.py"],
        message="implement feature",
        change_type=ChangeType.FEAT,
        agent="test",
        scope="agents",
    )

    result = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    assert "feat(agents): implement feature" in result.stdout


def test_auto_commit_detects_changes(git_repo):
    """Auto-commit detects and commits uncommitted changes."""
    from helos.git import GitGovernance

    # Make changes
    (git_repo / "auto.py").write_text("# auto\n")

    g = GitGovernance(workdir=git_repo)
    commit_hash = g.auto_commit(agent="thoth", reason="research output")

    assert commit_hash

    # Verify it was committed
    result = subprocess.run(
        ["git", "log", "-1", "--format=%s"],
        cwd=git_repo, capture_output=True, text=True, check=True,
    )
    assert "[thoth]" in result.stdout


def test_auto_commit_nothing_clean(git_repo):
    """Auto-commit returns empty string when nothing to commit."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)
    result = g.auto_commit(agent="test", reason="nothing")

    assert result == ""


def test_stash_and_pop(git_repo):
    """Stash and pop work correctly."""
    from helos.git import GitGovernance

    # Modify an existing tracked file so git stash can capture it
    hello = git_repo / "hello.py"
    hello.write_text("# modified\n")

    g = GitGovernance(workdir=git_repo)
    g.stash(message="test stash")

    # File should be restored to original state (stashed modified version)
    content = hello.read_text(encoding="utf-8")
    assert content == 'print("hello")\n'

    # Pop
    g.stash_pop()

    # File should have modifications back
    content = hello.read_text(encoding="utf-8")
    assert content == "# modified\n"


def test_log_returns_commits(git_repo):
    """Log returns commit history."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)
    commits = g.log(max_count=5)

    assert len(commits) >= 1
    assert commits[0].message  # Most recent commit has a message


def test_detect_scope_from_files(git_repo):
    """Scope detection from file paths works."""
    from helos.git import GitGovernance

    g = GitGovernance(workdir=git_repo)

    assert g._detect_scope(["helos/agents/kali.py"]) == "agents"
    assert g._detect_scope(["helos/kernel/boot.py"]) == "kernel"
    assert g._detect_scope(["helos/memory/working.py"]) == "memory"
    assert g._detect_scope(["tests/test_foo.py"]) is None


def test_decorator_preserves_function():
    """The auto_commit_on_change decorator preserves function metadata."""
    from helos.git import auto_commit_on_change

    @auto_commit_on_change(agent="test", reason="testing")
    def my_func():
        """My docstring."""
        return 42

    assert my_func.__name__ == "my_func"
    assert my_func.__doc__ == "My docstring."
    # Don't actually call it — it would try to commit
