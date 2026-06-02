"""
Research system for Helos.

Modules:
    modes.py          — ResearchMode registry (10 modes with trigger patterns, pipelines)
    protocol.py       — Backward-compatible protocol definitions (re-exports from modes)
    pipeline.py        — ResearchPipeline (mode-specific phase dispatch)
    wiki_synthesis.py  — ReportGenerator + WikiSynthesizer
    skills.py          — ResearchSkill registry (web_search, web_scrape, synthesize, etc.)
    sources.py         — SourceTracker (provenance manifest)
    environment.py     — ResearchEnvironment (deduplication)
    relevance.py       — RelevanceProfile (scoring/filtering)
    loop.py            — ResearchDevLoop (multi-cycle R&D)
"""

from helos.research.modes import (
    ResearchMode, PhaseStep, MODES, MODE_PRIORITY,
    detect_mode, get_mode,
    SCAN_MODE, DEEP_MODE, EXPLORER_MODE, MONITOR_MODE,
    COMPARE_MODE, SYNTHESIZE_MODE, EXTRACT_MODE,
    HARVEST_MODE, AUDIT_MODE, TIMELINE_MODE,
)
from helos.research.pipeline import ResearchPipeline, ResearchContext, pipeline
from helos.research.wiki_synthesis import ReportGenerator, WikiSynthesizer, report_generator, wiki_synthesizer

__all__ = [
    "ResearchMode", "PhaseStep", "MODES", "MODE_PRIORITY",
    "detect_mode", "get_mode",
    "SCAN_MODE", "DEEP_MODE", "EXPLORER_MODE", "MONITOR_MODE",
    "COMPARE_MODE", "SYNTHESIZE_MODE", "EXTRACT_MODE",
    "HARVEST_MODE", "AUDIT_MODE", "TIMELINE_MODE",
    "ResearchPipeline", "ResearchContext", "pipeline",
    "ReportGenerator", "WikiSynthesizer",
    "report_generator", "wiki_synthesizer",
]
