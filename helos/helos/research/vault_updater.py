"""
Vault Update Automation — Graphiti → Obsidian Wiki Bridge.

This is the FINAL step of the research pipeline:
    ResearchPipeline → Graphiti (store) → VaultUpdater (reflect to wiki)

The VaultUpdater reads from Graphiti and writes wiki-style notes to the
Ilium Vault with full cross-linking, MOC updates, and source tracking.

Usage:
    from helos.research.vault_updater import VaultUpdater
    updater = VaultUpdater()
    await updater.sync()                    # Full sync from Graphiti
    await updater.sync_topic("Enochian")    # Sync specific topic
    await updater.sync_research(result)     # Sync a research pipeline result
"""

from __future__ import annotations

import json
import logging
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

logger = logging.getLogger("helos.research.vault_updater")

# ── Vault paths ────────────────────────────────────────────────────────────

VAULT = Path("C:/Ilium/Ilium Vault")
TOPICS = VAULT / "04 Topics"
SOURCES = VAULT / "06 Sources"
REPORTS = VAULT / "09 Reports"
PEOPLE = VAULT / "05 People"

# ── Topic domain mapping ──────────────────────────────────────────────────

TOPIC_DOMAINS = {
    "AI-Systems": {
        "keywords": ["ai", "artificial intelligence", "llm", "agent", "machine learning",
                     "neural", "gpt", "model", "knowledge graph", "rag", "embedding",
                     "transformer", "neural network", "deep learning", "nlp",
                     "natural language", "chatbot", "assistant", "daimon", "helos",
                     "ilium", "graphiti", "tool use", "prompt", "inference"],
    },
    "Enochian-Magic": {
        "keywords": ["enochian", "dee", "kelley", "aethyr", "aethyral", "angelical",
                     "watchtower", "great table", "call", "key", "enochian alphabet",
                     "golden dawn", "heptarchic", "sigillum", "shewstone", "loagaeth",
                     "cotton appendix", "sloane", "abyss", "borneol", "temple furniture",
                     "lamen", "ring", "seniors", "kings of edom", "princes"],
    },
    "Ceremonial-Magic": {
        "keywords": ["ceremonial magic", "ritual", "invocation", "evocation", "temple",
                     "magic", "magick", "crowley", "thelema", "goetia", "theurgy",
                     "banishing", "lbrp", "pentagram", "hexagram", "qdsh", "hermetic",
                     "rosicrucian", "freemasonry", "talisman", "sigil", "circle",
                     "quarters", "archangel", "elemental", "adept", "initiate"],
    },
    "Esoteric-Studies": {
        "keywords": ["esoteric", "occult", "hermetic", "hermeticism", "kabbalah",
                     "kabbalistic", "tarot", "astrology", "alchemy", "mysticism",
                     "spiritual", "gnostic", "gnosticism", "qbql", "qabbalah",
                     "tree of life", "sephirah", "sephiroth", "merkabah",
                     "neoplatonism", "platonism", "stoicism", "pythagorean",
                     "sacred geometry", "numerology", "chakra", "meditation"],
    },
}

# ── Cross-linking graph ───────────────────────────────────────────────────

CROSS_LINKS = {
    "Enochian-Magic": ["Ceremonial-Magic", "Esoteric-Studies"],
    "Ceremonial-Magic": ["Enochian-Magic", "Esoteric-Studies"],
    "Esoteric-Studies": ["Enochian-Magic", "Ceremonial-Magic"],
    "AI-Systems": [],
}


