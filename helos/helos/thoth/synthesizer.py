"""
Thoth's LLM-Powered Research Synthesis

Uses the Hermes agent framework to produce high-quality research synthesis.
This is called from within the Hermes agent context (via hermes_plugin tools),
so it has access to the full LLM pipeline.
"""

from __future__ import annotations

import json
import logging
import textwrap
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.thoth.synthesis")


def synthesize_research(
    query: str,
    search_results: list[dict],
    scraped: list[dict],
    depth: str = "deep",
) -> dict[str, Any]:
    """
    LLM-powered research synthesis.

    This function is designed to be called from within an LLM agent context.
    It prepares the research context and produces a synthesis prompt.
    The LLM agent then processes this and returns structured JSON.

    Returns a dict with:
    - executive_summary: coherent summary
    - key_findings: list of specific findings
    - actionable_insights: specific recommendations
    - future_research_avenues: open questions
    - cross_references: related topics (as [[wikilink]] strings)
    - confidence: high/medium/low
    - gaps_noted: important uncovered aspects
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    # Prepare sources summary for the LLM
    sources_text = []
    all_content = []

    for i, f in enumerate(scraped[:10] if scraped else search_results[:10], 1):
        title = f.get("title", f"Source {i}")
        url = f.get("url", "")
        content = f.get("content", f.get("snippet", ""))[:2000]

        sources_text.append(f"Source {i}: {title}\nURL: {url}\n\n{content}")
        if content:
            all_content.append(content)

    combined_content = "\n\n---\n\n".join(sources_text[:8])

    prompt = textwrap.dedent(f"""\
    You are Thoth, the Knowledge Manager of Helos. Your task is to synthesize the following research findings into structured, actionable knowledge.

    ## Research Query
    {query}

    ## Time
    {now}

    ## Research Findings
    {combined_content[:8000]}

    ## Output Requirements
    Produce a comprehensive synthesis as a JSON object:

    {{
        "executive_summary": "2-3 paragraph synthesis of the most important findings. Write in clear, specific prose. Avoid vague statements.",
        "key_findings": [
            "Finding 1: specific, substantive, directly supported by sources",
            "Finding 2: ...",
            "Include 5-15 findings. Each must be a complete, informative statement."
        ],
        "actionable_insights": [
            "Specific, concrete action or recommendation derived from findings",
            "3-8 items"
        ],
        "future_research_avenues": [
            "Open question or area needing further investigation",
            "3-5 items"
        ],
        "cross_references": [
            "Related topic name (for wikilinking with [[brackets]])",
            "2-5 items"
        ],
        "confidence": "high|medium|low (based on source quality and consistency)",
        "gaps_noted": [
            "Important aspect not adequately covered by current sources",
            "1-5 items"
        ]
    }}

    Rules:
    - Be specific and precise. Every finding should be substantive.
    - Do NOT include HTML tags in any field.
    - Do NOT use vague generalizations like "more research is needed" as findings.
    - Each finding should be a complete, standalone statement.
    - Cross-references should be concise topic names (for [[wikilinks]]).
    """)

    return {
        "query": query,
        "synthesized_at": now,
        "prompt": prompt,
        "depth": depth,
        "total_sources": len(all_content),
        "total_content_chars": sum(len(c) for c in all_content),
    }


def format_synthesis_result(
    llm_output: str,
    query: str,
    search_results: list[dict],
    scraped: list[dict],
) -> dict[str, Any]:
    """Parse and validate LLM synthesis output."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    sources = []
    for f in (scraped if scraped else search_results):
        if isinstance(f, dict):
            title = f.get("title", "") or f.get("url", "")
            url = f.get("url", "")
            if url:
                sources.append(f"- [{title[:80]}]({url})")

    # Parse JSON from LLM output
    data = {}
    try:
        json_start = llm_output.find("{")
        json_end = llm_output.rfind("}") + 1
        if json_start >= 0 and json_end > json_start:
            data = json.loads(llm_output[json_start:json_end])
    except (json.JSONDecodeError, ValueError):
        # If JSON parsing fails, use the raw output as summary
        data = {"executive_summary": llm_output[:1000]}

    return {
        "query": query,
        "synthesized_at": now,
        "summary": data.get("executive_summary", ""),
        "key_findings": data.get("key_findings", [])[:15],
        "sources": sources,
        "total_sources": len(sources),
        "actionable_items": data.get("actionable_insights", [])[:8],
        "future_avenues": data.get("future_research_avenues", [])[:5],
        "cross_references": data.get("cross_references", [])[:5],
        "confidence": data.get("confidence", "medium"),
        "gaps_noted": data.get("gaps_noted", [])[:5],
        "content_length": sum(len(f.get("content", "")) for f in scraped),
        "synthesis_method": "llm",
    }
