"""Agent Dispatch — route agent-name + action to the right handler.

Each agent can register its action handlers.  Callers use
``AgentDispatch.call(agent, action, **kwargs)`` to invoke them.

Registration happens at import time in the agent's own module.
"""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

logger = logging.getLogger("helos.agents.dispatch")


class _AgentDispatch:
    """Singleton dispatch table mapping agent → action → handler."""

    def __init__(self):
        self._handlers: dict[str, dict[str, Callable]] = {}
        self._aliases: dict[str, str] = {}

    def register(
        self,
        agent: str,
        actions: dict[str, Callable],
        aliases: dict[str, str] | None = None,
    ):
        self._handlers[agent] = actions
        if aliases:
            for alias, target in aliases.items():
                self._aliases[f"{agent}.{alias}"] = target
        logger.info("Dispatch registered: agent=%s actions=%d aliases=%d",
                     agent, len(actions), len(aliases or {}))

    def resolve_action(self, agent: str, action: str) -> str:
        alias_key = f"{agent}.{action}"
        return self._aliases.get(alias_key, action)

    def call(self, agent: str, action: str, **kwargs) -> Any:
        agent_actions = self._handlers.get(agent)
        if not agent_actions:
            raise KeyError(
                f"Unknown agent: '{agent}'. "
                f"Known agents: {list(self._handlers.keys())}"
            )
        
        resolved = self.resolve_action(agent, action)
        handler = agent_actions.get(resolved)
        if not handler:
            raise KeyError(
                f"Agent '{agent}' has no action '{action}' "
                f"(resolved to '{resolved}'). "
                f"Available: {list(agent_actions.keys())}"
            )
        
        # Debug: print what we're actually passing to the handler
        logger.debug("dispatch: %s.%s(%s)", agent, resolved, str(kwargs)[:120])
        try:
            return handler(**kwargs)
        except Exception as e:
            logger.error("Handler %s.%s failed with kwargs %s: %s", agent, resolved, kwargs, e)
            raise

    def list_actions(self, agent: str) -> list[dict]:
        agent_actions = self._handlers.get(agent, {})
        return [
            {
                "action": k,
            }
            for k in agent_actions
        ]

    def agents(self) -> list[str]:
        return list(self._handlers.keys())

    def describe(self, agent: str) -> dict:
        from helos.agents.registry import registry as agent_registry
        profile = agent_registry.get(agent) or {}
        actions = self.list_actions(agent)
        return {
            "agent": agent,
            "purpose": profile.get("purpose", ""),
            "capabilities": profile.get("capabilities", []),
            "actions": [a["action"] for a in actions],
            "registered": agent in self._handlers,
        }


dispatch = _AgentDispatch()


# ---------------------------------------------------------------------------
# Thoth registration
# ---------------------------------------------------------------------------


