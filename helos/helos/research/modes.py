"""
ResearchMode Registry — defines all research modes and their workflow pipelines.

Each mode is a self-contained research strategy with:
  - trigger_patterns: request patterns that invoke this mode
  - pipeline: ordered list of phases with specific behaviors
  - output_format: how results are structured and stored
  - graphiti_strategy: how knowledge is stored in the graph
  - obsidian_template: how results are reflected to the vault

Modes:
  1. scan       — Quick surface search (existing "quick")
  2. deep       — Full deep research (existing "deep")
  3. explorer   — Open-ended exploration with branching
  4. monitor    — Ongoing monitoring of a topic over time
  5. compare    — Comparative analysis of 2+ subjects
  6. synthesize — Merge multiple existing research threads
  7. extract    — Targeted information extraction from known sources
  8. harvest    — Code/technical pattern extraction (existing "harvest")
  9. auditing   — Systematic review for accuracy/completeness
  10. timeline  — Chronological/event-sequence research
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Literal

# ── Phase definitions ──────────────────────────────────────────────────────

@dataclass(frozen=True)
class PhaseStep:
    name: str
    description: str
    required_skills: list[str] = field(default_factory=list)
    optional_skills: list[str] = field(default_factory=list)
    timeout_s: int = 60
    condition: str | None = None  # "always" | "if_sources_found" | "if_graph_empty" | custom
    branching: dict[str, str] = field(default_factory=dict)  # condition → next_phase


@dataclass(frozen=True)
class ResearchMode:
    name: str
    description: str
    trigger_patterns: list[str]  # Request patterns that invoke this
    pipeline: list[PhaseStep]
    output_format: Literal["note", "report", "comparison_table", "timeline", "graph_update", "monitor_dashboard"]
    graphiti_strategy: Literal["single_node", "node_per_source", "entity_extraction", "relationship_map", "temporal_chain"]
    obsidian_template: str  # Template filename
    priority: int = 0  # Higher = more specific, checked first


# ── Mode Definitions ────────────────────────────────────────────────────────

SCAN_MODE = ResearchMode(
    name="scan",
    description="Quick surface search — find top sources, brief summary, store key facts.",
    trigger_patterns=[
        "quick lookup", "what is", "brief overview", "summarize",
        "find sources about", "initial research on",
    ],
    pipeline=[
        PhaseStep(name="question", description="Refine query",
                   required_skills=["question_refine"], timeout_s=20),
        PhaseStep(name="graph_search", description="Search Graphiti for existing knowledge",
                   required_skills=["graphiti_search"], timeout_s=15,
                   condition="always"),
        PhaseStep(name="web_search", description="Quick web search",
                   required_skills=["web_search"], timeout_s=30),
        PhaseStep(name="synthesize", description="Brief synthesis of findings",
                   required_skills=["synthesize"], timeout_s=30),
        PhaseStep(name="graph_store", description="Store key facts to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=20),
        PhaseStep(name="vault_store", description="Write brief research note",
                   required_skills=["vault_write"], timeout_s=20),
    ],
    output_format="note",
    graphiti_strategy="single_node",
    obsidian_template="scan_result.md",
)

DEEP_MODE = ResearchMode(
    name="deep",
    description="Deep research — comprehensive web search, full scrape, synthesis, provenance, reflection.",
    trigger_patterns=[
        "deep research", "thorough investigation", "comprehensive analysis",
        "research in depth", "detailed study of", "deep dive",
    ],
    pipeline=[
        PhaseStep(name="question", description="Refine and structure research question",
                   required_skills=["question_refine"], timeout_s=30),
        PhaseStep(name="graph_search", description="Check Graphiti for existing research",
                   required_skills=["graphiti_search"], timeout_s=15),
        PhaseStep(name="web_search", description="Broad web search",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="dedup_filter", description="Remove already-known sources",
                   required_skills=["dedup_filter"], timeout_s=10),
        PhaseStep(name="relevance_filter", description="Score and filter by relevance",
                   required_skills=["relevance_filter"], timeout_s=10),
        PhaseStep(name="scrape", description="Deep-scrape top sources",
                   required_skills=["web_scrape"], timeout_s=300),
        PhaseStep(name="track", description="Build provenance manifest",
                   required_skills=["source_track"], timeout_s=30),
        PhaseStep(name="synthesize", description="Synthesize all findings",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Ingest to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write comprehensive research note",
                   required_skills=["vault_write"], timeout_s=30),
        PhaseStep(name="reflect", description="Log research quality",
                   required_skills=["reflect"], timeout_s=20),
    ],
    output_format="report",
    graphiti_strategy="node_per_source",
    obsidian_template="deep_research.md",
)

EXPLORER_MODE = ResearchMode(
    name="explorer",
    description="Open-ended exploration — start with a seed, discover connections, branch into unexpected areas.",
    trigger_patterns=[
        "explore", "what's out there on", "discover", "investigate broadly",
        "map the landscape of", "what do we know about", "research everything about",
    ],
    pipeline=[
        PhaseStep(name="seed", description="Establish seed query and exploration parameters",
                   required_skills=["question_refine"], timeout_s=30),
        PhaseStep(name="graph_search", description="Map existing knowledge graph around topic",
                   required_skills=["graphiti_search"], timeout_s=20),
        PhaseStep(name="breadth_search", description="Wide web search for overview sources",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="scrape_overviews", description="Scrape overview/introductory sources",
                   required_skills=["web_scrape"], timeout_s=180),
        PhaseStep(name="identify_branches", description="Identify subtopics and unexpected connections",
                   required_skills=["extract_topics"], timeout_s=30),
        PhaseStep(name="branch_search", description="Search each discovered branch",
                   required_skills=["web_search"], timeout_s=180),
        PhaseStep(name="deep_scrape", description="Scrape most relevant branch sources",
                   required_skills=["web_scrape"], timeout_s=300),
        PhaseStep(name="synthesize_map", description="Create a knowledge map of the topic space",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Store as connected knowledge graph",
                   required_skills=["graphiti_remember"], timeout_s=45),
        PhaseStep(name="vault_store", description="Write exploration map to vault",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="graph_update",
    graphiti_strategy="relationship_map",
    obsidian_template="exploration_map.md",
)

MONITOR_MODE = ResearchMode(
    name="monitor",
    description="Ongoing monitoring — track a topic over time, alert on changes, build temporal knowledge.",
    trigger_patterns=[
        "monitor", "track", "keep watch on", "alert me when",
        "follow developments in", "ongoing research", "watch this topic",
    ],
    pipeline=[
        PhaseStep(name="setup", description="Define monitoring parameters and check interval",
                   required_skills=["question_refine"], timeout_s=20),
        PhaseStep(name="graph_baseline", description="Record current Graphiti state as baseline",
                   required_skills=["graphiti_search"], timeout_s=15),
        PhaseStep(name="web_search", description="Search for latest developments",
                   required_skills=["web_search"], timeout_s=60),
        PhaseStep(name="diff", description="Compare new findings against baseline",
                   required_skills=["diff_analysis"], timeout_s=20),
        PhaseStep(name="scrape_new", description="Scrape only new/changed content",
                   required_skills=["web_scrape"], timeout_s=120),
        PhaseStep(name="update_graph", description="Add new knowledge to Graphiti with timestamps",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_append", description="Append update to monitoring dashboard note",
                   required_skills=["vault_write"], timeout_s=20),
    ],
    output_format="monitor_dashboard",
    graphiti_strategy="temporal_chain",
    obsidian_template="monitor_dashboard.md",
)

COMPARE_MODE = ResearchMode(
    name="compare",
    description="Comparative analysis — research 2+ subjects side-by-side, identify differences/similarities.",
    trigger_patterns=[
        "compare", "versus", "vs", "difference between", "similarities between",
        "contrast", "pros and cons", "which is better", "evaluate",
    ],
    pipeline=[
        PhaseStep(name="parse_subjects", description="Extract and validate comparison subjects",
                   required_skills=["question_refine"], timeout_s=20),
        PhaseStep(name="graph_search", description="Search Graphiti for each subject",
                   required_skills=["graphiti_search"], timeout_s=20),
        PhaseStep(name="parallel_search", description="Search web for each subject independently",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="scrape_both", description="Scrape top sources for each subject",
                   required_skills=["web_scrape"], timeout_s=300),
        PhaseStep(name="extract_dimensions", description="Identify comparison dimensions",
                   required_skills=["extract_topics"], timeout_s=30),
        PhaseStep(name="synthesize_comparison", description="Build structured comparison",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Store comparison as linked nodes",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write comparison table to vault",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="comparison_table",
    graphiti_strategy="relationship_map",
    obsidian_template="comparison.md",
)

SYNTHESIZE_MODE = ResearchMode(
    name="synthesize",
    description="Merge multiple existing research threads into a unified understanding.",
    trigger_patterns=[
        "synthesize", "combine", "merge research", "bring together",
        "what does all this tell us", "integrate findings", "cross-reference",
    ],
    pipeline=[
        PhaseStep(name="identify_threads", description="Find related research in Graphiti",
                   required_skills=["graphiti_search"], timeout_s=20),
        PhaseStep(name="gather_existing", description="Collect all related research notes",
                   required_skills=["vault_read"], timeout_s=15),
        PhaseStep(name="gap_analysis", description="Identify gaps between existing research",
                   required_skills=["extract_topics"], timeout_s=20),
        PhaseStep(name="fill_gaps", description="Research identified gaps",
                   required_skills=["web_search", "web_scrape"], timeout_s=180),
        PhaseStep(name="synthesize_all", description="Merge all threads into unified synthesis",
                   required_skills=["synthesize"], timeout_s=180),
        PhaseStep(name="graph_store", description="Store synthesis as new knowledge node",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write synthesis report to vault",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="report",
    graphiti_strategy="entity_extraction",
    obsidian_template="synthesis.md",
)

EXTRACT_MODE = ResearchMode(
    name="extract",
    description="Targeted extraction — pull specific information from known sources.",
    trigger_patterns=[
        "extract", "pull from", "find the", "what does X say about",
        "get the", "locate", "find specific", "look up",
    ],
    pipeline=[
        PhaseStep(name="parse_target", description="Identify exact information needed and source",
                   required_skills=["question_refine"], timeout_s=15),
        PhaseStep(name="graph_search", description="Check if answer exists in Graphiti",
                   required_skills=["graphiti_search"], timeout_s=10),
        PhaseStep(name="source_locate", description="Locate the specific source content",
                   required_skills=["web_search"], timeout_s=30,
                   condition="if_graph_empty"),
        PhaseStep(name="scrape", description="Scrape the specific source",
                   required_skills=["web_scrape"], timeout_s=60,
                   condition="if_graph_empty"),
        PhaseStep(name="extract_answer", description="Extract the specific information",
                   required_skills=["extract_answer"], timeout_s=30),
        PhaseStep(name="graph_store", description="Store extracted fact to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=15),
        PhaseStep(name="vault_store", description="Write extraction result to vault",
                   required_skills=["vault_write"], timeout_s=15),
    ],
    output_format="note",
    graphiti_strategy="single_node",
    obsidian_template="extraction.md",
)

HARVEST_MODE = ResearchMode(
    name="harvest",
    description="Technical harvesting — extract code patterns, architecture, and implementation details.",
    trigger_patterns=[
        "harvest", "find code", "implementation of", "how to build",
        "code patterns for", "technical details of", "architecture of",
    ],
    pipeline=[
        PhaseStep(name="parse_target", description="Define harvesting target and scope",
                   required_skills=["question_refine"], timeout_s=20),
        PhaseStep(name="graph_search", description="Check Graphiti for existing technical knowledge",
                   required_skills=["graphiti_search"], timeout_s=15),
        PhaseStep(name="code_search", description="Search for code repos, technical docs",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="deep_scrape", description="Extract code blocks and technical content",
                   required_skills=["web_scrape"], timeout_s=300),
        PhaseStep(name="extract_patterns", description="Extract reusable patterns and architectures",
                   required_skills=["extract_patterns"], timeout_s=60),
        PhaseStep(name="synthesize", description="Synthesize into implementation-ready specs",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Store patterns to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write harvest report to vault",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="report",
    graphiti_strategy="entity_extraction",
    obsidian_template="harvest.md",
)

AUDIT_MODE = ResearchMode(
    name="audit",
    description="Systematic review — verify accuracy, check completeness, identify errors or gaps.",
    trigger_patterns=[
        "audit", "verify", "fact-check", "review for accuracy",
        "is this correct", "validate", "check completeness", "quality review",
    ],
    pipeline=[
        PhaseStep(name="identify_target", description="Identify what to audit (note, claim, research thread)",
                   required_skills=["question_refine"], timeout_s=15),
        PhaseStep(name="graph_search", description="Load existing knowledge from Graphiti",
                   required_skills=["graphiti_search"], timeout_s=15),
        PhaseStep(name="source_verification", description="Verify each claim against original sources",
                   required_skills=["web_search", "web_scrape"], timeout_s=180),
        PhaseStep(name="gap_check", description="Identify missing information or weak claims",
                   required_skills=["extract_topics"], timeout_s=30),
        PhaseStep(name="synthesize_audit", description="Produce audit report with findings",
                   required_skills=["synthesize"], timeout_s=60),
        PhaseStep(name="graph_update", description="Update Graphiti with corrections",
                   required_skills=["graphiti_remember"], timeout_s=20),
        PhaseStep(name="vault_store", description="Write audit report to vault",
                   required_skills=["vault_write"], timeout_s=20),
    ],
    output_format="report",
    graphiti_strategy="entity_extraction",
    obsidian_template="audit.md",
)

TIMELINE_MODE = ResearchMode(
    name="timeline",
    description="Chronological research — build a timeline of events, developments, or evolution of a topic.",
    trigger_patterns=[
        "timeline", "history of", "evolution of", "chronology",
        "when did", "development of", "over time", "sequence of events",
    ],
    pipeline=[
        PhaseStep(name="parse_subject", description="Define the subject and time range",
                   required_skills=["question_refine"], timeout_s=20),
        PhaseStep(name="graph_search", description="Search Graphiti for temporal knowledge",
                   required_skills=["graphiti_search", "graphiti_timeline"], timeout_s=20),
        PhaseStep(name="web_search", description="Search for historical/chronological sources",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="scrape", description="Scrape sources with temporal information",
                   required_skills=["web_scrape"], timeout_s=180),
        PhaseStep(name="extract_dates", description="Extract dates, events, and sequences",
                   required_skills=["extract_temporal"], timeout_s=30),
        PhaseStep(name="build_timeline", description="Construct chronological sequence",
                   required_skills=["synthesize"], timeout_s=60),
        PhaseStep(name="graph_store", description="Store timeline as temporal chain in Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write timeline to vault",
                   required_skills=["vault_write"], timeout_s=20),
    ],
    output_format="timeline",
    graphiti_strategy="temporal_chain",
    obsidian_template="timeline.md",
)



# ── NEW: Focused Mode — Single Source Deep Processing ──────────────────────

FOCUSED_MODE = ResearchMode(
    name="focused",
    description="Deep analysis of a single source — paper, article, codebase, or local document.",
    trigger_patterns=[
        "analyze this", "deep read", "study this paper", "analyze this url",
        "process this document", "deep dive into this", "break down this",
        "analyze this source", "deeply examine", "full analysis of",
    ],
    pipeline=[
        PhaseStep(name="locate", description="Find exact source (URL, local file, DOI)",
                   required_skills=["source_locate"], timeout_s=30),
        PhaseStep(name="scrape_full", description="Full content extraction — all pages, sections",
                   required_skills=["web_scrape", "pdf_extract"], timeout_s=300),
        PhaseStep(name="extract_struct", description="Extract structure: sections, claims, data, citations",
                   required_skills=["extract_struct"], timeout_s=60),
        PhaseStep(name="fact_check", description="Verify key claims against independent sources",
                   required_skills=["source_verification"], timeout_s=120),
        PhaseStep(name="gap_identify", description="Identify what the source does NOT cover",
                   required_skills=["gap_analysis"], timeout_s=30),
        PhaseStep(name="graph_context", description="Query Graphiti for related existing knowledge",
                   required_skills=["graphiti_search"], timeout_s=20),
        PhaseStep(name="cross_ref", description="Compare with existing knowledge — conflicts and alignments",
                   required_skills=["synthesize"], timeout_s=60),
        PhaseStep(name="synthesize_deep", description="Deep analysis: strengths, weaknesses, novelty, limitations",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Store analysis with full provenance to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write detailed analysis note to 06 Sources/",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="report",
    graphiti_strategy="node_per_source",
    obsidian_template="source_analysis.md",
    priority=5,
)

# ── NEW: Meta Mode — Learn From Similar Projects ───────────────────────────

META_MODE = ResearchMode(
    name="meta",
    description="Research how similar projects/systems work and extract optimization ideas.",
    trigger_patterns=[
        "how do other", "research similar to", "competitive analysis of",
        "learn from", "benchmark", "state of the art in",
        "how do others build", "compare approaches to", "best practices for",
        "what are the top", "industry landscape of",
    ],
    pipeline=[
        PhaseStep(name="define_domain", description="Define comparison domain and evaluation criteria",
                   required_skills=["question_refine"], timeout_s=30),
        PhaseStep(name="discover_projects", description="Find similar projects, repos, papers",
                   required_skills=["web_search", "arxiv_search", "github_search"], timeout_s=120),
        PhaseStep(name="deep_analyze", description="Deep-read top projects — architecture, features, tradeoffs",
                   required_skills=["web_scrape"], timeout_s=300),
        PhaseStep(name="extract_patterns", description="Extract reusable patterns, architectures, techniques",
                   required_skills=["extract_patterns"], timeout_s=60),
        PhaseStep(name="compare_to_self", description="Map findings to Helos/Ilium current state",
                   required_skills=["graphiti_search", "extract_topics"], timeout_s=30),
        PhaseStep(name="identify_gaps", description="Identify where Helos is behind or ahead",
                   required_skills=["synthesize"], timeout_s=60),
        PhaseStep(name="propose_improvements", description="Generate prioritized improvement proposals",
                   required_skills=["synthesize"], timeout_s=120),
        PhaseStep(name="graph_store", description="Store comparison and proposals to Graphiti",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write meta-research report to 09 Reports/",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="report",
    graphiti_strategy="entity_extraction",
    obsidian_template="meta_research.md",
    priority=3,
)

# ── Mode Registry ──────────────────────────────────────────────────────────

# ── NEW: Library Mode — Source Collection, Ranking & Study Tracking ─────────

LIBRARY_MODE = ResearchMode(
    name="library",
    description="Identify, collect, rank, and track study progress of information sources.",
    trigger_patterns=[
        "find sources on", "source library for", "collect sources about",
        "build a library of", "what sources exist for", "recommend sources on",
        "curate sources for", "source recommendations for", "best sources on",
        "find me sources", "source collection for", "what should I read about",
    ],
    pipeline=[
        PhaseStep(name="define_scope", description="Define topic, scope, and quality threshold",
                   required_skills=["question_refine"], timeout_s=30),
        PhaseStep(name="discover_sources", description="Multi-source discovery: web, academic, code, communities",
                   required_skills=["web_search", "arxiv_search", "github_search"], timeout_s=180),
        PhaseStep(name="dedup_register", description="Deduplicate and register in Source Library with quality scores",
                   required_skills=["source_register"], timeout_s=30),
        PhaseStep(name="quality_rank", description="Rank by composite quality score (authority, depth, freshness, citations, technical)",
                   required_skills=["source_rank"], timeout_s=20),
        PhaseStep(name="gap_analysis", description="Identify coverage gaps in the source library",
                   required_skills=["source_gap_analysis"], timeout_s=30),
        PhaseStep(name="fill_gaps", description="Search for sources to fill identified gaps",
                   required_skills=["web_search"], timeout_s=120),
        PhaseStep(name="update_library", description="Register gap-fill sources and re-rank",
                   required_skills=["source_register", "source_rank"], timeout_s=30),
        PhaseStep(name="memory_sync", description="Sync source library state to MemoryModule with timestamps",
                   required_skills=["memory_sync"], timeout_s=30),
        PhaseStep(name="graph_store", description="Store library snapshot to Graphiti for time-travel",
                   required_skills=["graphiti_remember"], timeout_s=30),
        PhaseStep(name="vault_store", description="Write library report to vault with ranked source list",
                   required_skills=["vault_write"], timeout_s=30),
    ],
    output_format="report",
    graphiti_strategy="relationship_map",
    obsidian_template="source_library.md",
    priority=4,
)


MODES: dict[str, ResearchMode] = {
    "scan": SCAN_MODE,
    "deep": DEEP_MODE,
    "explorer": EXPLORER_MODE,
    "monitor": MONITOR_MODE,
    "compare": COMPARE_MODE,
    "synthesize": SYNTHESIZE_MODE,
    "extract": EXTRACT_MODE,
    "harvest": HARVEST_MODE,
    "audit": AUDIT_MODE,
    "timeline": TIMELINE_MODE,
    "focused": FOCUSED_MODE,
    "meta": META_MODE,
    "library": LIBRARY_MODE,
}

# Priority order for mode detection (most specific first)
MODE_PRIORITY = [
    "monitor",   # "monitor X" is very specific
    "audit",     # "audit X" is very specific
    "compare",   # "compare X and Y" is very specific
    "extract",   # "extract X from Y" is very specific
    "harvest",   # "harvest X" is very specific
    "timeline",  # "timeline of X" is very specific
    "synthesize",# "synthesize X" is very specific
    "focused",   # "analyze this X" is specific
    "meta",      # "how do others X" is specific
    "library",   # "find sources on X" is specific
    "explorer",  # "explore X" is moderately specific
    "deep",      # "deep research on X" is moderately specific
    "scan",      # fallback for simple queries
]


def detect_mode(request: str) -> ResearchMode:
    """Detect the appropriate research mode from a natural language request.

    Uses pattern matching against trigger_patterns, checked in priority order.
    Falls back to 'scan' if no specific mode matches.
    """
    request_lower = request.lower().strip()

    for mode_name in MODE_PRIORITY:
        mode = MODES[mode_name]
        for pattern in mode.trigger_patterns:
            if pattern.lower() in request_lower:
                return mode

    # Default: scan mode for simple queries
    return SCAN_MODE


def get_mode(name: str) -> ResearchMode | None:
    return MODES.get(name)