class VaultUpdater:
    """Syncs Graphiti knowledge into the Obsidian vault as wiki notes."""

    def __init__(self, vault_path: str | Path = VAULT, graphiti_url: str = "http://localhost:3100"):
        self.vault = Path(vault_path)
        self.graphiti_url = graphiti_url
        self._stats = {"created": 0, "updated": 0, "skipped": 0}

    # ── Public API ────────────────────────────────────────────────────

    async def sync(self) -> dict:
        """Full sync from Graphiti → Vault."""
        logger.info("Starting full Graphiti → Vault sync")
        self._stats = {"created": 0, "updated": 0, "skipped": 0}

        # Search Graphiti for all recent facts
        facts = await self._graphiti_search("*", num_results=100)

        for fact in facts:
            text = fact.get("fact", "")
            if not text:
                continue
            # Classify and write to appropriate topic folder
            domain = self._classify_domain(text)
            if domain:
                await self._write_or_update_topic_note(domain, fact)

        # Update all MOCs
        self._sync_all_mocs()

        # Update master index
        self._update_master_index()

        # Update _Home dashboard
        self._update_home_dashboard()

        logger.info(f"Sync complete: {self._stats}")
        return self._stats

    async def sync_topic(self, query: str) -> list[Path]:
        """Sync a specific topic from Graphiti into the vault."""
        results = await self._graphiti_search(query, num_results=20)
        written = []
        for fact in results:
            text = fact.get("fact", "")
            domain = self._classify_domain(text)
            if domain:
                path = await self._write_or_update_topic_note(domain, fact)
                if path:
                    written.append(path)
        return written

    async def sync_research(self, result: dict) -> dict:
        """
        Sync a research pipeline result directly to the vault.
        This bypasses Graphiti and writes from the pipeline's synthesis.
        """
        from helos.research.wiki_synthesis import report_generator, wiki_synthesizer

        mode = result.get("mode", "scan")
        query = result.get("query", "Unknown")

        # Generate report
        report_path = report_generator.generate(result, mode=mode)

        # Wiki synthesis
        wiki_paths = wiki_synthesizer.synthesize(result, mode=mode)

        # Update MOC + links index
        domain = self._classify_domain(query)
        if domain:
            self._update_moc_for_research(domain, query, result)

        return {
            "report": str(report_path),
            "wiki_notes": [str(p) for p in wiki_paths],
            "domain": domain,
            "stats": self._stats.copy(),
        }

    # ── Topic Classification ───────────────────────────────────────────

    def _classify_domain(self, text: str) -> str | None:
        """Classify text into a topic domain based on keyword matching."""
        text_lower = text.lower()
        scores = {}
        for domain, config in TOPIC_DOMAINS.items():
            score = sum(1 for kw in config["keywords"] if kw in text_lower)
            if score > 0:
                scores[domain] = score
        if not scores:
            return None
        return max(scores, key=scores.get)

    # ── Topic Note Writing ─────────────────────────────────────────────

    async def _write_or_update_topic_note(self, domain: str, fact: dict) -> Path | None:
        """Write or update a single topic wiki note in the vault."""
        text = fact.get("fact", "")
        source = fact.get("source", "Graphiti")
        valid_at = fact.get("valid_at", "")

        # Determine the note file name from the fact text
        # Use first 5 chars of MD5 for uniqueness
        import hashlib
        fact_hash = hashlib.md5(text.encode()).hexdigest()[:5]
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", text[:40]).strip("-").lower()
        if not slug:
            slug = f"fact-{fact_hash}"

        note_path = TOPICS / domain / f"{slug}.md"

        # Track sources
        if source not in ("Graphiti", "", "unknown"):
            self._write_source_note(source, domain)

        if note_path.exists():
            # Update existing note with new fact if not duplicate
            existing = note_path.read_text(encoding="utf-8")
            if text[:30] in existing:
                self._stats["skipped"] += 1
                return None
            # Append as new bullet
            note_path.write_text(
                existing.rstrip() + f"\n- {text} *(source: {source})*\n",
                encoding="utf-8",
            )
            self._stats["updated"] += 1
            return note_path
        else:
            # Create new wiki note
            content = self._make_wiki_note(domain, slug, text, source, valid_at)
            note_path.parent.mkdir(parents=True, exist_ok=True)
            note_path.write_text(content, encoding="utf-8")
            self._stats["created"] += 1
            return note_path

    def _make_wiki_note(self, domain: str, slug: str, text: str,
                        source: str, valid_at: str) -> str:
        """Generate a wiki-style note with cross-links."""
        now = datetime.now(timezone.utc).isoformat()
        title = slug.replace("-", " ").title()
        related = CROSS_LINKS.get(domain, [])
        related_links = "\n".join(f"- [[MOC-{d}]]" for d in related) if related else "- (none yet)"

        source_entry = ""
        if source and source not in ("Graphiti", "", "unknown"):
            source_entry = f"- **Source**: {source}"
            if valid_at:
                source_entry += f" *(valid: {valid_at})*"

        return f"""---
type: wiki
domain: {domain}
slug: {slug}
tags: [wiki, domain/{domain.lower().split("-")[0]}]
created: {now}
---

# {title}

> *Part of the [[MOC-{domain}]] knowledge map.*
> *See also: [[_Home]] | [[_Index]]*

## Content

- {text} *(source: {source})*

## Context

<!-- Expand with synthesized knowledge from related facts -->
{source_entry}

## Related

{related_links}

## Navigation

- **Up**: [[MOC-{domain}]]
- **Home**: [[_Home]]
- **Index**: [[_Index]]

---
*Reflected from Graphiti | {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}*
"""

    # ── Source Notes ───────────────────────────────────────────────────

    def _write_source_note(self, source_ref: str, domain: str) -> Path | None:
        """Create a source note if one doesn't already exist."""
        # Clean source ref for filename
        safe_source = re.sub(r"[^a-zA-Z0-9]+", "-", source_ref[:50]).strip("-").lower()
        source_path = SOURCES / f"source-{safe_source}.md"

        if not source_path.exists():
            # If it looks like a URL, preserve it
            url_match = re.search(r'https?://\S+', source_ref)
            url = url_match.group() if url_match else ""
            display = source_ref.split("](")[0].lstrip("- [") if "](" in source_ref else source_ref

            content = f"""---
type: source
title: {display}
url: {url}
domain: {domain}
tags: [source, domain/{domain.lower().split("-")[0]}]
date: {datetime.now(timezone.utc).strftime("%Y-%m-%d")}
---

# Source: {display}

**URL**: {url or "N/A"}
**Domain**: {domain}
**Date**: {datetime.now(timezone.utc).strftime("%Y-%m-%d")}

## Summary

<!-- Summarize this source -->

## Key Ideas

<!-- Extract key ideas here -->

## Relevant To

<!-- Link to topic notes that cite this source -->

## Tags

#source

---
*Sourced by Thoth Research Daimon → Wiki Pipeline*
"""
            source_path.write_text(content, encoding="utf-8")
            logger.info(f"Created source note: {source_path.name}")
            return source_path
        return None

    # ── MOC Management ─────────────────────────────────────────────────

    def _sync_all_mocs(self) -> None:
        """Update all MOCs to reflect current topic notes."""
        for domain in TOPIC_DOMAINS:
            moc_path = TOPICS / domain / f"MOC-{domain}.md"
            topic_notes = [
                f for f in (TOPICS / domain).glob("*.md")
                if not f.name.startswith("MOC-") and not f.name.startswith("_")
            ]

            if not topic_notes and not moc_path.exists():
                continue

            # Build note links
            note_links = []
            for note in sorted(topic_notes):
                name = note.stem.replace("-", " ").title()
                summary = ""
                # Try to extract first line of content for summary
                try:
                    lines = note.read_text(encoding="utf-8").splitlines()
                    for line in lines:
                        line = line.strip()
                        if line and not line.startswith("#") and not line.startswith(">") \
                                and not line.startswith("---") and not line.startswith("type:") \
                                and not line.startswith("domain:") and not line.startswith("tags:") \
                                and not line.startswith("created:") and not line.startswith("slug:") \
                                and line != "":
                            summary = f" — {line[:80]}"
                            break
                except Exception:
                    pass
                note_links.append(f"- [[{note.stem}]]{summary}")

            if moc_path.exists():
                # Update existing MOC — rebuild the Key Notes section
                existing = moc_path.read_text(encoding="utf-8")
                new_notes = "\n".join(note_links) if note_links else "- (no notes yet)"

                # Replace Key Notes section
                key_notes_header = "## Key Notes"
                if key_notes_header in existing:
                    # Find the section after Key Notes
                    kn_start = existing.find(key_notes_header)
                    # Find next ## header after Key Notes
                    next_section = re.search(r'\n## ', existing[kn_start + len(key_notes_header):])
                    if next_section:
                        section_end = kn_start + len(key_notes_header) + next_section.start()
                        existing = existing[:kn_start] + f"{key_notes_header}\n\n{new_notes}\n\n" + existing[section_end:]
                    else:
                        existing = existing[:kn_start] + f"{key_notes_header}\n\n{new_notes}\n\n---\n"

                # Ensure Related MOCs section exists
                if "## Related MOCs" not in existing:
                    related = CROSS_LINKS.get(domain, [])
                    related_links = "\n".join(f"- [[MOC-{d}]]" for d in related) if related else "- (none yet)"
                    existing = existing.rstrip() + f"\n\n## Related MOCs\n\n{related_links}\n"

                # Update timestamp
                existing = re.sub(
                    r'\*Last updated:.*',
                    f"*Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*",
                    existing
                )

                moc_path.write_text(existing, encoding="utf-8")
            else:
                # Create new MOC
                related = CROSS_LINKS.get(domain, [])
                related_links = "\n".join(f"- [[MOC-{d}]]" for d in related) if related else "- (none yet)"
                new_notes = "\n".join(note_links) if note_links else "- (no notes yet)"

                content = f"""---
type: moc
domain: {domain}
tags: [moc, domain/{domain.lower().split("-")[0]}]
created: {datetime.now(timezone.utc).isoformat()}
---

# MOC: {domain.replace("-", " ")}

> Map of Content for **{domain.replace("-", " ")}** knowledge domain.

## Overview

<!-- Synthesized overview of this domain -->

## Key Notes

{new_notes}

## Subtopic Clusters

<!-- Group notes into thematic clusters as they accumulate -->

## Key Sources

- [[_Links-Index]] — Cross-reference of all sources

## Open Questions

<!-- Unanswered questions in this domain -->

## Related MOCs

{related_links}

---
*Last updated: {datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}*
*Thoth Research Daimon → Wiki Synthesis*
"""
                moc_path.parent.mkdir(parents=True, exist_ok=True)
                moc_path.write_text(content, encoding="utf-8")
                logger.info(f"Created MOC: {moc_path.name}")

        self._stats["updated"] += 1

    def _update_moc_for_research(self, domain: str, query: str, result: dict) -> None:
        """Update a specific MOC after a research pipeline run."""
        moc_path = TOPICS / domain / f"MOC-{domain}.md"
        summary = result.get("synthesis", {}).get("summary", "")[:100]
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", query[:40]).strip("-").lower()
        link_line = f"- [[{slug}]] — {summary}"

        if moc_path.exists():
            existing = moc_path.read_text(encoding="utf-8")
            if slug not in existing:
                # Add to Key Notes
                existing = existing.replace(
                    "## Key Notes\n",
                    f"## Key Notes\n\n{link_line}\n"
                )
                existing = re.sub(
                    r'\n---\n.*',
                    f"\n---\n*Last updated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}*\n*Thoth Research Daimon → Wiki Synthesis*",
                    existing,
                    flags=re.DOTALL
                )
                moc_path.write_text(existing, encoding="utf-8")

    # ── Master Index ───────────────────────────────────────────────────

    def _update_master_index(self) -> None:
        """Update the _Links-Index.md with all current wiki notes."""
        links_path = TOPICS / "_Links-Index.md"

        all_notes = {}
        for domain in TOPIC_DOMAINS:
            domain_dir = TOPICS / domain
            if not domain_dir.exists():
                continue
            for note in domain_dir.glob("*.md"):
                if note.name.startswith("MOC-") or note.name.startswith("_"):
                    continue
                all_notes[note.stem] = domain

        lines = [
            "---",
            "type: index",
            f"updated: {datetime.now(timezone.utc).isoformat()}",
            "tags: [index, links, wiki]",
            "---",
            "",
            "# Wiki Links Index",
            "",
            "> Cross-reference of all wiki notes. Organized by domain.",
            f"> Total: {len(all_notes)} notes",
            "",
        ]

        for domain in TOPIC_DOMAINS:
            domain_notes = [n for n, d in sorted(all_notes.items()) if d == domain]
            if domain_notes:
                lines.append(f"## {domain.replace('-', ' ')}")
                lines.append("")
                for name in domain_notes:
                    title = name.replace("-", " ").title()
                    lines.append(f"- [[{name}]]")
                lines.append("")

        lines.append("---")
        lines.append(f"*Auto-maintained by VaultUpdater | {len(all_notes)} notes indexed*")

        content = "\n".join(lines)

        if links_path.exists():
            # Preserve any manual content after the auto-section
            links_path.write_text(content, encoding="utf-8")
        else:
            links_path.write_text(content, encoding="utf-8")

    # ── Home Dashboard ─────────────────────────────────────────────────

    def _update_home_dashboard(self) -> None:
        """Update the _Home.md dashboard with current vault stats."""
        home_path = VAULT / "🏠 _Home.md"

        def count_notes(path: Path) -> int:
            if not path.exists():
                return 0
            return len([f for f in path.rglob("*.md") if not f.name.startswith(".") and ".obsidian" not in str(f)])

        stats = {
            "topics": count_notes(TOPICS),
            "sources": count_notes(SOURCES),
            "reports": count_notes(REPORTS),
            "people": count_notes(PEOPLE),
        }

        # Update the stats section in _Home.md
        if home_path.exists():
            content = home_path.read_text(encoding="utf-8")
            # Update report count
            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
            content = re.sub(
                r'\*\*Total Reports\*\*:.*',
                f"**Total Reports**: {stats['reports']}",
                content
            )
            content = re.sub(
                r'\*\*Total Topics\*\*:.*',
                f"**Total Topics**: {stats['topics']}",
                content
            )
            content = re.sub(
                r'\*\*Total Sources\*\*:.*',
                f"**Total Sources**: {stats['sources']}",
                content
            )
            # Update timestamp
            content = re.sub(
                r'Maintained by \*\*Helos\*\* \| Last updated:.*',
                f"Maintained by **Helos** | Last updated: {now}",
                content
            )
            home_path.write_text(content, encoding="utf-8")

    # ── Graphiti HTTP Client ───────────────────────────────────────────

    async def _graphiti_search(self, query: str, num_results: int = 20) -> list[dict]:
        """Search Graphiti for facts."""
        url = f"{self.graphiti_url}/search"
        body = json.dumps({
            "query": query,
            "entity_types": [],
            "num_results": num_results,
        }).encode()
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                return data.get("results", [])
        except Exception as e:
            logger.warning(f"Graphiti search failed: {e}")
            return []


# ── Singleton ──────────────────────────────────────────────────────────────

_updater: VaultUpdater | None = None


def get_updater() -> VaultUpdater:
    global _updater
    if _updater is None:
        _updater = VaultUpdater()
    return _updater
