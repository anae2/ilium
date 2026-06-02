"""𓋴 Layer of the Living Web — general web search.

Reuses and extends the existing web_search skill, wrapping its output
with Thoth's contextual commentary.
"""

from __future__ import annotations

import logging
from typing import Any

from helos.research.phases.base import BasePhase, PhaseContext, PhaseResult, thoth_commentary
from helos.research.skills import skills

logger = logging.getLogger("helos.research.phases.web")


class WebPhase(BasePhase):
    key = "web"
    name = "Layer of the Living Web"

    def execute(self, ctx: PhaseContext) -> PhaseResult:
        query = ctx.query
        data: dict[str, Any] = {
            "query": query,
            "results": [],
            "total_results": 0,
        }

        results = skills.call("web_search", query=query, num_results=10)
        if not results:
            return PhaseResult(
                phase_key=self.key,
                phase_name=self.name,
                success=True,
                data={**data, "note": "No web results returned (rate limit or empty)"},
                thoth_commentary=thoth_commentary(self.key, "The Living Web is silent on this query.", 0),
            )

        data["results"] = results
        data["total_results"] = len(results)

        # Extract domains and topics
        domains = list(set(r.get("url", "").split("/")[2] for r in results if r.get("url")))
        snippets = [r.get("snippet", "") for r in results if r.get("snippet")]

        commentary_text = (
            f"The Living Web yielded {len(results)} voices across "
            f"{len(domains)} domains.  "
            f"Dominant sources include: {', '.join(domains[:5])}."
        )

        return PhaseResult(
            phase_key=self.key,
            phase_name=self.name,
            success=True,
            data=data,
            insight=f"{len(results)} web sources from {len(domains)} domains. "
                    f"Top domains: {', '.join(domains[:3])}",
            thoth_commentary=thoth_commentary(self.key, commentary_text, len(results)),
        )
