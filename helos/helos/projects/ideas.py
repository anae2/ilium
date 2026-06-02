"""
Helos Idea Generator — Analyzes gaps to suggest new projects.

Scans multiple sources to identify what Helos needs most:
1. Dead code / unused modules (from Kali scan)
2. Missing features (from architecture doc)
3. Helen's needs (from vault content)
4. Research gaps (from Research/ notes)
5. System health (from Architect survey)

Generates prioritized ProjectIdea instances.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

from helos.projects.models import ProjectIdea, ProjectPriority, _new_id, _now, _slugify
from helos.projects.store import ProjectStore

logger = logging.getLogger("helos.projects.ideas")


# ═══════════════════════════════════════════════════════════════════════════
# Idea Generator
# ═══════════════════════════════════════════════════════════════════════════


class IdeaGenerator:
    """
    Analyzes the Helos codebase, vault, and system state to generate
    project ideas that would make Helos a better AI assistant for Helen.
    """

    def __init__(
        self,
        helos_home: Path | None = None,
        vault_path: Path | None = None,
        store: ProjectStore | None = None,
    ):
        self.helos_home = helos_home or Path("C:/Ilium/helos/helos")
        self.vault_path = vault_path or Path("C:/Ilium/helos/vault")
        self.store = store or ProjectStore()

    # ── Main Entry Point ─────────────────────────────────────────────────

    def generate_ideas(self, max_ideas: int = 20) -> list[ProjectIdea]:
        """
        Run all gap analysis scans and return prioritized project ideas.

        Args:
            max_ideas: Maximum number of ideas to return

        Returns:
            List of ProjectIdea, sorted by priority (critical first)
        """
        ideas: list[ProjectIdea] = []

        # Scan 1: Dead code → cleanup projects
        ideas.extend(self._scan_dead_code())

        # Scan 2: Oversized modules → split/refactor projects
        ideas.extend(self._scan_oversized_modules())

        # Scan 3: Architecture gaps → feature projects
        ideas.extend(self._scan_architecture_gaps())

        # Scan 4: Vault content → research/personalization projects
        ideas.extend(self._scan_vault_needs())

        # Scan 5: Missing integrations → integration projects
        ideas.extend(self._scan_missing_integrations())

        # Scan 6: Test coverage → testing projects
        ideas.extend(self._scan_test_gaps())

        # Deduplicate by title similarity
        ideas = self._deduplicate_ideas(ideas)

        # Prioritize
        ideas = self._prioritize_ideas(ideas)

        # Mark already-existing projects as duplicates
        ideas = self._filter_existing(ideas)

        return ideas[:max_ideas]

    # ── Scan 1: Dead Code ────────────────────────────────────────────────

    def _scan_dead_code(self) -> list[ProjectIdea]:
        """Find modules with no importers → suggest cleanup projects."""
        ideas = []
        try:
            from helos.agents.kali import KaliAgent
            kali = KaliAgent(helos_home=self.helos_home)
            graph = kali._scan_import_graph()
            imported_by = kali._reverse_graph(graph)

            # Group dead code by subsystem
            subsystem_dead: dict[str, list[str]] = {}
            for module_name, imports in graph.items():
                importers = imported_by.get(module_name, set())
                if not importers and "_test" not in module_name:
                    parts = module_name.split(".")
                    if len(parts) >= 2:
                        subsystem = parts[1]  # e.g., "agents", "memory"
                        subsystem_dead.setdefault(subsystem, []).append(module_name)

            # Generate cleanup projects for subsystems with significant dead code
            for subsystem, modules in subsystem_dead.items():
                if len(modules) >= 3:
                    ideas.append(ProjectIdea(
                        title=f"Clean up dead code in helos.{subsystem}",
                        description=f"Remove {len(modules)} unused modules from {subsystem}: "
                                    + ", ".join(m.split(".")[-1] for m in modules[:5])
                            + (f" and {len(modules) - 5} more" if len(modules) > 5 else ""),
                        rationale=f"Dead code increases maintenance burden, confuses developers, "
                                  f"and makes the codebase harder to navigate. "
                                  f"{subsystem} has {len(modules)} unused modules.",
                        priority=ProjectPriority.HIGH.value if len(modules) > 5 else ProjectPriority.NORMAL.value,
                        effort_estimate="small" if len(modules) < 5 else "medium",
                        helos_component=subsystem,
                        gap_addressed=f"{len(modules)} dead code modules",
                        suggested_by="helos-ideas",
                    ))
        except Exception as e:
            logger.debug(f"Dead code scan failed: {e}")

        return ideas

    # ── Scan 2: Oversized Modules ────────────────────────────────────────

    def _scan_oversized_modules(self) -> list[ProjectIdea]:
        """Find modules >500 LOC → suggest refactor/split projects."""
        ideas = []
        threshold = 500

        for py_file in self.helos_home.rglob("*.py"):
            if "__pycache__" in str(py_file):
                continue
            try:
                loc = py_file.read_text(encoding="utf-8").count("\n") + 1
            except Exception:
                continue

            if loc > threshold:
                parts = list(py_file.relative_to(self.helos_home).with_suffix("").parts)
                module_name = ".".join(parts)
                subsystem = parts[0] if parts else "unknown"

                ideas.append(ProjectIdea(
                    title=f"Split oversized module: {module_name}",
                    description=f"Module has {loc} LOC (threshold: {threshold}). "
                                f"Consider splitting into smaller, focused modules.",
                    rationale=f"Oversized modules are hard to maintain, test, and understand. "
                              f"This module is {loc // threshold}x the size threshold.",
                    priority=ProjectPriority.NORMAL.value,
                    effort_estimate="medium",
                    helos_component=subsystem,
                    gap_addressed=f"Module size: {loc} LOC",
                    suggested_by="helos-ideas",
                ))

        return ideas

    # ── Scan 3: Architecture Gaps ────────────────────────────────────────

    def _scan_architecture_gaps(self) -> list[ProjectIdea]:
        """Read architecture doc → identify missing components."""
        ideas = []
        arch_doc = self.vault_path / "System" / "Architecture.md"

        if arch_doc.exists():
            content = arch_doc.read_text(encoding="utf-8").lower()

            # Check for key capabilities mentioned in research but not implemented
            capabilities = {
                "memory consolidation": (
                    "Implement memory consolidation",
                    "Long-term memory needs periodic consolidation to remain efficient. "
                    "Current system stores but doesn't compress or summarize.",
                    "memory",
                    ProjectPriority.HIGH,
                ),
                "multi-agent orchestration": (
                    "Build multi-agent orchestration system",
                    "Multiple agents need coordination. Currently each agent works in isolation. "
                    "Need shared task queue, conflict resolution, and combined output synthesis.",
                    "agents",
                    ProjectPriority.HIGH,
                ),
                "desktop interface": (
                    "Create desktop interface for Helos",
                    "Helen needs a visual interface to monitor projects, agent status, "
                    "and interact with Helos beyond the terminal.",
                    "ui",
                    ProjectPriority.HIGH,
                ),
                "voice interaction": (
                    "Add voice interaction capability",
                    "Voice would make Helos more accessible and natural to interact with.",
                    "lingua",
                    ProjectPriority.NORMAL,
                ),
                "health monitoring": (
                    "Implement system health monitoring dashboard",
                    "Need real-time visibility into memory usage, agent status, "
                    "API health, and error rates.",
                    "kernel",
                    ProjectPriority.NORMAL,
                ),
                "scheduling": (
                    "Build intelligent task scheduler",
                    "Helen needs Helos to proactively suggest and schedule tasks "
                    "based on her patterns, goals, and energy levels.",
                    "helen",
                    ProjectPriority.CRITICAL,
                ),
            }

            for keyword, (title, desc, component, priority) in capabilities.items():
                if keyword not in content:
                    # Check if there's already a project for this
                    existing = any(
                        keyword in p.title.lower()
                        for p in self.store.projects
                    )
                    if not existing:
                        ideas.append(ProjectIdea(
                            title=title,
                            description=desc,
                            rationale=f"Architecture gap: '{keyword}' not documented in System/Architecture.md. "
                                      f"Research notes indicate this is needed.",
                            priority=priority.value,
                            effort_estimate="large",
                            helos_component=component,
                            gap_addressed=f"Missing capability: {keyword}",
                            suggested_by="helos-ideas",
                        ))

        return ideas

    # ── Scan 4: Vault Needs ──────────────────────────────────────────────

    def _scan_vault_needs(self) -> list[ProjectIdea]:
        """Analyze vault content → identify personalization opportunities."""
        ideas = []

        # Check for empty or thin vault sections
        vault_sections = {
            "Helen": "Personal life tracking, goals, and needs",
            "Reflections": "System self-reflection and improvement tracking",
            "Research": "Knowledge gathering and synthesis",
            "System": "System documentation and architecture",
        }

        for section, purpose in vault_sections.items():
            section_dir = self.vault_path / section
            if section_dir.exists():
                notes = list(section_dir.glob("*.md"))
                if len(notes) < 3:
                    ideas.append(ProjectIdea(
                        title=f"Expand vault section: {section}",
                        description=f"Section has only {len(notes)} notes. {purpose}.",
                        rationale=f"Thin vault sections indicate underused capabilities. "
                                  f"More content here would help Helen and Helos.",
                        priority=ProjectPriority.LOW.value,
                        effort_estimate="small",
                        helos_component="knowledge",
                        gap_addressed=f"Thin vault section: {section} ({len(notes)} notes)",
                        suggested_by="helos-ideas",
                    ))
            else:
                ideas.append(ProjectIdea(
                    title=f"Create vault section: {section}",
                    description=f"Missing section. {purpose}.",
                    rationale=f"Vault structure is incomplete. This section would organize related content.",
                    priority=ProjectPriority.NORMAL.value,
                    effort_estimate="small",
                    helos_component="knowledge",
                    gap_addressed=f"Missing vault section: {section}",
                    suggested_by="helos-ideas",
                ))

        # Check Helen's life timeline
        timeline = self.vault_path / "Helen" / "Life Timeline.md"
        if timeline.exists():
            content = timeline.read_text(encoding="utf-8")
            # Count rows in the table
            table_rows = sum(1 for line in content.split("\n") if line.startswith("| 20") and "|" in line[5:])
            if table_rows < 5:
                ideas.append(ProjectIdea(
                    title="Enrich Helen's life timeline",
                    description="Life timeline has very few entries. More events, patterns, "
                                "and milestones would help Helos understand Helen's journey.",
                    rationale="The timeline is central to Helos understanding Helen's context. "
                              "Sparse data limits personalization.",
                    priority=ProjectPriority.NORMAL.value,
                    effort_estimate="small",
                    helos_component="helen",
                    gap_addressed=f"Sparse life timeline ({table_rows} entries)",
                    suggested_by="helos-ideas",
                ))

        return ideas

    # ── Scan 5: Missing Integrations ─────────────────────────────────────

    def _scan_missing_integrations(self) -> list[ProjectIdea]:
        """Identify missing tool integrations."""
        ideas = []

        # Check what integrations are documented vs what exists
        integrations = {
            "calendar": (
                "Integrate calendar for scheduling and reminders",
                "Helen needs Helos to track appointments, remind about events, "
                "and integrate with her daily planning.",
                ProjectPriority.HIGH,
            ),
            "email": (
                "Add email monitoring and summarization",
                "Helos should be able to read and summarize important emails, "
                "flag action items, and draft responses.",
                ProjectPriority.HIGH,
            ),
            "task management": (
                "Integrate task management (Linear, Todoist, or custom)",
                "Dedicated task management would complement the vault-based notes "
                "with structured, trackable action items.",
                ProjectPriority.CRITICAL,
            ),
            "spotify": (
                "Add Spotify integration for focus music",
                "Helos should be able to control music based on Helen's mood, "
                "activity, or explicit requests.",
                ProjectPriority.LOW,
            ),
            "smart home": (
                "Integrate smart home device control",
                "Control lights, temperature, and other devices through Helos "
                "voice or automation.",
                ProjectPriority.LOW,
            ),
        }

        research_dir = self.vault_path / "Research"
        existing_research = set()
        if research_dir.exists():
            for note in research_dir.rglob("*.md"):
                existing_research.add(note.stem.lower())

        for keyword, (title, desc, priority) in integrations.items():
            # Check if already a project
            existing_project = any(
                keyword in p.title.lower()
                for p in self.store.projects
            )
            if not existing_project:
                ideas.append(ProjectIdea(
                    title=title,
                    description=desc,
                    rationale=f"Integration gap: {keyword} not implemented. "
                              f"This would significantly improve Helen's daily workflow.",
                    priority=priority.value,
                    effort_estimate="medium",
                    helos_component="ui",
                    gap_addressed=f"Missing integration: {keyword}",
                    suggested_by="helos-ideas",
                ))

        return ideas

    # ── Scan 6: Test Coverage ────────────────────────────────────────────

    def _scan_test_gaps(self) -> list[ProjectIdea]:
        """Identify modules without tests."""
        ideas = []
        test_dir = self.helos_home.parent / "tests"

        tested_modules = set()
        if test_dir.exists():
            for test_file in test_dir.glob("test_*.py"):
                # test_foo.py → helos/foo.py
                name = test_file.stem.replace("test_", "")
                tested_modules.add(name)

        # Check key modules
        key_modules = [
            ("helos/kernel/config.py", "kernel", "Config management"),
            ("helos/agents/registry.py", "agents", "Agent registry"),
            ("helos/knowledge/obsidian.py", "knowledge", "Obsidian bridge"),
            ("helos/memory/base.py", "memory", "Memory base"),
            ("helos/git.py", "git", "Git governance"),
        ]

        for module_path, subsystem, description in key_modules:
            module_name = Path(module_path).stem
            if module_name not in tested_modules:
                ideas.append(ProjectIdea(
                    title=f"Add tests for {module_name}",
                    description=f"No test file found for {module_path}. {description} needs test coverage.",
                    rationale=f"Untested core modules risk regressions. "
                              f"Tests also serve as documentation for expected behavior.",
                    priority=ProjectPriority.HIGH.value,
                    effort_estimate="small",
                    helos_component=subsystem,
                    gap_addressed=f"No tests for {module_name}",
                    suggested_by="helos-ideas",
                ))

        return ideas

    # ── Deduplication & Prioritization ───────────────────────────────────

    def _deduplicate_ideas(self, ideas: list[ProjectIdea]) -> list[ProjectIdea]:
        """Remove duplicate ideas by title similarity."""
        seen_titles: set[str] = set()
        unique = []
        for idea in ideas:
            slug = _slugify(idea.title)
            if slug not in seen_titles:
                seen_titles.add(slug)
                unique.append(idea)
        return unique

    def _prioritize_ideas(self, ideas: list[ProjectIdea]) -> list[ProjectIdea]:
        """Sort ideas by priority and impact."""
        priority_order = {"critical": 0, "high": 1, "normal": 2, "low": 3, "wishlist": 4}
        effort_order = {"small": 0, "medium": 1, "large": 2, "epic": 3}

        return sorted(
            ideas,
            key=lambda i: (
                priority_order.get(i.priority, 99),
                effort_order.get(i.effort_estimate, 99),
            ),
        )

    def _filter_existing(self, ideas: list[ProjectIdea]) -> list[ProjectIdea]:
        """Mark ideas that duplicate existing projects."""
        existing_titles = {_slugify(p.title) for p in self.store.projects}
        for idea in ideas:
            if _slugify(idea.title) in existing_titles:
                idea.status = "duplicate"
        return ideas

    # ── Persistence ──────────────────────────────────────────────────────

    def save_ideas(self, ideas: list[ProjectIdea]) -> int:
        """Save new ideas to the store. Returns count of new ideas added."""
        added = 0
        for idea in ideas:
            if idea.status != "duplicate":
                self.store.add_idea(idea)
                added += 1
        return added
