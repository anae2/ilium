"""𓂋 Layer of Deep Reading — source content analysis.

Follows URLs from previous layers, scrapes full content, and analyzes
for key insights.  Handles articles, books (via excerpts), and video
transcripts (via text extraction).
"""

from __future__ import annotations

import logging
import re
from typing import Any

from helos.research.phases.base import BasePhase, PhaseContext, PhaseResult, thoth_commentary
from helos.research.skills import skills

logger = logging.getLogger("helos.research.phases.content")


class ContentPhase(BasePhase):
    key = "content"
    name = "Layer of Deep Reading"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        query = ctx.query
        data: dict[str, Any] = {
            "query": query,
            "scraped": [],
            "insights": [],
            "total_scraped": 0,
        }

        # Collect URLs from previous layers
        urls = self._collect_urls(ctx)
        if not urls:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "No URLs available from previous layers to analyze"},
                thoth_commentary=thoth_commentary(self.key, "No texts were brought before me for deep reading.", 0),
            )

        # Scrape top URLs
        scraped = skills.call("web_scrape", urls=urls[:6])
        data["scraped"] = scraped
        data["total_scraped"] = len(scraped)

        # Extract insights from each scraped page
        all_insights = []
        for s in scraped:
            content = s.get("content", "")
            if content:
                insights = self._extract_insights(content)
                all_insights.extend(insights)

        data["insights"] = all_insights[:20]

        commentary_text = (
            f"I have read deeply from {len(scraped)} source(s), "
            f"distilling {len(all_insights)} key insights from the text. "
            f"The voices of {len(set(s.get('url', '').split('/')[2] for s in scraped if s.get('url')))} "
            f"distinct domains have been heard."
        )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data=data,
            insight=f"{len(scraped)} sources analyzed, {len(all_insights)} insights extracted. "
                    f"Key themes: {', '.join(all_insights[:3])}",
            thoth_commentary=thoth_commentary(self.key, commentary_text, len(scraped)),
        )

    def _collect_urls(self, ctx: PhaseContext) -> list[str]:
        """Gather all unique URLs from completed layers."""
        urls: list[str] = []
        seen: set[str] = set()

        # From wiki layer
        wiki = ctx.get_layer("wiki")
        if wiki and wiki.success:
            for article in wiki.data.get("articles", []):
                url = article.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    urls.append(url)

        # From web layer
        web = ctx.get_layer("web")
        if web and web.success:
            for r in web.data.get("results", []):
                url = r.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    urls.append(url)

        # From academic layer
        academic = ctx.get_layer("academic")
        if academic and academic.success:
            for p in academic.data.get("papers", []):
                url = p.get("url", "")
                if url and url not in seen:
                    seen.add(url)
                    urls.append(url)

        return urls

    def _extract_insights(self, text: str) -> list[str]:
        """Extract key insight sentences from scraped text."""
        sentences = re.split(r"[.!?]\s+", text)
        insights = []

        signal_words = [
            "key", "important", "significant", "crucial", "essential",
            "fundamental", "novel", "breakthrough", "discovery", "finding",
            "reveals", "demonstrates", "shows that", "suggests that",
            "implies that", "therefore", "thus", "consequently",
            "in conclusion", "we find that", "we show that",
        ]

        for sent in sentences:
            sent = sent.strip()
            if len(sent) < 40 or len(sent) > 400:
                continue
            lower = sent.lower()
            if any(sig in lower for sig in signal_words):
                insights.append(sent[:300])

        return insights[:10]
