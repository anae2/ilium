"""Research Skills — discrete, callable operations for Thoth.

Each skill is a named, typed operation with a JSON schema and a handler
function.  Skills can be called individually or composed into a protocol
by the ResearchPipeline.

Usage:
    from helos.research.skills import skills
    result = skills.call("web_search", query="your question", num_results=5)
"""

from __future__ import annotations

import hashlib
import logging
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable

import httpx

logger = logging.getLogger("helos.research.skills")


# ---------------------------------------------------------------------------
# Skill definition
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResearchSkill:
    name: str
    description: str
    parameters: dict
    handler: Callable[..., Any]


# ---------------------------------------------------------------------------
# HTTP client (shared, lazy)
# ---------------------------------------------------------------------------

_client: httpx.Client | None = None


def _get_client() -> httpx.Client:
    global _client
    if _client is None:
        _client = httpx.Client(timeout=30.0, follow_redirects=True, headers={
            "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                           "AppleWebKit/537.36 (KHTML, like Gecko) "
                           "Chrome/120.0.0.0 Safari/537.36"),
        })
    return _client


# ---------------------------------------------------------------------------
# Skill: question_refine
# ---------------------------------------------------------------------------


def _question_refine(query: str = "") -> dict:
    """Refine a raw query into a structured research question."""
    cleaned = query.strip().rstrip("?")
    return {
        "original": query,
        "refined": cleaned,
        "keywords": [w.lower() for w in cleaned.split() if len(w) > 3],
    }


# ---------------------------------------------------------------------------
# Skill: web_search
# ---------------------------------------------------------------------------


def _web_search(query: str, num_results: int = 8) -> list[dict]:
    """Search the web via DuckDuckGo HTML search (no API key required).

    Returns a list of {url, title, snippet} dicts ranked by relevance.
    Includes a small random delay to avoid rate limiting.
    """
    import random
    import time as _time

    _time.sleep(random.uniform(0.5, 1.5))
    url = "https://html.duckduckgo.com/html/"
    params = {"q": query}
    try:
        resp = _get_client().post(url, data=params)
        resp.raise_for_status()
    except Exception as e:
        logger.warning("web_search failed: %s", e)
        return []

    results = []
    seen_urls: set[str] = set()

    for match in re.finditer(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>'
        r'.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>',
        resp.text,
        re.DOTALL,
    ):
        href = match.group(1)
        title = re.sub(r"<[^>]+>", "", match.group(2)).strip()
        snippet = re.sub(r"<[^>]+>", "", match.group(3)).strip()

        if href in seen_urls:
            continue
        seen_urls.add(href)

        results.append({
            "url": href,
            "title": title,
            "snippet": snippet,
        })
        if len(results) >= num_results:
            break

    logger.info("web_search: %d results for '%s'", len(results), query[:60])
    return results


# ---------------------------------------------------------------------------
# Skill: web_scrape
# ---------------------------------------------------------------------------


def _web_scrape(urls: list[str]) -> list[dict]:
    """Fetch and extract readable text from a list of URLs."""
    if isinstance(urls, str):
        urls = [urls]

    results = []
    client = _get_client()

    for url in urls:
        try:
            resp = client.get(url)
            resp.raise_for_status()
        except Exception as e:
            logger.warning("web_scrape failed for %s: %s", url, e)
            results.append({"url": url, "content": "", "error": str(e)})
            continue

        text = resp.text
        # Strip <script>, <style> blocks
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL)
        # Strip remaining tags, collapse whitespace
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        # Keep first ~8000 chars
        content = text[:8000]

        results.append({
            "url": url,
            "content": content,
            "length": len(content),
        })
        time.sleep(0.5)  # polite delay

    logger.info("web_scrape: %d pages scraped", len(results))
    return results


# ---------------------------------------------------------------------------
# Skill: source_track
# ---------------------------------------------------------------------------


