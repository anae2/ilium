#!/usr/bin/env python3
"""
Actionable Tracker
------------------
Scans research notes in the Ilium vault for ``## Actionable Items`` sections,
extracts each bullet, classifies it by *type* (personalization, privacy,
architecture, evaluation, scalability, other), and records the entry in an
index markdown file.

Each entry is weighted by:
    weight = impact_score * relevance_score
where ``impact_score`` is a static numeric rating (1‑3) supplied in the note
and ``relevance_score`` is obtained from Helen's interest profile (the same
scoring used by the relevance engine).

Running the script updates ``actionable_index.md`` which can be referenced by
future research recommendation pipelines.
"""

import re
import json
from pathlib import Path
from typing import List, Dict

# Helos imports – adjust sys.path if needed by callers
from helos.research.relevance_engine import get_relevance_engine
from helos.research.helena_profile import get_helena_profile

VAULT_ROOT = Path("C:/Ilium/helos/vault/Research/Ilium")
INDEX_PATH = VAULT_ROOT / "actionable_index.md"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def classify_item(text: str) -> str:
    """Rich keyword‑based classification of an actionable item.
    Returns one of: personalization, privacy, evaluation, architecture,
    scalability, knowledge, integration, other.
    The rules have been expanded to capture more nuanced topics.
    """
    lowered = text.lower()
    # Personalization / adaptation
    if any(k in lowered for k in ["personalization", "adaptation", "context", "user‑profile", "user profile"]):
        return "personalization"
    # Privacy / security / permissions
    if any(k in lowered for k in ["privacy", "security", "permission", "access control", "encryption"]):
        return "privacy"
    # Evaluation / metrics / benchmarking
    if any(k in lowered for k in ["evaluation", "metrics", "benchmark", "measurement", "criteria"]):
        return "evaluation"
    # Architecture / design patterns
    if any(k in lowered for k in ["architecture", "design", "pattern", "pipeline", "framework"]):
        return "architecture"
    # Scalability / performance / latency
    if any(k in lowered for k in ["scalability", "performance", "latency", "throughput", "resource"]):
        return "scalability"
    # Knowledge graph / isolation / connectivity
    if any(k in lowered for k in ["knowledge", "graph", "node", "connectivity", "isolation"]):
        return "knowledge"
    # Integration / interoperability / API
    if any(k in lowered for k in ["integration", "interoperability", "api", "connector", "hook"]):
        return "integration"
    return "other"



def parse_actionable_section(note_path: Path) -> List[Dict]:
    """Extract actionable bullets from a research note.
    Returns a list of dicts with keys: ``topic``, ``type``, ``impact``.
    The note is expected to have a ``## Actionable Items`` heading and bullets
    like ``- <description>`` where an optional ``[impact:X]`` tag can be used.
    If no explicit impact tag is present, a default of ``2`` (medium) is used.
    The tag can be numeric (1‑3) or textual (low/medium/high).
    """
    content = note_path.read_text(encoding="utf-8")
    lines = content.splitlines()
    items = []
    in_section = False
    for line in lines:
        if re.match(r"^##\s*Actionable Items", line, re.IGNORECASE):
            in_section = True
            continue
        if in_section:
            if line.startswith("##"):
                # End of section
                break
            m = re.match(r"^\s*-\s+(.*)", line)
            if m:
                text = m.group(1).strip()
                # Look for an impact tag e.g. [impact:3] or [impact:high]
                imp_match = re.search(r"\[impact\s*[:=]\s*([\w]+)\]", text, re.IGNORECASE)
                if imp_match:
                    raw = imp_match.group(1).lower()
                    if raw.isdigit():
                        impact = int(raw)
                    else:
                        impact = {"low":1, "medium":2, "high":3}.get(raw, 2)
                else:
                    impact = 2
                # Remove the impact tag from the text for clarity
                clean_text = re.sub(r"\[impact\s*[:=]\s*[\w]+\]", "", text).strip()
                items.append({
                    "topic": clean_text,
                    "type": classify_item(clean_text),
                    "impact": impact,
                })
    return items



def load_existing_index() -> List[Dict]:
    """Load the current index markdown into a list of dicts.
    The file is expected to have a markdown table with headers:
    | Type | Topic | Impact | Relevance | Weight |
    """
    if not INDEX_PATH.exists():
        return []
    rows = []
    for line in INDEX_PATH.read_text(encoding="utf-8").splitlines():
        if line.startswith("|") and not line.startswith("|---"):
            parts = [p.strip() for p in line.strip("|\n").split("|")]
            # Skip the header row (non‑numeric impact)
            if not parts[2].isdigit():
                continue
            if len(parts) >= 5:
                rows.append({
                    "type": parts[0],
                    "topic": parts[1],
                    "impact": int(parts[2]),
                    "relevance": float(parts[3]),
                    "weight": float(parts[4]),
                })
    return rows


def compute_relevance(topic: str) -> float:
    """Return Helen's relevance score for a given topic (0‑1)."""
    helena = get_helena_profile()
    return helena.score_topic(topic)


def merge_items(new_items: List[Dict], existing: List[Dict]) -> List[Dict]:
    """Merge new actionable items with the existing index, avoiding duplicates.
    Duplicates are detected by identical ``topic`` strings.
    """
    merged = {item["topic"].lower(): item for item in existing}
    for item in new_items:
        key = item["topic"].lower()
        relevance = compute_relevance(item["topic"])
        weight = relevance * item["impact"]
        entry = {
            "type": item["type"],
            "topic": item["topic"],
            "impact": item["impact"],
            "relevance": round(relevance, 3),
            "weight": round(weight, 3),
        }
        merged[key] = entry
    # Return sorted by weight descending
    return sorted(merged.values(), key=lambda x: -x["weight"])


def write_index(entries: List[Dict]):
    """Write the markdown index file with a header table."""
    header = "| Type | Topic | Impact | Relevance | Weight |"
    separator = "|---|---|---|---|---|"
    lines = ["# Actionable Items Index", "", header, separator]
    for e in entries:
        lines.append(f"| {e['type']} | {e['topic']} | {e['impact']} | {e['relevance']} | {e['weight']} |")
    INDEX_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    # Scan all markdown notes under the Ilium research vault
    notes = list(VAULT_ROOT.rglob("*.md"))
    all_new = []
    for note in notes:
        all_new.extend(parse_actionable_section(note))
    existing = load_existing_index()
    merged = merge_items(all_new, existing)
    write_index(merged)
    print(f"Actionable index updated – {len(merged)} entries written to {INDEX_PATH}")

if __name__ == "__main__":
    main()