def _register_thoth():
    from helos.research.skills import skills as research_skills
    from helos.research.pipeline import ResearchPipeline

    _pipeline = ResearchPipeline()

    def _research(query: str, depth: str = "quick") -> dict:
        return _pipeline.run(query=query, depth=depth)

    from helos.research.loop import ResearchDevLoop

    _loop = ResearchDevLoop()

    def _rd_loop(query: str, iterations: int = 3, branch_depth: str = "quick") -> dict:
        report = _loop.run(starting_query=query, iterations=iterations, branch_depth=branch_depth)
        return report.to_dict()

    # ── lifecycle-powered actions ───────────────────────────────
    from helos.research.lifecycle import lifecycle as _lifecycle

    def _archive_stale(cutoff_days: int = 30, dry_run: bool = False) -> dict:
        return _lifecycle.archive_stale(cutoff_days=cutoff_days, dry_run=dry_run)

    def _cull_empty(dry_run: bool = False) -> list[dict]:
        return _lifecycle.cull_empty(dry_run=dry_run)

    def _env_prepare(topic: str) -> str:
        return _lifecycle.context_prompt(topic=topic)

    def _env_show(topic: str) -> str:
        return _lifecycle.show_environment(topic)

    def _lifecycle_research(query: str, topic: str = "general", depth: str = "quick",
                            session_id: str | None = None) -> dict:
        return _lifecycle.research(query=query, topic=topic, depth=depth,
                                   session_id=session_id)

    def _lifecycle_rd_loop(query: str, topic: str = "general",
                           iterations: int = 3, depth: str = "quick") -> dict:
        return _lifecycle.rd_loop(query=query, topic=topic,
                                  iterations=iterations, depth=depth)

    def _start_session(query: str, topic: str = "general", depth: str = "quick") -> str:
        return _lifecycle.start_session(query=query, topic=topic, depth=depth)

    def _end_session() -> dict:
        return _lifecycle.end_session()

    def _session_context() -> str:
        return _lifecycle.session_context()

    def _dedup_search(results: list[dict], topic: str = "general") -> list[dict]:
        return _lifecycle.deduplicate_search(results, topic=topic)

    def _list_topics() -> list[dict]:
        return _lifecycle.list_topics()

    def _topic_summary(topic: str) -> dict:
        return _lifecycle.topic_summary(topic)

    def _source_stats() -> dict:
        return _lifecycle.source_stats()

    # ── relevance actions ────────────────────────────────────────
    from helos.research.relevance import engine as _rel_engine, builder as _rel_builder

    def _relevance_score(content: str | dict, task: str = "") -> dict:
        profile = _rel_builder.build_profile(task=task)
        result = _rel_engine.score(content, profile)
        return result.to_dict()

    def _relevance_filter(items: list, task: str = "", threshold: float = 0.25) -> list[dict]:
        profile = _rel_builder.build_profile(task=task)
        filtered = _rel_engine.filter(items, profile, threshold=threshold)
        return [
            {"score": f["score"].to_dict(), "item_preview": str(f["item"])[:120]}
            for f in filtered
        ]

    def _relevance_rank(items: list, task: str = "") -> list[dict]:
        profile = _rel_builder.build_profile(task=task)
        ranked = _rel_engine.rank(items, profile)
        return [
            {"rank": i+1, "score": r["score"].to_dict(),
             "item_preview": str(r["item"])[:120]}
            for i, r in enumerate(ranked)
        ]

    def _relevance_explain(content: str | dict, task: str = "") -> str:
        profile = _rel_builder.build_profile(task=task)
        return _rel_engine.explain(content, profile)

    def _helen_filter(items: list, threshold: float = 0.3) -> list[dict]:
        from helos.research.relevance import helen_filter as _hf
        return _hf(items, threshold=threshold)

    dispatch.register(
        agent="thoth",
        actions={
            # original
            "research": _research,
            "question_refine": lambda query: research_skills.call("question_refine", query=query),
            "web_search": lambda query, num_results=8: research_skills.call("web_search", query=query, num_results=num_results),
            "web_scrape": lambda urls: research_skills.call("web_scrape", urls=urls),
            "source_track": lambda search_results, scraped=None: research_skills.call("source_track", search_results=search_results, scraped=scraped),
            "synthesize": lambda findings, query="": research_skills.call("synthesize", findings=findings, query=query),
            "knowledge_ingest": lambda synthesis: research_skills.call("knowledge_ingest", synthesis=synthesis),
            "vault_write": lambda synthesis: research_skills.call("vault_write", synthesis=synthesis),
            "reflect": lambda synthesis=None, error="": research_skills.call("reflect", synthesis=synthesis, error=error),
            "rd_loop": _rd_loop,
            # lifecycle
            "archive": _archive_stale,
            "cull": _cull_empty,
            "env_prepare": _env_prepare,
            "env_show": _env_show,
            "lifecycle_research": _lifecycle_research,
            "lifecycle_loop": _lifecycle_rd_loop,
            "dedup": _dedup_search,
            "topics": _list_topics,
            "topic_summary": _topic_summary,
            "source_stats": _source_stats,
            "start_session": _start_session,
            "end_session": _end_session,
            "session_context": _session_context,
            # relevance
            "relevance_score": _relevance_score,
            "relevance_filter": _relevance_filter,
            "relevance_rank": _relevance_rank,
            "relevance_explain": _relevance_explain,
            "helen_filter": _helen_filter,
        },
        aliases={
            "search": "web_search",
            "scrape": "web_scrape",
            "track": "source_track",
            "ingest": "knowledge_ingest",
            "store": "vault_write",
            "refine": "question_refine",
            "loop": "rd_loop",
            "develop": "rd_loop",
            # lifecycle
            "archive_stale": "archive",
            "cull_empty": "cull",
            "environment": "env_show",
            "env": "env_show",
            "context": "env_prepare",
            "begin_session": "start_session",
            "close_session": "end_session",
            "session": "session_context",
            # relevance
            "score": "relevance_score",
            "filter": "relevance_filter",
            "rank": "relevance_rank",
            "explain": "relevance_explain",
            "helen": "helen_filter",
        },
    )


_register_thoth()
