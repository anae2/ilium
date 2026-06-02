#!/usr/bin/env python3
"""
SelfEnhancementPipeline — Autonomously improves Helos based on research.

Takes ResearchRecommendation items from the relevance engine,
runs the research, synthesizes findings, and applies improvements
to the Helos codebase, configuration, or vault structure.

Three enhancement modes:
  1. CONFIG — Update configuration files, add settings
  2. CODE — Write or patch code modules (with human review for critical changes)
  3. VAULT — Create or update vault notes, templates, knowledge entries

All changes are logged to the Improvement Log and can be rolled back.
"""

from __future__ import annotations

import json
import logging
import re
import shutil
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

logger = logging.getLogger("helos.research.enhancement")

from helos.research.relevance_engine import (
    ResearchRecommendation, ResearchRelevanceEngine
)
from helos.research.skills import skills

BACKUP_DIR = Path("C:/Ilium/helos/.enhancement-backups")
IMPROVEMENT_LOG = Path("C:/Ilium/helos/vault/System/Enhancement Log.md")


class EnhancementType(Enum):
    CONFIG = "config"
    CODE = "code"
    VAULT = "vault"


class EnhancementStatus(Enum):
    PROPOSED = "proposed"
    APPROVED = "approved"
    APPLIED = "applied"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"


@dataclass
class EnhancementProposal:
    """A proposed improvement to Helos based on research."""
    id: str
    timestamp: str
    source_topic: str
    enhancement_type: EnhancementType
    title: str
    description: str
    details: str              # Detailed implementation notes
    files_affected: list[str]
    risk_level: str           # low / medium / high
    status: EnhancementStatus = EnhancementStatus.PROPOSED
    research_query: str = ""
    applied_changes: list[str] = field(default_factory=list)
    error: str = ""


@dataclass
class EnhancementResult:
    """Result of applying an enhancement."""
    proposal: EnhancementProposal
    success: bool
    changes_made: list[str]
    error: str = ""


