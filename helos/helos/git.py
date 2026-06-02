"""
Helos Git — Version Control Governance for the Entire System.

Kali is the goddess of time and change. This module is her instrument:
every modification to the Helos codebase flows through here.

Agents don't call `git` directly. They call helos.git. This ensures:
- Every change is committed with a proper message
- Every agent works on its own branch
- No uncommitted changes are left dangling
- The timeline of the codebase is always clean and reversible

Usage by agents:
    from helos.git import git

    # Record a change
    git.commit(files=["helos/agents/kali.py"], message="feat: add scan phase")

    # Create a branch for agent work
    git.branch_create("thoth/research-enochian")

    # Check status
    status = git.status()

    # Merge after verification
    git.merge("kali/cull-2026-05-27")

Philosophy:
    "Every line of code has a reason. Every reason has a commit.
     Every commit has a name. Every name tells the story of the system."
                                                            — Kali's Git Creed
"""

from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.git")


# ════════════════════════════════════════════════════════════════════════════
# Domain Models
# ════════════════════════════════════════════════════════════════════════════


class ChangeType(Enum):
    """Types of changes an agent can make."""
    FEAT = "feat"           # New feature
    FIX = "fix"             # Bug fix
    REFACTOR = "refactor"   # Code restructuring
    CLEAN = "clean"         # Dead code removal, formatting
    DOCS = "docs"           # Documentation
    TEST = "test"           # Test additions/changes
    BUILD = "build"         # Build system, dependencies
    CONFIG = "config"       # Configuration changes
    RESEARCH = "research"   # Research output
    CULL = "cull"           # Kali cull operations
    SYNC = "sync"           # Vault sync, file synchronization
    MERGE = "merge"         # Branch merges


@dataclass
class FileChange:
    """A single file change to be committed."""
    path: Path
    change_type: ChangeType
    description: str = ""
    agent: str = "unknown"


@dataclass
class CommitInfo:
    """Information about a git commit."""
    hash: str
    short_hash: str
    author: str
    email: str
    date: str
    message: str
    files_changed: int = 0
    insertions: int = 0
    deletions: int = 0


@dataclass
class BranchInfo:
    """Information about a git branch."""
    name: str
    is_current: bool
    is_remote: bool
    last_commit: str = ""
    last_commit_date: str = ""
    ahead: int = 0
    behind: int = 0


@dataclass
class RepoStatus:
    """Full status of the git repository."""
    is_clean: bool
    current_branch: str
    ahead: int
    behind: int
    staged: list[str]
    modified: list[str]
    untracked: list[str]
    agent_branches: list[BranchInfo]
    last_commit: CommitInfo | None


# ════════════════════════════════════════════════════════════════════════════
# Git Governance Engine
# ════════════════════════════════════════════════════════════════════════════


