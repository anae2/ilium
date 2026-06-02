"""𓃀 Layer of Foundation — Wikipedia source layer.

Scrapes Wikipedia for foundational knowledge on the query,
extracting summaries, key concepts, categories, and references.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from helos.research.phases.base import BasePhase, PhaseContext, PhaseResult, thoth_commentary

logger = logging.getLogger("helos.research.phases.wiki")

WIKI_API = "https://en.wikipedia.org/w/api.php"


class WikiPhase(BasePhase):
    key = "wiki"
    name = "Layer of Foundation"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        query = ctx.query
        data: dict[str, Any] = {
            "query": query,
            "articles": [],
            "total_articles": 0,
        }

        # 1) Search Wikipedia
        search_results = self._search(query)
        if not search_results:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "No Wikipedia articles found"},
                thoth_commentary=thoth_commentary(self.key, "No articles found on this layer.", 0),
            )

        # 2) Fetch summaries
        articles = []
        for result in search_results[:5]:
            page = self._get_page(result["title"])
            if page:
                articles.append(page)

        data["articles"] = articles
        data["total_articles"] = len(articles)

        # Extract key concepts
        all_text = " ".join(a.get("extract", "") for a in articles)
        concepts = self._extract_concepts(all_text)

        commentary_text = (
            f"From the Great Library, {len(articles)} article(s) have been examined. "
            f"Key concepts identified: {', '.join(concepts[:8])}."
        )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data={
                **data,
                "key_concepts": concepts,
                "combined_extract": all_text[:5000],
            },
            insight="Wikipedia provides foundational definitions and established knowledge. "
                    "Concepts found: " + ", ".join(concepts[:5]),
            thoth_commentary=thoth_commentary(self.key, commentary_text, len(articles)),
        )

    def _search(self, query: str) -> list[dict]:
        try:
            resp = httpx.get(WIKI_API, params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": 8,
            }, timeout=15.0)
            resp.raise_for_status()
            return resp.json().get("query", {}).get("search", [])
        except Exception as e:
            logger.warning("Wiki search failed: %s", e)
            return []

    def _get_page(self, title: str) -> dict | None:
        try:
            resp = httpx.get(WIKI_API, params={
                "action": "query",
                "titles": title,
                "prop": "extracts|categories|links",
                "exintro": True,
                "explaintext": True,
                "pllimit": 10,
                "format": "json",
            }, timeout=15.0)
            resp.raise_for_status()
            pages = resp.json().get("query", {}).get("pages", {})
            for pid, page in pages.items():
                if pid != "-1":
                    return {
                        "title": page.get("title", title),
                        "extract": page.get("extract", "")[:3000],
                        "categories": [c.get("title", "") for c in page.get("categories", [])[:8]],
                        "links": [l.get("title", "") for l in page.get("links", [])[:10]],
                        "url": f"https://en.wikipedia.org/wiki/{title.replace(' ', '_')}",
                    }
        except Exception as e:
            logger.warning("Wiki page fetch failed for '%s': %s", title, e)
        return None

    def _extract_concepts(self, text: str) -> list[str]:
        words = re.findall(r"[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*", text)
        seen: set[str] = set()
        concepts = []
        for w in words:
            w = w.strip()
            if w and len(w) > 4 and w.lower() not in seen:
                seen.add(w.lower())
                concepts.append(w)
        return concepts[:15]