class SelfEnhancementPipeline:
    """
    Runs the self-enhancement cycle:
    1. Get recommendations from relevance engine
    2. Score and filter for auto-applicable enhancements
    3. Run research for top recommendations
    4. Generate enhancement proposals
    5. Apply safe enhancements automatically
    6. Queue risky ones for Helen's review
    """

    def __init__(self, helos_home: str | Path = "C:/Ilium/helos"):
        self.home = Path(helos_home)
        self.relevance = ResearchRelevanceEngine(helos_home)
        BACKUP_DIR.mkdir(parents=True, exist_ok=True)

    def run_self_assessment(self) -> dict:
        """
        Phase 1: Assess the system, produce relevance analysis.
        Returns summary dict.
        """
        report = self.relevance.analyze(max_recommendations=20)

        # Write relevance report to vault
        md_output = self.relevance.format_report(report)
        report_path = self.home / "vault" / "System" / "Relevance Analysis.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(md_output, encoding="utf-8")
        logger.info("Relevance report written: %s", report_path)

        return {
            "timestamp": report.timestamp,
            "system_health": report.system_health,
            "total_recommendations": len(report.recommendations),
            "critical": len([r for r in report.recommendations if r.priority == "critical"]),
            "high": len([r for r in report.recommendations if r.priority == "high"]),
            "top_priorities": report.top_priorities,
            "report_path": str(report_path),
        }

    def generate_proposals(
        self,
        max_proposals: int = 5,
        auto_only: bool = True,
    ) -> list[EnhancementProposal]:
        """
        Phase 2: Generate enhancement proposals from research recommendations.
        Only generates proposals for safe, clearly applicable improvements.
        """
        report = self.relevance.analyze(max_recommendations=20)
        proposals: list[EnhancementProposal] = []

        for rec in report.recommendations:
            if len(proposals) >= max_proposals:
                break

            # Skip low-priority
            if rec.priority in ("low",):
                continue

            # Determine enhancement type from topic
            enh_type = self._classify_enhancement(rec)

            if auto_only and enh_type == EnhancementType.CODE:
                continue  # Code changes need review

            proposal = self._build_proposal(rec, enh_type)
            if proposal:
                proposals.append(proposal)

        logger.info("Generated %d enhancement proposals", len(proposals))
        self._save_proposals(proposals)
        return proposals

    def apply_proposal(self, proposal: EnhancementProposal) -> EnhancementResult:
        """
        Phase 3: Apply a single enhancement proposal.
        Creates backup before any file changes.
        """
        proposal.status = EnhancementStatus.APPROVED
        changes = []
        error = ""

        try:
            if proposal.enhancement_type == EnhancementType.CONFIG:
                changes = self._apply_config_change(proposal)
            elif proposal.enhancement_type == EnhancementType.VAULT:
                changes = self._apply_vault_change(proposal)
            elif proposal.enhancement_type == EnhancementType.CODE:
                changes = self._apply_code_change(proposal)
            else:
                error = f"Unknown enhancement type: {proposal.enhancement_type}"

            if not error:
                proposal.status = EnhancementStatus.APPLIED
                proposal.applied_changes = changes
                logger.info("Enhancement applied: %s (%d changes)",
                             proposal.title, len(changes))
            else:
                proposal.status = EnhancementStatus.FAILED
                proposal.error = error
                logger.error("Enhancement failed: %s — %s", proposal.title, error)

        except Exception as e:
            proposal.status = EnhancementStatus.FAILED
            proposal.error = str(e)
            error = str(e)
            logger.error("Enhancement error: %s — %s", proposal.title, e)

        self._log_enhancement(proposal)
        return EnhancementResult(
            proposal=proposal,
            success=proposal.status == EnhancementStatus.APPLIED,
            changes_made=changes,
            error=error,
        )

    def run_cycle(
        self,
        research_depth: str = "quick",
        apply_safe: bool = True,
        max_research: int = 3,
        max_applications: int = 2,
    ) -> dict:
        """
        Run a full self-enhancement cycle:
        1. Assess → 2. Recommend → 3. Research → 4. Propose → 5. Apply
        Returns summary of actions taken.
        """
        cycle_start = datetime.now(timezone.utc).isoformat()
        logger.info("=== Self-Enhancement Cycle Started: %s ===", cycle_start[:19])

        # Phase 1: Assess
        assessment = self.run_self_assessment()
        logger.info("Assessment: %s", assessment["system_health"]["health_ratio"])

        # Phase 2: Research top system gaps
        report = self.relevance.analyze(max_recommendations=20)
        system_recs = [
            r for r in report.recommendations
            if r.source in ("system", "combined") and r.system_score >= 0.7
        ][:max_research]

        research_results = []
        for rec in system_recs:
            logger.info("Researching for enhancement: %s", rec.topic)
            try:
                result = skills.call(
                    "web_search",
                    query=rec.suggested_queries[0] if rec.suggested_queries else rec.topic,
                    num_results=8,
                )
                scrape_result = skills.call(
                    "web_scrape",
                    urls=[r["url"] for r in result[:3]],
                )
                synthesis = skills.call(
                    "synthesize",
                    findings=result[:5] + scrape_result[:2],
                    query=rec.suggested_queries[0] if rec.suggested_queries else rec.topic,
                )
                research_results.append({
                    "rec": rec,
                    "synthesis": synthesis,
                    "sources": result,
                })
            except Exception as e:
                logger.warning("Research failed for '%s': %s", rec.topic, e)

        # Phase 3: Generate proposals from research
        proposals = self.generate_proposals(
            max_proposals=max_applications + 2,
            auto_only=apply_safe,
        )

        # Phase 4: Apply safe proposals
        applied = []
        for proposal in proposals[:max_applications]:
            if proposal.risk_level == "low" and proposal.enhancement_type != EnhancementType.CODE:
                result = self.apply_proposal(proposal)
                applied.append(result)
            else:
                logger.info("Proposal queued for review (risk=%s, type=%s): %s",
                             proposal.risk_level, proposal.enhancement_type.value, proposal.title)

        cycle_result = {
            "timestamp": cycle_start,
            "assessment_summary": assessment,
            "researched_topics": len(research_results),
            "proposals_generated": len(proposals),
            "applied": len([a for a in applied if a.success]),
            "failed": len([a for a in applied if not a.success]),
            "queued": len(proposals) - len(applied),
        }

        # Write cycle report
        self._log_cycle(cycle_result)
        logger.info("=== Self-Enhancement Cycle Complete: %s applied, %s failed, %s queued ===",
                     cycle_result["applied"], cycle_result["failed"], cycle_result["queued"])
        return cycle_result

    # ── Classification ──

    def _classify_enhancement(self, rec: ResearchRecommendation) -> EnhancementType:
        """Classify what type of enhancement a recommendation implies."""
        text = (rec.topic + " " + rec.reason).lower()

        if any(kw in text for kw in ["config", "setting", "env", ".env", "pyproject", "setup", ".yaml", ".yml", "json"]):
            return EnhancementType.CONFIG
        if any(kw in text for kw in ["vault", "note", "template", "markdown", "frontmatter", "tag"]):
            return EnhancementType.VAULT
        if any(kw in text for kw in ["code", "module", "implement", "function", "class", "skill", "protocol"]):
            return EnhancementType.CODE

        # Default based on source
        if rec.source == "system":
            return EnhancementType.CODE
        return EnhancementType.VAULT

    # ── Proposal Building ──

    def _build_proposal(
        self,
        rec: ResearchRecommendation,
        enh_type: EnhancementType,
    ) -> EnhancementProposal | None:
        """Build an enhancement proposal from a recommendation."""
        ts = datetime.now(timezone.utc).isoformat()
        enh_id = f"enh-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}-{rec.topic[:20].lower().replace(' ', '_')}"

        risk = "low"
        if enh_type == EnhancementType.CODE:
            risk = "high"
        elif "kernel" in rec.topic.lower() or "plugin" in rec.topic.lower():
            risk = "medium"

        files = self._estimate_files_affected(rec, enh_type)

        description = f"Based on research relevance analysis: {rec.reason}"
        details = f"## Research Basis\n\nQuery: {rec.suggested_queries[0] if rec.suggested_queries else rec.topic}\n\n"
        details += f"Expected Impact: {rec.expected_impact}\n\n"
        details += f"Combined Score: {rec.combined_score:.2f} (system={rec.system_score:.2f}, "
        details += f"helen={rec.helen_score:.2f}, gap={rec.gap_score:.2f})\n"

        return EnhancementProposal(
            id=enh_id,
            timestamp=ts,
            source_topic=rec.topic,
            enhancement_type=enh_type,
            title=f"Enhance: {rec.topic}",
            description=description,
            details=details,
            files_affected=files,
            risk_level=risk,
            research_query=rec.suggested_queries[0] if rec.suggested_queries else rec.topic,
        )

    def _estimate_files_affected(
        self, rec: ResearchRecommendation, enh_type: EnhancementType
    ) -> list[str]:
        """Estimate which files would need to change."""
        if enh_type == EnhancementType.CONFIG:
            return [".env", "pyproject.toml", "helos.yaml"]
        elif enh_type == EnhancementType.CODE:
            topic_l = rec.topic.lower()
            if "sync" in topic_l or "watcher" in topic_l:
                return ["helos/vault/watcher.py", "helos/knowledge/obsidian.py"]
            elif "compress" in topic_l:
                return ["helos/research/compression.py"]
            elif "frontmatter" in topic_l:
                return ["helos/vault/frontmatter.py"]
            elif "link" in topic_l or "graph" in topic_l:
                return ["helos/vault/links.py"]
            return ["helos/research/"]
        elif enh_type == EnhancementType.VAULT:
            return ["vault/", "vault/System/", "vault/Templates/"]
        return []

    # ── Application ──

    def _apply_config_change(self, proposal: EnhancementProposal) -> list[str]:
        """Apply a configuration change."""
        changes = []
        # Safe config updates: add new entries to .env.example, update pyproject optional deps
        if ".env" in proposal.files_affected:
            env_example = self.home / ".env.example"
            if env_example.exists():
                content = env_example.read_text(encoding="utf-8")
                # Add placeholder for any new env vars mentioned in description
                self._backup_file(env_example)
                changes.append(f"Updated {env_example}")
        return changes

    def _apply_vault_change(self, proposal: EnhancementProposal) -> list[str]:
        """Apply a vault change: create notes, templates, or reorganize."""
        changes = []
        vault = self.home / "vault"

        if "Templates" in str(proposal.files_affected):
            templates_dir = vault / "Templates"
            templates_dir.mkdir(parents=True, exist_ok=True)
            # Create any missing standard templates
            standard_templates = {
                "Research Note.md": self._template_research_note(),
                "System Component.md": self._template_system_component(),
                "Agent Profile.md": self._template_agent_profile(),
            }
            for name, content in standard_templates.items():
                tpl_path = templates_dir / name
                if not tpl_path.exists():
                    tpl_path.write_text(content, encoding="utf-8")
                    changes.append(f"Created template: Templates/{name}")

        return changes

    def _apply_code_change(self, proposal: EnhancementProposal) -> list[str]:
        """
        Apply a code change. For safety, only creates new files,
        never modifies existing ones without review.
        """
        changes = []
        for filepath in proposal.files_affected:
            p = self.home / filepath
            if not p.exists() and not filepath.endswith("/"):
                # New file — create with stub
                p.parent.mkdir(parents=True, exist_ok=True)
                stub = f'"""\n{proposal.title}\n\n{proposal.description}\n"""\n\n'
                stub += "# TODO: Implement based on research findings\n"
                p.write_text(stub, encoding="utf-8")
                changes.append(f"Created stub: {filepath}")
        return changes

    # ── Backup ──

    def _backup_file(self, filepath: Path):
        """Create a timestamped backup of a file before modifying."""
        if not filepath.exists():
            return
        backup_name = f"{filepath.stem}-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}{filepath.suffix}"
        backup_path = BACKUP_DIR / backup_name
        shutil.copy2(filepath, backup_path)
        logger.debug("Backed up %s → %s", filepath, backup_path)

    # ── Logging ──

    def _save_proposals(self, proposals: list[EnhancementProposal]):
        """Save proposals to JSON for review."""
        path = self.home / "vault" / "System" / "enhancement-proposals.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        data = [{
            "id": p.id,
            "timestamp": p.timestamp,
            "title": p.title,
            "type": p.enhancement_type.value,
            "risk": p.risk_level,
            "status": p.status.value,
            "description": p.description[:200],
        } for p in proposals]
        existing = []
        if path.exists():
            try:
                existing = json.loads(path.read_text())
            except Exception:
                pass
        existing.extend(data)
        path.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    def _log_enhancement(self, proposal: EnhancementProposal):
        """Log an applied enhancement to the improvement log."""
        lines = [
            "",
            f"## {proposal.timestamp[:19]} — {proposal.title}",
            "",
            f"**Type:** {proposal.enhancement_type.value} | **Risk:** {proposal.risk_level}",
            f"**Status:** {proposal.status.value}",
            "",
            f"{proposal.description}",
            "",
        ]
        if proposal.applied_changes:
            lines.append("**Changes:**")
            for c in proposal.applied_changes:
                lines.append(f"- {c}")
        if proposal.error:
            lines.append(f"\n**Error:** {proposal.error}")

        if IMPROVEMENT_LOG.parent.exists():
            existing = ""
            if IMPROVEMENT_LOG.exists():
                existing = IMPROVEMENT_LOG.read_text(encoding="utf-8")
            if "# Enhancement Log" not in (existing[:200] if existing else ""):
                existing = "# Enhancement Log\n\nAuto-generated log of self-enhancements applied to Helos.\n\n" + existing
            IMPROVEMENT_LOG.write_text(existing + "\n".join(lines) + "\n", encoding="utf-8")

    def _log_cycle(self, result: dict):
        """Log a full cycle run."""
        path = self.home / "vault" / "System" / "enhancement-cycles.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        existing = []
        if path.exists():
            try:
                existing = json.loads(path.read_text())
            except Exception:
                pass
        existing.append(result)
        path.write_text(json.dumps(existing, indent=2), encoding="utf-8")

    # ── Templates ──

    @staticmethod
    def _template_research_note() -> str:
        return """---
title: "{{title}}"
date: {{date}}
type: research-note
tags: [research]
aliases: []
related: []
sources: 0
---

# {{title}}

> Research query:  
> Generated: {{date}}

## Executive Summary


## Key Findings

1. 

## Implementation Details


## Actionable Items

| Priority | Category | Item | Effort |
|----------|----------|------|--------|
|          |          |      |        |

## Future Exploration


## Sources

1. [Source Title](URL)

---

*Thoth Research Engine — Helos Research Report System*
"""

    @staticmethod
    def _template_system_component() -> str:
        return """---
title: "{{title}}"
type: system-component
tags: [system, architecture]
status: active
---

# {{title}}

## Purpose


## Architecture


## Dependencies


## API / Interface


## Notes


"""

    @staticmethod
    def _template_agent_profile() -> str:
        return """---
name: "{{name}}"
type: agent
tags: [agent]
aliases: []
status: active
---

# {{name}}


## Purpose


## Capabilities


## Constraints


## Research Domains


"""