class GitGovernance:
    """
    Central git operations for the entire Helos system.

    All agents use this module instead of calling git directly.
    This ensures consistent commit messages, branch management,
    and auto-commit behavior.
    """

    def __init__(self, workdir: Path | None = None):
        self.workdir = workdir or Path(__file__).resolve().parent.parent

    # ── Core Git Operations ─────────────────────────────────────────────

    def _run(
        self,
        args: list[str],
        check: bool = True,
        capture: bool = True,
        text: bool = True,
    ) -> subprocess.CompletedProcess:
        """Run a git command in the working directory."""
        cmd = ["git"] + args
        logger.debug(f"git {' '.join(args)}")
        return subprocess.run(
            cmd,
            cwd=str(self.workdir),
            check=check,
            capture_output=capture,
            text=text,
        )

    # ── Status & Information ────────────────────────────────────────────

    def status(self) -> RepoStatus:
        """Get full repository status including agent branches."""
        # Basic status
        result = self._run(["status", "--porcelain", "-b"], check=False)
        lines = result.stdout.strip().split("\n") if result.stdout.strip() else []

        current_branch = "main"
        ahead = 0
        behind = 0
        staged = []
        modified = []
        untracked = []

        for line in lines:
            if line.startswith("##"):
                # Branch info: ## main...origin/main [ahead 1, behind 2]
                parts = line[3:].split("...")
                current_branch = parts[0].strip()
                if len(parts) > 1 and "[" in parts[1]:
                    # Parse ahead/behind
                    info = parts[1].split("[")[1].rstrip("]")
                    for segment in info.split(","):
                        segment = segment.strip()
                        if segment.startswith("ahead "):
                            ahead = int(segment.split(" ")[1])
                        elif segment.startswith("behind "):
                            behind = int(segment.split(" ")[1])
            elif len(line) >= 2:
                index_status = line[0]
                work_status = line[1]
                filepath = line[3:].strip()
                if index_status != " " and index_status != "?":
                    staged.append(filepath)
                if work_status == "M":
                    modified.append(filepath)
                if work_status == "D":
                    modified.append(filepath)

        # Untrained files
        untracked_result = self._run(["ls-files", "--others", "--exclude-standard"], check=False)
        if untracked_result.stdout.strip():
            untracked = untracked_result.stdout.strip().split("\n")

        is_clean = not staged and not modified and not untracked

        # Agent branches (branches with agent prefixes)
        agent_branches = self._get_agent_branches()
        is_clean = not staged and not modified and not untracked

        # Last commit
        last_commit = self._get_last_commit()

        return RepoStatus(
            is_clean=is_clean,
            current_branch=current_branch,
            ahead=ahead,
            behind=behind,
            staged=staged,
            modified=modified,
            untracked=untracked,
            agent_branches=agent_branches,
            last_commit=last_commit,
        )

    def _get_agent_branches(self) -> list[BranchInfo]:
        """Get all agent-specific branches."""
        agent_prefixes = [
            "kali/", "thoth/", "vishwakarma/", "hermes/",
            "architect/", "scribe/", "researcher/", "cultivator/",
        ]

        result = self._run(
            ["for-each-ref", "--format=%(refname:short)|%(HEAD)|%(authordate:iso)|%(objectname:short)", "refs/heads/"],
            check=False,
        )

        current = self._run(["branch", "--show-current"], check=False).stdout.strip()

        branches = []
        if result.stdout.strip():
            for line in result.stdout.strip().split("\n"):
                parts = line.split("|")
                if len(parts) >= 4:
                    name = parts[0]
                    date = parts[2]
                    commit_hash = parts[3]

                    branches.append(BranchInfo(
                        name=name,
                        is_current=name == current,
                        is_remote=False,
                        last_commit=commit_hash,
                        last_commit_date=date,
                    ))

        # Also check remote agent branches
        self._run(["fetch", "--all"], check=False)
        remote_result = self._run(
            ["for-each-ref", "--format=%(refname:short)|%(authordate:iso)|%(objectname:short)", "refs/remotes/origin/"],
            check=False,
        )
        if remote_result.stdout.strip():
            for line in remote_result.stdout.strip().split("\n"):
                parts = line.split("|")
                if len(parts) >= 3:
                    name = parts[0].replace("origin/", "")
                    is_agent = any(name.startswith(prefix) for prefix in agent_prefixes)
                    if is_agent and not any(b.name == name for b in branches):
                        branches.append(BranchInfo(
                            name=name,
                            is_current=False,
                            is_remote=True,
                            last_commit=parts[2],
                            last_commit_date=parts[1],
                        ))

        return sorted(branches, key=lambda b: b.last_commit_date, reverse=True)

    def _get_last_commit(self) -> CommitInfo | None:
        """Get information about the last commit."""
        result = self._run(
            ["log", "-1", "--format=%H|%h|%an|%ae|%ai|%s"],
            check=False,
        )
        if not result.stdout.strip():
            return None

        parts = result.stdout.strip().split("|", 5)
        if len(parts) < 6:
            return None

        # Get file stats
        stat_result = self._run(
            ["log", "-1", "--format=%H", "--shortstat"],
            check=False,
        )
        files_changed = 0
        insertions = 0
        deletions = 0
        if stat_result.stdout.strip():
            stat_lines = stat_result.stdout.strip().split("\n")
            if len(stat_lines) > 1:
                stat_parts = stat_lines[1].split(",")
                for part in stat_parts:
                    part = part.strip()
                    if "file" in part:
                        files_changed = int(part.split()[0])
                    elif "insertion" in part:
                        insertions = int(part.split()[0].lstrip("+"))
                    elif "deletion" in part:
                        deletions = int(part.split()[0].lstrip("-"))

        return CommitInfo(
            hash=parts[0],
            short_hash=parts[1],
            author=parts[2],
            email=parts[3],
            date=parts[4],
            message=parts[5],
            files_changed=files_changed,
            insertions=insertions,
            deletions=deletions,
        )

    def log(self, max_count: int = 20, branch: str | None = None) -> list[CommitInfo]:
        """Get recent commit history."""
        args = ["log", f"--max-count={max_count}", "--format=%H|%h|%an|%ae|%ai|%s"]
        if branch:
            args.append(branch)

        result = self._run(args, check=False)
        commits = []

        if result.stdout.strip():
            for line in result.stdout.strip().split("\n"):
                parts = line.split("|", 5)
                if len(parts) >= 6:
                    commits.append(CommitInfo(
                        hash=parts[0],
                        short_hash=parts[1],
                        author=parts[2],
                        email=parts[3],
                        date=parts[4],
                        message=parts[5],
                    ))

        return commits

    # ── Branch Management ───────────────────────────────────────────────

    def branch_create(
        self,
        name: str,
        base: str = "main",
        checkout: bool = False,
    ) -> str:
        """
        Create a new branch for an agent operation.

        Args:
            name: Branch name (e.g., "kali/cull-2026-05-27")
            base: Base branch to create from
            checkout: Whether to switch to the new branch

        Returns:
            The branch name
        """
        # Ensure base is up to date
        current = self._run(["branch", "--show-current"], check=False).stdout.strip()

        if current != base:
            self._run(["checkout", base], check=False)

        self._run(["pull", "origin", base], check=False)

        # Create branch
        if checkout:
            self._run(["checkout", "-b", name], check=True)
        else:
            self._run(["branch", name], check=True)

        logger.info(f"Created branch: {name} (from {base})")
        return name

    def branch_exists(self, name: str) -> bool:
        """Check if a branch exists."""
        result = self._run(["branch", "--list", name], check=False)
        return bool(result.stdout.strip())

    def branch_delete(self, name: str, force: bool = False) -> None:
        """Delete a branch."""
        flag = "-D" if force else "-d"
        self._run(["branch", flag, name], check=True)
        logger.info(f"Deleted branch: {name}")

    def branch_list(self, include_remote: bool = False) -> list[str]:
        """List all local agent branches."""
        result = self._run(["branch", "--format=%(refname:short)"], check=False)
        branches = []
        if result.stdout.strip():
            prefixes = ["kali/", "thoth/", "vishwakarma/", "hermes/", "architect/", "scribe/", "researcher/", "cultivator/"]
            for line in result.stdout.strip().split("\n"):
                name = line.strip()
                if any(name.startswith(p) for p in prefixes):
                    branches.append(name)
        return sorted(branches)

    # ── Commit Operations ───────────────────────────────────────────────

    def stage(self, files: list[str | Path] | None = None) -> None:
        """Stage files for commit. If files is None, stage all changes."""
        if files:
            for f in files:
                self._run(["add", str(f)], check=True)
        else:
            self._run(["add", "-A"], check=True)

    def commit(
        self,
        files: list[str | Path] | None = None,
        message: str = "",
        change_type: ChangeType | None = None,
        agent: str = "helos",
        scope: str | None = None,
        push: bool = False,
    ) -> str:
        """
        Create a commit with a conventional commit message.

        This is the primary method all agents should use to commit changes.

        Args:
            files: Specific files to commit. None = stage all.
            message: Commit message body
            change_type: Type of change (FEAT, FIX, CLEAN, etc.)
            agent: Name of the agent making the change
            scope: Component scope (e.g., "agents", "kernel", "memory")
            push: Whether to push after committing

        Returns:
            The commit hash

        Example:
            git.commit(
                files=["helos/agents/kali.py"],
                message="add scan phase for import dependency graph",
                change_type=ChangeType.FEAT,
                agent="kali",
                scope="agents",
            )
        """
        # Stage
        self.stage(files)

        # Check if there's anything to commit
        status = self._run(["status", "--porcelain"], check=False)
        if not status.stdout.strip():
            logger.info("Nothing to commit — working tree clean")
            return ""

        # Build conventional commit message
        commit_msg = self._build_commit_message(message, change_type, agent, scope)

        # Commit
        self._run(["commit", "-m", commit_msg], check=True)

        # Get hash
        result = self._run(["rev-parse", "HEAD"], check=True)
        commit_hash = result.stdout.strip()

        logger.info(f"Committed: {commit_hash[:8]} — {commit_msg.split(chr(10))[0]}")

        # Push if requested
        if push:
            self.push()

        return commit_hash

    def _build_commit_message(
        self,
        message: str,
        change_type: ChangeType | None,
        agent: str,
        scope: str | None,
    ) -> str:
        """Build a conventional commit message."""
        # Determine change type from agent name if not specified
        if change_type is None:
            type_map = {
                "kali": ChangeType.CLEAN,
                "thoth": ChangeType.RESEARCH,
                "vishwakarma": ChangeType.REFACTOR,
                "hermes": ChangeType.FEAT,
                "architect": ChangeType.REFACTOR,
                "scribe": ChangeType.DOCS,
                "cultivator": ChangeType.FEAT,
            }
            change_type = type_map.get(agent.lower(), ChangeType.FEAT)

        # Build type(scope): message
        prefix = change_type.value
        if scope:
            prefix = f"{prefix}({scope})"
        else:
            prefix = f"{prefix}"

        # First line: type(scope): message
        first_line = f"{prefix}: {message}" if message else prefix

        # Footer: agent attribution
        footer = f"\n\nAgent: {agent}\nTimestamp: {datetime.now(timezone.utc).isoformat()}"

        return first_line + footer

    # ── Auto-Commit for Agents ──────────────────────────────────────────

    def auto_commit(
        self,
        agent: str,
        reason: str = "auto-save",
        push: bool = False,
    ) -> str:
        """
        Check for uncommitted changes and auto-commit them.

        This is called by agents after any file modification.
        It:
        1. Checks if there are uncommitted changes
        2. Stages all changes
        3. Creates a descriptive commit
        4. Optionally pushes

        Args:
            agent: Name of the agent triggering the auto-commit
            reason: Short description of why changes were made

        Returns:
            Commit hash, or empty string if nothing to commit
        """
        status = self.status()

        if status.is_clean:
            return ""

        # Determine change type from reason
        reason_lower = reason.lower()
        if any(w in reason_lower for w in ["remov", "delet", "cull", "prun", "clean"]):
            change_type = ChangeType.CLEAN
        elif any(w in reason_lower for w in ["fix", "bug", "repair"]):
            change_type = ChangeType.FIX
        elif any(w in reason_lower for w in ["research", "study", "analyz"]):
            change_type = ChangeType.RESEARCH
        elif any(w in reason_lower for w in ["doc", "comment", "readme"]):
            change_type = ChangeType.DOCS
        elif any(w in reason_lower for w in ["refactor", "restructur", "reorganiz"]):
            change_type = ChangeType.REFACTOR
        else:
            change_type = ChangeType.FEAT

        changed_files = status.staged + status.modified
        scope = self._detect_scope(changed_files)

        return self.commit(
            message=f"[{agent}] {reason}",
            change_type=change_type,
            agent=agent,
            scope=scope,
            push=push,
        )

    def _detect_scope(self, files: list[str]) -> str | None:
        """Detect the scope from a list of changed files."""
        if not files:
            return None

        # Map file paths to scopes
        scope_map = {
            "kernel": "kernel",
            "memory": "memory",
            "knowledge": "knowledge",
            "agents": "agents",
            "cli": "cli",
            "esoteric": "esoteric",
            "helen": "helen",
            "lingua": "lingua",
            "meta": "meta",
            "persona": "persona",
            "reflection": "reflection",
            "research": "research",
            "thoth": "thoth",
            "ui": "ui",
            "context": "context",
            "bridge": "bridge",
            "launcher": "launcher",
        }

        for f in files:
            parts = f.split("/")
            if len(parts) >= 2:
                module = parts[1] if parts[0] == "helos" else parts[0]
                if module in scope_map:
                    return scope_map[module]

        return None

    # ── Merge Operations ────────────────────────────────────────────────

    def merge(
        self,
        branch: str,
        strategy: str = "merge",  # "merge", "squash", "rebase"
        delete_after: bool = False,
        push: bool = False,
    ) -> str:
        """
        Merge an agent branch into the current branch.

        Args:
            branch: Branch to merge
            strategy: Merge strategy
            delete_after: Delete the branch after successful merge
            push: Push after merge

        Returns:
            Merge commit hash
        """
        current = self._run(["branch", "--show-current"], check=True).stdout.strip()

        if strategy == "squash":
            self._run(["merge", "--squash", branch], check=True)
            self._run(["commit", "-m", f"Merge {branch} (squash)"], check=True)
        elif strategy == "rebase":
            self._run(["rebase", branch], check=True)
        else:
            self._run(["merge", "--no-ff", branch, "-m", f"Merge {branch} into {current}"], check=True)

        result = self._run(["rev-parse", "HEAD"], check=True)
        merge_commit = result.stdout.strip()

        logger.info(f"Merged {branch} → {current} ({merge_commit[:8]})")

        if delete_after:
            self.branch_delete(branch)

        if push:
            self.push()

        return merge_commit

    # ── Push/Pull ───────────────────────────────────────────────────────

    def push(self, remote: str = "origin", branch: str | None = None) -> None:
        """Push to remote."""
        if branch is None:
            branch = self._run(["branch", "--show-current"], check=True).stdout.strip()
        self._run(["push", remote, branch], check=True)
        logger.info(f"Pushed {branch} → {remote}/{branch}")

    def pull(self, remote: str = "origin", branch: str | None = None) -> None:
        """Pull from remote."""
        if branch is None:
            branch = self._run(["branch", "--show-current"], check=True).stdout.strip()
        self._run(["pull", remote, branch], check=True)

    # ── Stash ───────────────────────────────────────────────────────────

    def stash(self, message: str = "") -> None:
        """Stash current changes."""
        args = ["stash", "push"]
        if message:
            args.extend(["-m", message])
        self._run(args, check=True)

    def stash_pop(self) -> None:
        """Pop the most recent stash."""
        self._run(["stash", "pop"], check=True)

    # ── Diff ────────────────────────────────────────────────────────────

    def diff(self, files: list[str] | None = None, staged: bool = False) -> str:
        """Get diff of changes."""
        args = ["diff"]
        if staged:
            args.append("--staged")
        if files:
            args.extend(["--"] + [str(f) for f in files])
        result = self._run(args, check=False)
        return result.stdout


# ════════════════════════════════════════════════════════════════════════════
# Global Instance
# ════════════════════════════════════════════════════════════════════════════

# All agents import this instance
git = GitGovernance()


# ════════════════════════════════════════════════════════════════════════════
# Decorator for Auto-Commit
# ════════════════════════════════════════════════════════════════════════════


def auto_commit_on_change(agent: str, reason: str = "auto-save", push: bool = False):
    """
    Decorator that auto-commits any file changes after a function runs.

    Usage:
        @auto_commit_on_change(agent="thoth", reason="research output")
        def research_topic(topic: str):
            # ... writes files ...
            pass
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            result = func(*args, **kwargs)
            try:
                git.auto_commit(agent=agent, reason=reason, push=push)
            except Exception as e:
                logger.warning(f"Auto-commit failed: {e}")
            return result
        wrapper.__name__ = func.__name__
        wrapper.__doc__ = func.__doc__
        return wrapper
    return decorator
