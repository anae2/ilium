"""𓎛 Layer of the Sages — academic journal search.

Searches arXiv and (optionally) Google Scholar for peer-reviewed
papers.  Extracts abstracts, authors, and citation links.
"""

from __future__ import annotations

import logging
import re
from typing import Any

import httpx

from helos.research.phases.base import BasePhase, PhaseContext, PhaseResult, thoth_commentary

logger = logging.getLogger("helos.research.phases.academic")

ARXIV_API = "http://export.arxiv.org/api/query"


class AcademicPhase(BasePhase):
    key = "academic"
    name = "Layer of the Sages"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        query = ctx.query
        data: dict[str, Any] = {
            "query": query,
            "papers": [],
            "total_papers": 0,
        }

        papers = self._search_arxiv(query)
        data["papers"] = papers
        data["total_papers"] = len(papers)

        if not papers:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "No academic papers found on this query"},
                thoth_commentary=thoth_commentary(self.key, "The Halls of the Sages yielded no results.", 0),
            )

        # Extract themes across papers
        all_abstracts = " ".join(p.get("summary", "") for p in papers)

        commentary_text = (
            f"Among the Halls of the Sages, {len(papers)} paper(s) "
            f"have been consulted.  "
            f"Key areas of inquiry: {', '.join(p.get('title', '')[:60] for p in papers[:3])}."
        )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data={
                **data,
                "combined_abstracts": all_abstracts[:5000],
                "key_themes": self._extract_themes(all_abstracts),
            },
            insight=f"{len(papers)} academic papers found. "
                    f"Themes: {', '.join(self._extract_themes(all_abstracts)[:3])}",
            thoth_commentary=thoth_commentary(self.key, commentary_text, len(papers)),
        )

    def _search_arxiv(self, query: str, max_results: int = 8) -> list[dict]:
        try:
            resp = httpx.get(ARXIV_API, params={
                "search_query": f"all:{query}",
                "start": 0,
                "max_results": max_results,
                "sortBy": "relevance",
            }, timeout=30.0)
            resp.raise_for_status()
        except Exception as e:
            logger.warning("arXiv search failed: %s", e)
            return []

        papers = []
        # Parse arXiv XML response
        for entry in re.findall(r"<entry>(.*?)</entry>", resp.text, re.DOTALL):
            title = self._extract_xml_tag(entry, "title")
            summary = self._extract_xml_tag(entry, "summary")
            paper_id = self._extract_xml_tag(entry, "id")
            published = self._extract_xml_tag(entry, "published")

            authors = re.findall(r"<author>.*?<name>(.*?)</name>", entry, re.DOTALL)

            papers.append({
                "title": title,
                "summary": summary[:2000] if summary else "",
                "id": paper_id,
                "url": paper_id.replace("http://", "https://") if paper_id else "",
                "published": published[:10] if published else "",
                "authors": authors[:5],
            })

        return papers

    def _extract_xml_tag(self, text: str, tag: str) -> str:
        m = re.search(f"<{tag}[^>]*>(.*?)</{tag}>", text, re.DOTALL)
        return m.group(1).strip() if m else ""

    def _extract_themes(self, text: str) -> list[str]:
        words = re.findall(r"[A-Z][a-z]{2,}(?:\s[A-Z][a-z]{2,})*", text)
        seen: set[str] = set()
        themes = []
        for w in words:
            w = w.strip()
            if w and len(w) > 5 and w.lower() not in seen:
                seen.add(w.lower())
                themes.append(w)
        return themes[:10]
