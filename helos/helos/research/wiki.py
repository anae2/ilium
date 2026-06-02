"""Wiki page formatter for research notes.

Transforms raw research passes into wiki-style markdown with:
  - YAML frontmatter (tags, aliases, dates, source count)
  - [[Wikilinks]] to related research topics
  - Footnote-style source citations [^1]
  - Backlinks section for cross-referencing
  - Auto-generated tags from topic analysis

Usage:
    from helos.research.wiki import ResearchNote, format_wiki_page
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


@dataclass
class ResearchNote:
    """Represents a complete wiki-style research note."""

    title: str
    slug: str
    query: str
    tags: list[str] = field(default_factory=list)
    aliases: list[str] = field(default_factory=list)
    passes: list[dict] = field(default_factory=list)
    backlinks: list[str] = field(default_factory=list)
    future_exploration: dict[str, list[str]] = field(default_factory=dict)
    executive_summary: str = ""
    key_points: list[str] = field(default_factory=list)
    actionable: list[str] = field(default_factory=list)
    created: str = ""
    updated: str = ""


def _slugify(text: str, length: int = 40) -> str:
    return re.sub(r"[^a-zA-Z0-9]+", "_", text[:length]).strip("_").lower()


def _generate_tags(query: str, topics: list[str]) -> list[str]:
    """Generate Obsidian tags from query words and topic areas."""
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9]{2,}", query.lower())
    stopwords = {"the", "and", "for", "with", "that", "this", "from",
                 "how", "what", "why", "are", "can", "does", "using",
                 "their", "them", "they", "been", "have", "has", "into"}
    query_tags = sorted(set(w for w in words if w not in stopwords))[:5]
    topic_tags = [re.sub(r"[^a-zA-Z0-9]+", "-", t.lower()).strip("-")
                  for t in topics]
    all_tags = ["research"] + query_tags + topic_tags
    seen: set[str] = set()
    deduped = []
    for t in all_tags:
        if t and t not in seen:
            seen.add(t)
            deduped.append(t)
    return deduped[:10]


def _extract_wikilinks(text: str, known_topics: list[str]) -> list[str]:
    """Suggest [[wikilinks]] by matching known topic names in text."""
    links: list[str] = []
    seen: set[str] = set()
    lower_text = text.lower()
    for topic in known_topics:
        slug = _slugify(topic, 40)
        if slug in lower_text and slug not in seen:
            seen.add(slug)
            links.append(f"[[research/{slug}]]")
    return links


def format_wiki_page(note: ResearchNote) -> str:
    """Render a ResearchNote as a complete wiki-style markdown page."""
    # Tags
    tags_yaml = ", ".join(note.tags)

    # Aliases
    aliases_yaml = "\n".join(f"  - {a}" for a in note.aliases)

    # Build frontmatter
    frontmatter = [
        "---",
        f"tags: [{tags_yaml}]" if tags_yaml else "tags: []",
        "aliases:",
        aliases_yaml if aliases_yaml else "  []",
        f"created: {note.created}",
        f"updated: {note.updated}",
        f"sources: {sum(p.get('total_sources', 0) for p in note.passes)}",
        "---",
        "",
    ]

    # Body
    lines = [
        f"# {note.title}",
        "",
        "## Overview",
        f"- **Query**: {note.query}",
        f"- **Research Passes**: {len(note.passes)}",
        f"- **Total Sources**: {sum(p.get('total_sources', 0) for p in note.passes)}",
        "",
        "## Executive Summary",
        note.executive_summary or "No summary yet.",
        "",
        "## Key Points",
    ]
    for pt in note.key_points[:15]:
        lines.append(f"- {pt}")

    lines += ["", "## Actionable Items"]
    for item in note.actionable:
        lines.append(f"- {item}")
    if not note.actionable:
        lines.append("- (none detected)")

    # Future Exploration
    lines += ["", "## Future Exploration"]
    if note.future_exploration:
        for topic, items in note.future_exploration.items():
            lines.append("")
            lines.append(f"### {topic}")
            for item in items[:5]:
                lines.append(f"- {item}")
    else:
        lines.append("- (none detected)")

    # Backlinks
    lines += ["", "## Backlinks"]
    if note.backlinks:
        for bl in note.backlinks:
            lines.append(f"- {bl}")
    else:
        lines.append("- (none yet)")

    # Wiki-suggested links in content
    known = list(note.future_exploration.keys()) + ["agent memory",
                                                     "knowledge graph",
                                                     "personal knowledge management"]
    content_text = " ".join(note.key_points) + " " + note.executive_summary
    suggested = _extract_wikilinks(content_text, known)
    if suggested:
        lines += ["", "### Related"]
        for link in suggested:
            lines.append(f"- {link}")

    lines.append("")  # blank before passes
    lines.append("---")
    lines.append("")

    # Passes
    for i, pd in enumerate(note.passes):
        pnum = i + 1
        ts = pd.get("timestamp", "unknown")
        summary = pd.get("summary", "")
        points = pd.get("key_points", [])
        sources = pd.get("sources", [])

        # Numbered footnotes for this pass
        footnotes = []
        for si, src in enumerate(sources):
            fid = f"^{pnum}.{si + 1}"
            footnotes.append((fid, src))

        lines += [
            f"## Pass {pnum} ({ts})",
            "",
            f"**Sources Found**: {pd.get('total_sources', 0)}",
            "",
            "### Summary",
            summary,
            "",
            "### Key Points",
        ]
        for pt in points:
            lines.append(f"- {pt}")

        if footnotes:
            lines += ["", "### Footnotes"]
            for fid, src in footnotes:
                lines.append(f"[{fid}]: {src}")

        lines.append("")  # spacing between passes

    return "\n".join(frontmatter + lines)


def update_wiki_page(
    existing_body: str,
    new_pass: dict,
    query: str,
    slug: str,
    future_exploration: dict[str, list[str]],
    backlinks: list[str],
) -> str:
    """Update an existing wiki note with a new pass, regenerating all headers."""
    from helos.research.skills import _extract_actionable

    # Parse existing passes from body
    existing_passes = _parse_passes_from_wiki(existing_body)

    # Append new pass
    existing_passes.append(new_pass)

    # Gather all summaries and key points
    all_summaries = [p.get("summary", "") for p in existing_passes]
    all_points: list[str] = []
    seen: set[str] = set()
    for p in existing_passes:
        for pt in p.get("key_points", []):
            c = pt.strip()
            if c and c not in seen:
                seen.add(c)
                all_points.append(c)

    actionable = _extract_actionable(all_summaries)

    # Extract topics from future_exploration keys
    topics = list(future_exploration.keys())

    # Parse created date from existing frontmatter
    created_match = re.search(r"^created: (.+)", existing_body, re.MULTILINE)
    created = created_match.group(1).strip() if created_match else datetime.now(timezone.utc).strftime("%Y-%m-%d")

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    note = ResearchNote(
        title=f"Research: {query[:60]}",
        slug=slug,
        query=query,
        tags=_generate_tags(query, topics),
        aliases=[slug],
        passes=existing_passes,
        backlinks=backlinks,
        future_exploration=future_exploration,
        executive_summary=" ".join(all_summaries),
        key_points=all_points,
        actionable=actionable,
        created=created,
        updated=now,
    )

    return format_wiki_page(note)


def _parse_passes_from_wiki(body: str) -> list[dict]:
    """Extract pass data from existing wiki note body."""
    passes = []
    sections = re.split(r"^## Pass (\d+) \((.*?)\)", body, flags=re.MULTILINE)
    i = 1
    while i + 2 < len(sections):
        pnum = int(sections[i].strip())
        pts = sections[i + 1].strip()
        pbody = sections[i + 2]

        summary_m = re.search(r"### Summary\s*\n(.+?)(?=\n###|\Z)", pbody, re.DOTALL)
        kp_m = re.search(r"### Key Points\s*\n(.+?)(?=\n###|\Z)", pbody, re.DOTALL)
        fn_m = re.search(r"### Footnotes\s*\n(.+?)(?=\Z)", pbody, re.DOTALL)

        kp = re.findall(r"^- (.+)", kp_m.group(1)) if kp_m else []
        src = []
        if fn_m:
            src = re.findall(r"\[\^[\d.]+]: (.+)", fn_m.group(1))

        passes.append({
            "pass_num": pnum,
            "timestamp": pts,
            "summary": summary_m.group(1).strip() if summary_m else "",
            "key_points": [s.strip() for s in kp],
            "sources": [s.strip() for s in src],
            "total_sources": len(src),
        })
        i += 3
    return passes
