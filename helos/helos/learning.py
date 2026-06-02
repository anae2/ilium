"""
Learning Module — Watches all input streams and synthesizes new knowledge.
"""

from __future__ import annotations

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.learning")


@dataclass
class LearningEvent:
    """A knowledge update event."""
    id: str = ""
    timestamp: str = ""
    source: str = ""
    subject: str = ""
    fact: str = ""
    confidence: float = 0.5
    is_new: bool = True
    is_contradiction: bool = False
    synthesis_type: str = ""

    def __post_init__(self):
        if not self.id:
            self.id = str(uuid.uuid4())[:12]
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()


class LearningModule:
    """Continuous learning loop for Ilium Knowledge Base."""

    def __init__(self):
        self._graphiti_url = "http://localhost:3100"
        self._vault_callback = None
        self._event_callback = None
        self._history = []
        self._synthesis_threshold = 3

    def set_callbacks(self, vault_cb=None, event_cb=None):
        self._vault_callback = vault_cb
        self._event_callback = event_cb

    async def on_knowledge_event(self, event_type, data):
        """Main entry point for knowledge events."""
        events = []
        if event_type == "knowledge.research_ingested":
            events.extend(await self._learn_from_research(data))
        elif event_type == "knowledge.reflection_ingested":
            events.extend(await self._learn_from_reflection(data))
        elif event_type == "knowledge.workflow_breakpoint":
            events.extend(await self._learn_from_breakpoint(data))
        self._history.extend(events)
        significant = [e for e in events if e.is_new and e.confidence > 0.7]
        if significant and self._vault_callback:
            try:
                await self._vault_callback(events=significant, source=event_type)
            except Exception as e:
                logger.debug("Encyclopedia callback failed: %s", e)
        if self._event_callback and events:
            try:
                self._event_callback("learning.synthesis_complete", {
                    "events_count": len(events),
                    "new_facts": sum(1 for e in events if e.is_new),
                    "source": event_type,
                })
            except Exception:
                pass
        return events

    async def _learn_from_research(self, data):
        events = []
        units_count = data.get("units_count", 0)
        query = data.get("query", "")
        try:
            existing = await self._graphiti_search(query, num_results=5)
        except Exception:
            existing = []
        if units_count > 0:
            if not existing:
                events.append(LearningEvent(
                    source="research", subject=query,
                    fact="New knowledge domain: " + query + " (" + str(units_count) + " facts)",
                    confidence=0.9, is_new=True, synthesis_type="new_fact",
                ))
            elif len(existing) < 3:
                events.append(LearningEvent(
                    source="research", subject=query,
                    fact="Knowledge deepened: " + query,
                    confidence=0.8, is_new=True, synthesis_type="deepening",
                ))
            else:
                events.append(LearningEvent(
                    source="research", subject=query,
                    fact="Knowledge increment: " + query,
                    confidence=0.7, is_new=False, synthesis_type="increment",
                ))
        return events

    async def _learn_from_reflection(self, data):
        events = []
        for reflection in (data if isinstance(data, list) else [data]):
            daimon = reflection.get("daimon", "unknown")
            for finding in reflection.get("findings", []):
                events.append(LearningEvent(
                    source="reflection",
                    subject=daimon + " self-assessment",
                    fact=str(finding)[:150],
                    confidence=0.7, is_new=True, synthesis_type="deepening",
                ))
        return events

    async def _learn_from_breakpoint(self, data):
        events = []
        findings = data.get("findings", {})
        for gap in findings.get("knowledge_gaps", []):
            events.append(LearningEvent(
                source="workflow_breakpoint",
                subject=gap.get("context", "unknown"),
                fact="Knowledge gap: " + str(gap.get("type", "")),
                confidence=0.8, is_new=True, synthesis_type="new_fact",
            ))
        strategy = findings.get("strategy_assessment", {})
        verdict = strategy.get("verdict", "")
        if verdict in ("suboptimal", "needs_revision"):
            events.append(LearningEvent(
                source="workflow_breakpoint",
                subject="workflow strategy",
                fact="Strategy: " + verdict,
                confidence=0.75, is_new=True,
                synthesis_type="contradiction" if verdict == "needs_revision" else "deepening",
            ))
        return events

    async def synthesize_periodic(self):
        """Periodic synthesis pass for cross-domain connections."""
        events = []
        try:
            all_knowledge = await self._graphiti_search("*", num_results=100)
        except Exception:
            return events
        domains = {}
        for fact in all_knowledge:
            domain = fact.get("domain", "unknown")
            domains.setdefault(domain, []).append(fact)
        for domain, facts in domains.items():
            if len(facts) >= self._synthesis_threshold:
                events.append(LearningEvent(
                    source="periodic_synthesis",
                    subject=domain,
                    fact="Domain " + domain + " has " + str(len(facts)) + " facts - synthesis recommended",
                    confidence=0.6, is_new=True, synthesis_type="connection",
                ))
        return events

    async def _graphiti_search(self, query, num_results=10):
        try:
            import urllib.request
            url = self._graphiti_url + "/search"
            payload = {"query": query, "entity_types": [], "num_results": num_results}
            body = json.dumps(payload).encode()
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode())
                return data.get("results", [])
        except Exception as e:
            logger.debug("Graphiti search failed: %s", e)
            return []


_module = None

def get_learning_module():
    global _module
    if _module is None:
        _module = LearningModule()
    return _module