def _source_track(search_results: list[dict], scraped: list[dict] | None = None) -> dict:
    """Build a provenance manifest from search results and scraped content."""
    from helos.research.sources import SourceTracker

    tracker = SourceTracker()

    for r in search_results:
        tracker.add(
            url=r.get("url", ""),
            title=r.get("title", ""),
            snippet=r.get("snippet", ""),
            relevance=0.5,
            depth=0,
        )

    if scraped:
        for s in scraped:
            url = s.get("url", "")
            existing = None
            for src in tracker.all():
                if src.url == url:
                    existing = src
                    break
            if existing:
                existing.depth = 1
                existing.relevance = min(1.0, existing.relevance + 0.2)
                existing.content_hash = hashlib.md5(
                    s.get("content", "").encode()
                ).hexdigest()

    return tracker.manifest()


# ---------------------------------------------------------------------------
# Skill: synthesize
# ---------------------------------------------------------------------------


def _synthesize(findings: list[dict], query: str = "") -> dict:
    """Combine search results + scraped content into a structured synthesis.

    Uses a template-based approach.  In future could delegate to an LLM
    via PluginContext.llm.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    sources = []
    key_points = []

    for f in findings:
        if isinstance(f, dict):
            title = f.get("title", "") or f.get("url", "")
            snippet = f.get("snippet", "") or f.get("content", "")[:300]
            sources.append(f"- [{title}]({f.get('url', '')})")
            if snippet:
                point = snippet.strip()
                if point not in key_points:
                    key_points.append(point)

    synthesis = {
        "query": query,
        "synthesized_at": now,
        "summary": " ".join(key_points[:5]) if key_points else "No findings.",
        "key_points": key_points[:10],
        "sources": sources,
        "total_sources": len(sources),
    }
    return synthesis


# ---------------------------------------------------------------------------
# Skill: knowledge_ingest
# ---------------------------------------------------------------------------


def _knowledge_ingest(synthesis: dict) -> dict:
    """Add research findings as nodes + edges in the knowledge graph."""
    from helos.knowledge.graph import knowledge_graph

    q = synthesis.get("query", "unknown")
    ts = datetime.now(timezone.utc).isoformat()
    node_id = f"research:{q[:60]}:{ts}"

    knowledge_graph.add_node(
        node_id,
        type="research",
        query=q,
        summary=synthesis.get("summary", "")[:500],
        source_count=synthesis.get("total_sources", 0),
        created_at=ts,
    )

    for src in synthesis.get("sources", []):
        src_id = f"source:{hashlib.md5(src.encode()).hexdigest()[:12]}"
        knowledge_graph.add_node(src_id, type="source", url=src)
        knowledge_graph.add_edge(node_id, src_id, relation="cites")

    return {
        "graph_node": node_id,
        "graph_size": len(knowledge_graph),
        "edges_created": synthesis.get("total_sources", 0),
    }


# ---------------------------------------------------------------------------
# Skill: vault_write
# ---------------------------------------------------------------------------


def _vault_write(synthesis: dict) -> dict:
    """Append a research pass to a per-query vault note.

    If the file exists, the new pass is appended as ``## Pass N`` and
    the header section (Overview / Executive Summary / Key Points /
    Actionable Items / Future Exploration) is regenerated from **all**
    accumulated passes.
    """
    from helos.knowledge.obsidian import ObsidianBridge

    query = synthesis.get("query", "Untitled Research")
    title = f"Research: {query[:60]}"
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", query[:40]).strip("_").lower()
    filename = f"Research/Ilium/{slug}.md"

    bridge = ObsidianBridge()
    existing = bridge.read_note(filename)

    if existing:
        passes_data = _parse_vault_passes(existing, query)
    else:
        passes_data = []

    pass_num = len(passes_data) + 1
    now_ts = datetime.now(timezone.utc)
    date_str = now_ts.strftime("%Y-%m-%d %H:%M:%S UTC")

    # --- Build new pass section ---
    new_pass_lines = [
        "",
        f"## Pass {pass_num} ({now_ts.strftime('%Y-%m-%dT%H:%M:%SZ')})",
        "",
        f"**Sources Found**: {synthesis.get('total_sources', 0)} | "
        f"**Synthesized**: {date_str}",
        "",
        "### Summary",
        synthesis.get("summary", "No summary."),
        "",
        "### Key Points",
    ]
    for pt in synthesis.get("key_points", []):
        new_pass_lines.append(f"- {pt}")
    new_pass_lines += ["", "### Sources"]
    for src in synthesis.get("sources", []):
        new_pass_lines.append(f"- {src}")

    passes_data.append({
        "pass_num": pass_num,
        "timestamp": now_ts.isoformat(),
        "summary": synthesis.get("summary", ""),
        "key_points": synthesis.get("key_points", []),
        "sources": synthesis.get("sources", []),
        "total_sources": synthesis.get("total_sources", 0),
    })

    # --- Regenerate header ---
    started = passes_data[0]["timestamp"][:10]
    all_summaries = [p["summary"] for p in passes_data]
    all_points: list[str] = []
    seen_points: set[str] = set()
    for p in passes_data:
        for pt in p.get("key_points", []):
            clean = pt.strip()
            if clean and clean not in seen_points:
                seen_points.add(clean)
                all_points.append(clean)

    actionable = _extract_actionable(all_summaries)
    future_avenues = _extract_future_exploration(all_summaries, all_points)
    total_sources = sum(p["total_sources"] for p in passes_data)

    header = [
        f"# {title}",
        "",
        "## Overview",
        f"- **Started**: {started}",
        f"- **Last Updated**: {date_str}",
        f"- **Research Passes**: {pass_num}",
        f"- **Total Sources**: {total_sources}",
        "",
        "## Executive Summary",
        " ".join(all_summaries) if all_summaries else "No findings yet.",
        "",
        "## Key Points",
    ]
    for pt in all_points[:15]:
        header.append(f"- {pt}")
    header += ["", "## Actionable Items"]
    for item in actionable:
        header.append(f"- {item}")
    if not actionable:
        header.append("- (no actionable patterns detected)")
    header += ["", "## Future Exploration"]
    if future_avenues:
        for topic, items in future_avenues.items():
            header.append("")
            header.append(f"### {topic}")
            for item in items[:5]:
                header.append(f"- {item}")
    else:
        header.append("- (no future exploration avenues detected)")

    # --- Assemble final body ---
    body_lines = header + ["", "---"]
    for pd in passes_data:
        ts = pd["timestamp"]
        pnum = pd["pass_num"]
        body_lines += [
            "",
            f"## Pass {pnum} ({ts})",
            "",
            f"**Sources Found**: {pd['total_sources']} | "
            f"**Synthesized**: {ts}",
            "",
            "### Summary",
            pd["summary"],
            "",
            "### Key Points",
        ]
        for pt in pd.get("key_points", []):
            body_lines.append(f"- {pt}")
        body_lines += ["", "### Sources"]
        for src in pd.get("sources", []):
            body_lines.append(f"- {src}")

    body = "\n".join(body_lines)
    path = bridge.write_note(filename, body)

    return {"filename": filename, "path": str(path), "title": title, "pass": pass_num}


def _parse_vault_passes(text: str, query: str) -> list[dict]:
    """Parse existing vault note into list of pass dicts."""
    import re as _re
    passes = []
    # Split on "## Pass N (" to extract each pass section
    sections = _re.split(r"^## Pass (\d+) \((.*?)\)", text, flags=_re.MULTILINE)
    # sections[0] = header content before first pass
    # then alternating [num, ts, body, num, ts, body, ...]
    i = 1
    while i + 2 < len(sections):
        pnum = int(sections[i].strip())
        pts = sections[i + 1].strip()
        body = sections[i + 2]

        summary_m = _re.search(r"### Summary\s*\n(.+?)(?=\n###|\Z)", body, _re.DOTALL)
        kp_block_m = _re.search(r"### Key Points\s*\n(.+?)(?=\n###|\Z)", body, _re.DOTALL)
        src_block_m = _re.search(r"### Sources\s*\n(.+?)(?=\Z)", body, _re.DOTALL)

        kp_matches = _re.findall(r"^- (.+)", kp_block_m.group(1)) if kp_block_m else []
        src_matches = _re.findall(r"^- (.+)", src_block_m.group(1)) if src_block_m else []

        passes.append({
            "pass_num": pnum,
            "timestamp": pts,
            "summary": summary_m.group(1).strip() if summary_m else "",
            "key_points": [p.strip() for p in kp_matches],
            "sources": [s.strip() for s in src_matches],
            "total_sources": len(src_matches),
        })
        i += 3
    return passes


def _extract_actionable(summaries: list[str]) -> list[str]:
    """Heuristic extraction of actionable items from summary text."""
    action_signals = [
        "build", "use", "implement", "integrate", "adopt", "apply",
        "need to", "should", "must", "requires", "pipeline",
        "framework", "tool", "approach", "method", "architecture",
    ]
    items: list[str] = []
    seen: set[str] = set()
    for text in summaries:
        for sentence in re.split(r"[.!?]\s+", text):
            lower = sentence.lower().strip()
            if any(sig in lower for sig in action_signals) and len(sentence) > 20:
                dedup = sentence.strip()[:80]
                if dedup not in seen:
                    seen.add(dedup)
                    items.append(sentence.strip()[:200])
    return items[:8]


def _extract_future_exploration(summaries: list[str], key_points: list[str]) -> dict[str, list[str]]:
    """Extract future research avenues from summaries and key points, categorized by topic.

    Uses explicit future-signal matching.  When no signals are found but
    topics are present, generates default exploration avenues per topic
    so every research note provides a map of where to go next.

    Returns ``{topic_name: [avenue_string, ...]}`` ordered by relevance.
    """
    future_signals = [
        "future research", "further research", "future work", "future direction",
        "open question", "open problem", "open challenge", "open issue",
        "key challenge", "critical challenge", "critical area",
        "limitation", "research gap", "gap", "opportunity",
        "next step", "next steps", "remains to be", "remains unclear",
        "remains an open", "needs to be", "need for",
        "requires further", "direction", "avenue", "future avenue",
        "potential", "emerging", "promising", "unexplored", "unresolved",
        "ongoing debate", "yet to be", "active area", "active research",
        "would benefit from", "calls for", "opens the door",
        "new paradigm", "future research should", "future work should",
        "need for more", "need for better", "challenge is to",
        "key question", "fundamental question", "open research",
        "pushing the boundary", "state of the art", "cutting edge",
        "evolution", "advancement", "breakthrough", "next frontier",
        "not well understood", "poorly understood", "little is known",
        "beyond the scope", "further investigation", "future exploration",
        "further exploration", "new approach", "novel method",
        "open research problem", "critical open problem",
    ]

    topic_signals: list[tuple[str, list[str]]] = [
        ("Memory & Retrieval", ["memory", "rag", "retrieval", "vector store",
         "embedding", "recall", "short-term", "long-term", "working memory",
         "episodic", "semantic", "procedural", "mem0", "letta", "cognee",
         "hindsight", "zep", "memory system"]),
        ("Knowledge Representation", ["knowledge graph", "ontology", "semantic",
         "representation", "schema", "taxonomy", "triple", "entity",
         "relation extraction", "knowledge base", "linked data",
         "graph database"]),
        ("Multi-Agent Systems", ["multi-agent", "agent coordination",
         "agent communication", "swarm", "agent collaboration", "delegation",
         "agent protocol", "agent network", "agent ecosystem",
         "multi-agent system"]),
        ("Personalization & Adaptation", ["personalization", "personal",
         "user model", "adaptation", "customization", "preference",
         "individual", "behavioral", "user profile", "user-specific"]),
        ("Privacy & Security", ["privacy", "security", "federated",
         "encryption", "permission", "access control", "data governance",
         "confidential", "trust", "data sovereignty"]),
        ("Scalability & Performance", ["scalability", "performance",
         "latency", "throughput", "efficiency", "optimization", "cost",
         "resource", "distributed", "real-time"]),
        ("Evaluation & Metrics", ["evaluation", "benchmark", "metric",
         "measurement", "ground truth", "human evaluation", "automated eval",
         "test set", "dataset", "leaderboard"]),
        ("Learning & Adaptation", ["continual learning", "lifelong learning",
         "fine-tuning", "adaptation", "online learning", "transfer learning",
         "few-shot", "zero-shot", "reinforcement", "incremental"]),
        ("Reasoning & Planning", ["reasoning", "planning", "inference",
         "chain-of-thought", "tool use", "task decomposition",
         "decision making", "problem solving", "logic"]),
        ("Safety & Alignment", ["safety", "alignment", "control",
         "oversight", "monitoring", "guardrail", "jailbreak",
         "robustness", "honesty", "harmlessness", "bias"]),
        ("Human-AI Interaction", ["human-ai", "user experience",
         "interface", "interaction", "feedback", "human-in-the-loop",
         "explainability", "interpretability", "trust", "usability"]),
        ("Architecture & Design", ["architecture", "pipeline", "workflow",
         "orchestration", "modular", "pluggable", "extensible",
         "design pattern", "system design", "framework"]),
        ("Integration & Interoperability", ["integration", "interoperable",
         "api", "protocol", "standard", "compatible", "plugin",
         "bridge", "middleware", "connector"]),
    ]

    text = " ".join(summaries) + " " + " ".join(key_points)
    sentences = re.split(r"[.!?]\s+", text)

    raw_avenues: list[tuple[str, str]] = []
    topics_found: set[str] = set()
    seen_global: set[str] = set()  # dedup across all topics

    for sent in sentences:
        sent = sent.strip()
        if len(sent) < 20:
            continue
        lower = sent.lower()
        matched_topics = []
        for topic, signals in topic_signals:
            if any(s in lower for s in signals):
                matched_topics.append(topic)
                topics_found.add(topic)
        if not matched_topics:
            continue
        matched_signal = any(sig in lower for sig in future_signals)
        if not matched_signal:
            continue
        dedup_key = sent[:100].lower()
        if dedup_key in seen_global:
            continue
        seen_global.add(dedup_key)
        for topic in matched_topics:
            raw_avenues.append((topic, sent[:300]))

    grouped: dict[str, list[str]] = {}
    for topic, avenue in raw_avenues:
        grouped.setdefault(topic, []).append(avenue)

    # Generate default avenues for topics that appeared but had no explicit future signal
    default_templates = {
        "Memory & Retrieval": "Explore how {topic} architectures evolve when integrating long-term semantic memory with episodic buffers",
        "Knowledge Representation": "Investigate {topic} approaches for dynamic, user-specific ontology generation from unstructured data",
        "Multi-Agent Systems": "Study {topic} protocols for decentralized knowledge sharing and verification",
        "Personalization & Adaptation": "Research {topic} methods that preserve individual context across sessions and agent boundaries",
        "Privacy & Security": "Develop {topic} frameworks for permissioned knowledge access in multi-agent environments",
        "Scalability & Performance": "Benchmark {topic} trade-offs between retrieval latency and recall accuracy at scale",
        "Evaluation & Metrics": "Design {topic} standards for measuring knowledge retention and retrieval quality over time",
        "Learning & Adaptation": "Examine {topic} strategies for incrementally updating knowledge without catastrophic forgetting",
        "Reasoning & Planning": "Investigate {topic} over retrieved knowledge as a pathway to more coherent agent behavior",
        "Safety & Alignment": "Study {topic} guarantees for knowledge integrity and provenance in agent memory systems",
        "Human-AI Interaction": "Explore {topic} feedback loops that refine knowledge representations through natural interaction",
        "Architecture & Design": "Compare {topic} patterns for composing memory, retrieval, and reasoning into cohesive agent pipelines",
        "Integration & Interoperability": "Research {topic} standards for cross-platform memory exchange between heterogeneous agents",
    }

    for topic in topics_found:
        if topic not in grouped or not grouped[topic]:
            template = default_templates.get(topic, "Investigate further {topic} approaches and their implications")
            avenue = template.format(topic=topic.lower())
            if avenue[:100].lower() not in seen_global:
                seen_global.add(avenue[:100].lower())
                grouped[topic] = [avenue]

    # Sort topics by number of avenues (most first), limit each topic to 5
    sorted_topics = sorted(grouped.keys(), key=lambda t: len(grouped[t]), reverse=True)
    return {t: grouped[t][:5] for t in sorted_topics}


# ---------------------------------------------------------------------------
# Skill: reflect
# ---------------------------------------------------------------------------


def _reflect(synthesis: dict | None = None, error: str = "") -> dict:
    """Log research outcomes to reflective memory for system learning."""
    from helos.memory.base import MemoryEntry
    from helos.memory.reflective import ReflectiveMemory
    from helos.kernel.config import config

    summary = synthesis.get("summary", "")[:500] if synthesis else ""
    q = synthesis.get("query", "unknown") if synthesis else "unknown"
    content = (
        f"Research completed for query: {q}\n"
        f"Summary: {summary}\n"
        f"Errors: {error}" if error else ""
    )

    memory = ReflectiveMemory(config)
    entry = MemoryEntry(
        content=content,
        tier="reflective",
        tags=["research", "thoth", q[:30]],
    )
    mem_id = memory.store(entry)

    return {"reflection_id": mem_id, "tier": "reflective"}


# ---------------------------------------------------------------------------
# Skill Registry
# ---------------------------------------------------------------------------


class SkillRegistry:
    """Registry of all research skills, callable by name."""

    def __init__(self):
        self._skills: dict[str, ResearchSkill] = {}

    def register(self, skill: ResearchSkill):
        self._skills[skill.name] = skill

    def get(self, name: str) -> ResearchSkill | None:
        return self._skills.get(name)

    def list(self) -> list[dict]:
        return [
            {"name": s.name, "description": s.description, "parameters": s.parameters}
            for s in self._skills.values()
        ]

    def call(self, name: str, **kwargs) -> Any:
        skill = self.get(name)
        if not skill:
            raise KeyError(f"Unknown skill: {name}. Available: {list(self._skills.keys())}")
        logger.info("skill call: %s kwargs=%s", name, str(kwargs)[:120])
        return skill.handler(**kwargs)

    def __len__(self) -> int:
        return len(self._skills)


# ---------------------------------------------------------------------------
# Populate registry
# ---------------------------------------------------------------------------

skills = SkillRegistry()

skills.register(ResearchSkill(
    name="question_refine",
    description="Refine a raw query into a structured research question with keywords",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Raw research query"},
        },
        "required": ["query"],
    },
    handler=_question_refine,
))

skills.register(ResearchSkill(
    name="web_search",
    description="Search the web for relevant sources via DuckDuckGo (no API key)",
    parameters={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Search query"},
            "num_results": {"type": "integer", "description": "Max results (default 8)"},
        },
        "required": ["query"],
    },
    handler=_web_search,
))

skills.register(ResearchSkill(
    name="web_scrape",
    description="Fetch and extract readable text from one or more URLs",
    parameters={
        "type": "object",
        "properties": {
            "urls": {
                "oneOf": [
                    {"type": "string", "description": "Single URL"},
                    {"type": "array", "items": {"type": "string"}, "description": "List of URLs"},
                ],
                "description": "URL(s) to scrape",
            },
        },
        "required": ["urls"],
    },
    handler=_web_scrape,
))

skills.register(ResearchSkill(
    name="source_track",
    description="Build a provenance manifest from search results and scraped content",
    parameters={
        "type": "object",
        "properties": {
            "search_results": {
                "type": "array",
                "items": {"type": "object"},
                "description": "List of search result dicts from web_search",
            },
            "scraped": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Optional list of scraped page dicts from web_scrape",
            },
        },
        "required": ["search_results"],
    },
    handler=_source_track,
))

skills.register(ResearchSkill(
    name="synthesize",
    description="Combine findings into a structured synthesis with summary, key points, and source list",
    parameters={
        "type": "object",
        "properties": {
            "findings": {
                "type": "array",
                "items": {"type": "object"},
                "description": "Combined search results + scraped content",
            },
            "query": {"type": "string", "description": "Original research query"},
        },
        "required": ["findings"],
    },
    handler=_synthesize,
))

skills.register(ResearchSkill(
    name="knowledge_ingest",
    description="Add research findings as nodes and edges in the knowledge graph",
    parameters={
        "type": "object",
        "properties": {
            "synthesis": {
                "type": "object",
                "description": "Synthesis dict from the synthesize skill",
            },
        },
        "required": ["synthesis"],
    },
    handler=_knowledge_ingest,
))

skills.register(ResearchSkill(
    name="vault_write",
    description="Write a formatted research note to the Obsidian vault",
    parameters={
        "type": "object",
        "properties": {
            "synthesis": {
                "type": "object",
                "description": "Synthesis dict from the synthesize skill",
            },
        },
        "required": ["synthesis"],
    },
    handler=_vault_write,
))

skills.register(ResearchSkill(
    name="reflect",
    description="Log the research process to reflective memory for system learning",
    parameters={
        "type": "object",
        "properties": {
            "synthesis": {
                "type": "object",
                "description": "Optional synthesis dict",
            },
            "error": {"type": "string", "description": "Optional error message"},
        },
    },
    handler=_reflect,
))

# ── Skill: report_write ────────────────────────────────────────────────

def _report_write(
    synthesis: dict,
    report_type: str = "deep-research",
    sections: list | None = None,
    actionable: list | None = None,
    future: list | None = None,
    callouts: list | None = None,
) -> dict:
    """Write a rich, structured research report to the Obsidian vault.

    This skill produces Obsidian-compatible markdown with YAML frontmatter,
    executive summary, key findings, implementation details, actionable items,
    future exploration avenues, and source bibliography.

    Falls back to vault_write if report_writer module is unavailable.
    """
    try:
        from helos.research.report_writer import (
            ReportWriter, Report, ReportType, Priority,
            ActionableItem, FutureAvenue, SourceRef,
        )
    except ImportError:
        logger.warning("report_writer not available, falling back to vault_write")
        return _vault_write(synthesis=synthesis)

    query = synthesis.get("query", "Untitled Research")
    sources = synthesis.get("sources", [])
    summary = synthesis.get("summary", "")

    # Build the Report data model
    report = Report(
        title=f"Research: {query[:60]}",
        query=query,
        report_type=ReportType(report_type) if report_type in [t.value for t in ReportType] else ReportType.DEEP_RESEARCH,
        total_sources=synthesis.get("total_sources", len(sources)),
        executive_summary=summary,
        sources=[SourceRef(url=s if isinstance(s, str) else s.get("url", ""), title=s if isinstance(s, str) else s.get("title", ""), relevance=0.7) for s in sources],
    )

    if sections:
        report.sections = [(s[0], s[1]) for s in sections]

    if actionable:
        for item in actionable:
            if isinstance(item, ActionableItem):
                report.actionable_items.append(item)
            elif isinstance(item, dict):
                report.actionable_items.append(ActionableItem(
                    text=item.get("text", ""),
                    priority=Priority(item.get("priority", "medium")),
                    category=item.get("category", "general"),
                    effort=item.get("effort", "medium"),
                ))

    if future:
        for ave in future:
            if isinstance(ave, FutureAvenue):
                report.future_avenues.append(ave)
            elif isinstance(ave, dict):
                report.future_avenues.append(FutureAvenue(
                    title=ave.get("title", ""),
                    description=ave.get("description", ""),
                    related_topics=ave.get("related_topics", []),
                    priority=Priority(ave.get("priority", "medium")),
                ))

    if callouts:
        report.obsidian_callouts = [(c[0], c[1]) for c in callouts]

    key_points = synthesis.get("key_points", [])
    report.key_findings = key_points if isinstance(key_points, list) else [str(key_points)]

    writer = ReportWriter()
    filepath = writer.write(report)

    return {
        "filename": filepath.name,
        "path": str(filepath),
        "title": report.title,
        "report_type": report_type,
    }


skills.register(ResearchSkill(
    name="report_write",
    description="Write a rich, structured research report with frontmatter, findings, and action items to the Obsidian vault",
    parameters={
        "type": "object",
        "properties": {
            "synthesis": {
                "type": "object",
                "description": "Synthesis dict from the synthesize skill",
            },
            "report_type": {
                "type": "string",
                "description": "Report type: deep-research, harvest, comparable, technical, survey",
            },
            "sections": {
                "type": "array",
                "description": "Optional list of (heading, content) tuples for main body sections",
            },
            "actionable": {
                "type": "array",
                "description": "Optional list of actionable item dicts with text, priority, category, effort",
            },
            "future": {
                "type": "array",
                "description": "Optional list of future exploration avenue dicts",
            },
            "callouts": {
                "type": "array",
                "description": "Optional list of (type, content) Obsidian callout tuples",
            },
        },
        "required": ["synthesis"],
    },
    handler=_report_write,
))
