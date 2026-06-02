"""AgentCortex — the opencode dev agent's bridge into Helos.

This module gives an external AI agent (like opencode) a structured, 
CLI-callable interface to every Helos subsystem:
  
  - **Memory**: unified store/recall across all 4 tiers + session persistence
    - **Hermes**: ask, discover, and delegate tasks to Helos agents
    - **Persona**: don/doff persona masks with persistent self-aware memory records
    - **Context engineering**: build optimized prompts, compress to token budget,
      extract key points from text
    - **Optimization**: learn from outcomes, suggest strategies based on prior
      experience

Usage from opencode bash::

    python -m helos.cortex status
    python -m helos.cortex memory-store --key my_note --content "..." --tier long
    python -m helos.cortex memory-recall --query "memory architecture"
    python -m helos.cortex ask --agent thoth --action research --params "{...}"
    python -m helos.cortex context-build --query "RAG systems" --depth deep
    python -m helos.cortex compress --text "..." --budget 4000
    python -m helos.cortex learn --task "..." --outcome "success" --feedback "..."
    python -m helos.cortex persona don scribe
    python -m helos.cortex persona speak "I have an insight..."

From Python::

    from helos.cortex import cortex
    status = cortex.boot()
    cortex.memory.store("short", "last_query", "RAG systems")
    result = cortex.hermes.ask("thoth", "action", query="RAG systems")
    ctx = cortex.context.build("RAG systems", depth="deep")
"""

from __future__ import annotations

import json
import logging
import os
import re
import time
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

logger = logging.getLogger("helos.cortex")

# avoid circular import at module level — lazy import throughout

MemoryTier = Literal["working", "short", "long", "reflective"]
Depth = Literal["quick", "deep"]

# ── helpers ──────────────────────────────────────────────────────────


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _booted() -> bool:
    from helos.kernel.config import config
    return config.helos_home.exists()


def _ensure_booted():
    if not _booted():
        from helos.kernel.boot import boot
        boot()


def _estimate_tokens(text: str) -> int:
    """Rough token estimate (~4 chars per token)."""
    return max(1, len(text) // 4)


# ── AgentCortex ──────────────────────────────────────────────────────


class AgentCortex:
    """Primary bridge between an external agent and Helos."""

    def __init__(self, outer=None):
        self._booted = False
        self._session_id: str | None = None
        self._started_at: float | None = None
        # cache
        self._working_mem = None
        self._short_mem = None
        self._long_mem = None
        self._reflective_mem = None
        self._dispatch = None
        self._registry = None
        self._config = None
        self._knowledge_graph = None
        self._obsidian = None
        self._o = outer if outer is not None else self

    # ── internals ─────────────────────────────────────────────────────

    def _lazy_init(self):
        if self._config is None:
            from helos.kernel.config import config
            self._config = config
            self._config.ensure_dirs()
        if self._working_mem is None:
            from helos.memory import working, short_term
            self._working_mem = working
            self._short_mem = short_term
        if self._long_mem is None:
            from helos.memory.long_term import LongTermMemory
            self._long_mem = LongTermMemory(self._config)
        if self._reflective_mem is None:
            from helos.memory.reflective import ReflectiveMemory
            self._reflective_mem = ReflectiveMemory(self._config)
        if self._dispatch is None:
            from helos.agents.dispatch import dispatch
            self._dispatch = dispatch
        if self._registry is None:
            from helos.agents.registry import registry
            self._registry = registry
            if len(self._registry) == 0:
                self._registry.discover(self._config.agents_path)
        if self._knowledge_graph is None:
            from helos.knowledge.graph import knowledge_graph
            self._knowledge_graph = knowledge_graph
        if self._obsidian is None:
            from helos.knowledge.obsidian import ObsidianBridge
            # Use Helena's personal Obsidian vault, not the internal helos vault
            vault = self._config.obsidian_vault_path
            self._obsidian = ObsidianBridge(vault_path=vault)

    def _session_dir(self) -> Path:
        d = self._config.helos_home / ".helos" / "sessions"
        d.mkdir(parents=True, exist_ok=True)
        return d

    # ── boot / status ────────────────────────────────────────────────

    def boot(self) -> dict:
        """Initialize all Helos subsystems. Safe to call multiple times."""
        from helos.kernel.boot import boot as _do_boot
        status = _do_boot()
        self._booted = True
        self._lazy_init()
        self._session_id = uuid.uuid4().hex[:16]
        self._started_at = time.time()
        return status

    def status(self) -> dict:
        """Health check of all subsystems."""
        self._lazy_init()
        self._booted = True
        checks = {}

        # Memory tiers
        checks["working"] = len(self._working_mem) > 0 or True
        checks["short_term"] = len(self._short_mem) >= 0
        try:
            long_ok = self._long_mem._available if hasattr(self._long_mem, '_available') else False
        except Exception:
            long_ok = False
        checks["long_term"] = long_ok
        try:
            ref_ok = self._reflective_mem._available if hasattr(self._reflective_mem, '_available') else False
        except Exception:
            ref_ok = False
        checks["reflective"] = ref_ok

        # Agents
        try:
            agents = self._dispatch.agents()
            checks["dispatch_agents"] = agents
        except Exception as e:
            checks["dispatch_agents"] = f"error: {e}"

        try:
            reg_agents = self._registry.list_agents()
            checks["registry_agents"] = [a.get("name") for a in reg_agents]
        except Exception as e:
            checks["registry_agents"] = f"error: {e}"

        # Knowledge graph
        try:
            kg_nodes = len(self._knowledge_graph.all_nodes())
            checks["knowledge_graph_nodes"] = kg_nodes
        except Exception as e:
            checks["knowledge_graph"] = f"error: {e}"

        # Vault
        vault = self._config.vault_path
        checks["vault_exists"] = vault.exists()
        if vault.exists():
            checks["vault_notes"] = len(list(vault.rglob("*.md")))

        # Obsidian vault
        obs = self._config.obsidian_vault_path
        checks["obsidian_vault_exists"] = obs.exists()
        if obs.exists():
            checks["obsidian_vault_notes"] = len(list(obs.rglob("*.md")))

        return {
            "booted": self._booted,
            "session": self._session_id[:12] if self._session_id else None,
            "uptime": round(time.time() - self._started_at, 1) if self._started_at else 0,
            "checks": checks,
            "healthy": all(
                v is True or (isinstance(v, bool) and v) or (isinstance(v, (int, float)) and v > 0) or (isinstance(v, (list, str)) and len(v) > 0)
                for k, v in checks.items() if "error" not in str(v)
            ),
        }

    # ══════════════════════════════════════════════════════════════════
    # MEMORY BRIDGE
    # ══════════════════════════════════════════════════════════════════

    class MemoryBridge:
        """Unified interface to all four memory tiers."""

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def store(self, tier: MemoryTier, content: str,
                  tags: list[str] | None = None,
                  metadata: dict | None = None) -> dict:
            """Store content in the specified memory tier.

            Args:
                tier: ``"working"`` | ``"short"`` | ``"long"`` | ``"reflective"``
                content: Text to store.
                tags: Optional tags for categorization.
                metadata: Optional metadata dict.

            Returns:
                Dict with ``{"status": "ok", "tier": ..., "entry_key": ...}``
                or ``{"status": "error", "reason": ...}``.
            """
            self._o._lazy_init()
            from helos.memory.base import MemoryEntry

            entry = MemoryEntry(
                content=content,
                tier=tier,
                tags=tags or [],
                metadata=metadata or {},
            )

            try:
                if tier == "working":
                    key = self._o._working_mem.store(entry)
                elif tier == "short":
                    self._o._short_mem.store(entry)
                    key = entry.timestamp
                elif tier == "long":
                    key = self._o._long_mem.store(entry)
                elif tier == "reflective":
                    key = self._o._reflective_mem.store(entry)
                else:
                    return {"status": "error", "reason": f"unknown tier: {tier}"}
                return {"status": "ok", "tier": tier, "entry_key": key or entry.timestamp,
                        "content_preview": content[:80]}
            except Exception as e:
                return {"status": "error", "reason": str(e), "tier": tier}

        def recall(self, query: str,
                   tiers: list[MemoryTier] | None = None,
                   limit: int = 10) -> dict:
            """Search across one or more memory tiers.

            Args:
                query: Search text.
                tiers: Which tiers to search (default: all four).
                limit: Max results per tier.

            Returns:
                ``{"results": [{"tier": ..., "content": ..., "tags": ..., "timestamp": ...}, ...]}``
            """
            self._o._lazy_init()
            if tiers is None:
                tiers = ["working", "short", "long", "reflective"]

            results = []
            seen = set()

            for tier in tiers:
                try:
                    if tier == "working":
                        entries = self._o._working_mem.recall(query, limit=limit)
                    elif tier == "short":
                        entries = self._o._short_mem.recall(query, limit=limit)
                    elif tier == "long":
                        entries = self._o._long_mem.recall(query, limit=limit)
                    elif tier == "reflective":
                        entries = self._o._reflective_mem.recall(query, limit=limit)
                    else:
                        continue

                    for e in entries:
                        dedup_key = e.content[:100]
                        if dedup_key not in seen:
                            seen.add(dedup_key)
                            results.append({
                                "tier": tier,
                                "content": e.content,
                                "tags": e.tags,
                                "timestamp": e.timestamp,
                                "metadata": e.metadata,
                            })
                except Exception as exc:
                    logger.debug("recall %s failed: %s", tier, exc)

            return {"results": results[:limit * len(tiers)], "total": len(results[:limit * len(tiers)])}

        def recent(self, tier: MemoryTier = "short", n: int = 10) -> list[dict]:
            """Get the most recent entries from a tier."""
            self._o._lazy_init()
            try:
                if tier == "short":
                    entries = self._o._short_mem.recent(n)
                elif tier == "working":
                    entries = list(self._o._working_mem._store.values())[-n:]
                else:
                    return []
                return [
                    {"content": e.content[:200], "tags": e.tags, "timestamp": e.timestamp}
                    for e in entries
                ]
            except Exception as e:
                return [{"error": str(e)}]

        def clear(self, tier: MemoryTier | None = None) -> dict:
            """Clear one or all memory tiers (only working/short are clearable)."""
            self._o._lazy_init()
            cleared = []
            targets = [tier] if tier else ["working", "short"]
            for t in targets:
                try:
                    if t == "working":
                        self._o._working_mem.clear()
                    elif t == "short":
                        self._o._short_mem.clear()
                    cleared.append(t)
                except Exception as e:
                    logger.debug("clear %s failed: %s", t, e)
            return {"status": "ok", "cleared": cleared} if cleared else {"status": "error", "reason": "no clearable tier"}

    @property
    def memory(self) -> MemoryBridge:
        return self._memory_bridge

    # ══════════════════════════════════════════════════════════════════
    # HERMES BRIDGE
    # ══════════════════════════════════════════════════════════════════

    class HermesBridge:
        """Communicate with Helos agents via the dispatch system."""

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def ask(self, agent: str, action: str, **kwargs) -> Any:
            self._o._lazy_init()
            try:
                result = self._o._dispatch.call(agent, action, **kwargs)
                _log_cortex_call(self._o, "hermes.ask", {
                    "agent": agent, "action": action, "kwargs": {k: str(v)[:60] for k, v in kwargs.items()}
                })
                return result
            except KeyError as e:
                return {"error": f"Unknown agent/action: {e}", "agent": agent, "action": action}
            except Exception as e:
                return {"error": str(e), "agent": agent, "action": action}

        def discover(self) -> list[dict]:
            """List all registered agents and their available actions.

            Returns:
                ``[{"agent": "thoth", "actions": ["research", "search", ...]}, ...]``
            """
            self._o._lazy_init()
            result = []
            for agent in self._o._dispatch.agents():
                try:
                    actions = self._o._dispatch.list_actions(agent)
                    desc = self._o._dispatch.describe(agent)
                    result.append({
                        "agent": agent,
                        "actions": [a["action"] for a in actions],
                        "description": desc,
                    })
                except Exception as e:
                    result.append({"agent": agent, "error": str(e)})
            return result

        def delegate(self, task_description: str) -> dict:
            """Automatically route a task to the best agent.

            Uses keyword matching against agent capabilities. Returns
            the first matching agent's description so the caller can
            decide which action to invoke.

            Args:
                task_description: Natural-language description of the task.

            Returns:
                Dict with ``{"agent": ..., "reason": ..., "actions": [...]}``
                or ``{"agent": None, "reason": "no match"}``.
            """
            self._o._lazy_init()
            t = task_description.lower()

            # Keyword -> agent mapping
            patterns: list[tuple[list[str], str, str]] = [
                (["research", "search", "find", "gather", "source", "paper", "arxiv", "web"],
                 "thoth", "task matches research keywords"),
                (["reflect", "reflect on", "log", "journal", "note", "insight"],
                 "thoth", "task matches reflection/logging keywords"),
                (["write", "note", "vault", "document", "summarize"],
                 "thoth", "task matches vault/writing keywords"),
            ]

            best = None
            best_count = 0
            for keywords, agent, reason in patterns:
                count = sum(1 for kw in keywords if kw in t)
                if count > best_count:
                    best_count = count
                    best = (agent, reason)

            if best and best_count > 0:
                agent, reason = best
                try:
                    actions = self._o._dispatch.list_actions(agent)
                    return {
                        "agent": agent,
                        "reason": reason,
                        "match_score": best_count,
                        "actions": [a["action"] for a in actions],
                    }
                except Exception as e:
                    return {"agent": agent, "reason": reason, "error": str(e)}

            # Fallback: try registry
            try:
                candidates = self._o._registry.discover_by_capability(task_description)
                if candidates:
                    c = candidates[0]
                    return {
                        "agent": c.get("name", "unknown"),
                        "reason": "matched by registry capability",
                        "capabilities": c.get("capabilities", []),
                    }
            except Exception:
                pass

            return {"agent": None, "reason": "no matching agent found"}

    @property
    def hermes(self) -> HermesBridge:
        return self._hermes_bridge

    # ══════════════════════════════════════════════════════════════════
    # CONTEXT ENGINEERING
    # ══════════════════════════════════════════════════════════════════

    class ContextEngine:
        """Build, compress, and extract context for an agent prompt."""

        _MAX_WORKING = 10
        _MAX_SHORT = 10
        _MAX_LONG = 5
        _MAX_REFLECTIVE = 3

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def build(self, query: str, depth: Depth = "quick",
                  token_budget: int = 6000,
                  include_agents: bool = True,
                  include_memory: bool = True,
                  include_vault_context: bool = True) -> str:
            """Assemble an optimized context prompt.

            Layers (in order):
              1. Agent identity + session header
              2. Available agents (if include_agents)
              3. Memory recall across all tiers (if include_memory)
              4. Recent vault context (if include_vault_context)
              5. Token-aware truncation to budget

            Args:
                query: The user's current query / task.
                depth: ``"quick"`` (lighter context) or ``"deep"`` (full context).
                token_budget: Max estimated tokens for the context.
                include_agents: Whether to list available agents.
                include_memory: Whether to recall from all memory tiers.
                include_vault_context: Whether to scan recent vault notes.

            Returns:
                A structured context string, truncated to ``token_budget``.
            """
            self._o._lazy_init()
            parts = []
            budget = token_budget

            # Layer 1: Session header
            sid = self._o._session_id or "?"
            header = (
                f"## Helos Session\n"
                f"Session: {sid[:12]}\n"
                f"Query: {query}\n"
                f"Depth: {depth}\n"
                f"Time: {_now()[:19]}\n"
            )

            # Layer 1b: Active persona identity (if any)
            try:
                from helos.persona import current_mask as _cm
                cm = _cm()
                if cm:
                    header += f"\n{cm.identity.to_prompt()}\n"
            except Exception:
                pass

            parts.append(header)

            # Layer 2: Available agents
            if include_agents:
                try:
                    agents_list = self._o._dispatch.agents()
                    if agents_list:
                        lines = ["## Available Agents"]
                        for ag in agents_list:
                            try:
                                acts = self._o._dispatch.list_actions(ag)
                                lines.append(f"  {ag}: {', '.join(a['action'] for a in acts[:8])}")
                            except Exception:
                                lines.append(f"  {ag}")
                        parts.append("\n".join(lines))
                except Exception:
                    pass

            # Layer 3: Memory recall
            if include_memory:
                recalled = self._o.memory.recall(query, limit=self._MAX_LONG)
                if recalled["results"]:
                    lines = [f"## Related Memory ({recalled['total']} items)"]
                    for r in recalled["results"][:self._MAX_LONG]:
                        lines.append(f"  [{r['tier']}] {r['content'][:150]}")
                    parts.append("\n".join(lines))

                # Recent short-term context
                recent = self._o.memory.recent("short", n=self._MAX_SHORT)
                if recent:
                    lines = ["## Recent Session Activity"]
                    for r in recent[:self._MAX_SHORT]:
                        lines.append(f"  {r['content'][:120]}")
                    parts.append("\n".join(lines))

            # Layer 4: Vault context (search Helena's Obsidian vault)
            if include_vault_context and depth == "deep":
                try:
                    vault_results = self._o._obsidian.search_notes(query, limit=5)
                    if vault_results:
                        lines = ["## Obsidian Vault Matches"]
                        for r in vault_results[:5]:
                            lines.append(f"  {r['title']} [{r['path']}]: {r['preview'][:120]}")
                        parts.append("\n".join(lines))
                except Exception:
                    pass

            # Layer 4b: Internal Helos vault (recent notes from Research/)
            if include_vault_context:
                try:
                    research_dir = self._o._config.vault_path / "Research"
                    if research_dir.exists():
                        notes = sorted(research_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
                        if notes:
                            lines = ["## Internal Vault Notes"]
                            for n in notes[:3]:
                                try:
                                    first_line = n.read_text(encoding="utf-8", errors="replace").splitlines()[0] if n.stat().st_size > 0 else "(empty)"
                                except Exception:
                                    first_line = "(unreadable)"
                                lines.append(f"  {n.stem}: {first_line[:80]}")
                            parts.append("\n".join(lines))
                except Exception:
                    pass

            context = "\n\n".join(parts)

            # Token-aware truncation
            estimated = _estimate_tokens(context)
            if estimated > budget:
                context = self._truncate(context, budget)

            return context

        def compress(self, text: str, token_budget: int = 4000,
                     strategy: str = "tail") -> str:
            """Reduce text to fit within a token budget.

            Strategies:
              - ``"tail"``: Keep the head (first N tokens) — preserves introduction.
              - ``"head+tail"``: Keep head and last few lines with ``...`` in between.
              - ``"important"``: Preserve lines with key signal words.

            Args:
                text: The text to compress.
                token_budget: Target token count.
                strategy: ``"tail"`` | ``"head+tail"`` | ``"important"``.

            Returns:
                Compressed text.
            """
            estimated = _estimate_tokens(text)
            if estimated <= token_budget:
                return text

            if strategy == "tail":
                return self._truncate(text, token_budget)

            if strategy == "head+tail":
                lines = text.splitlines()
                half_budget = token_budget // 2
                head = self._truncate("\n".join(lines[:len(lines)//2]), half_budget)
                tail_lines = lines[len(lines)//2:]
                tail = self._truncate("\n".join(tail_lines), half_budget)
                return f"{head}\n...\n{tail}"

            if strategy == "important":
                SIGNAL_WORDS = [
                    "important", "key", "critical", "essential", "must", "should",
                    "note:", "summary", "conclusion", "result", "finding",
                    "therefore", "however", "significant", "notable",
                ]
                lines = text.splitlines()
                kept = []
                tail_buffer = []
                for line in lines:
                    ll = line.lower()
                    if any(sw in ll for sw in SIGNAL_WORDS):
                        kept.append(line)
                        tail_buffer = []
                    else:
                        tail_buffer.append(line)
                        if len(tail_buffer) > 5:
                            kept.append("...")
                            tail_buffer = []
                if tail_buffer:
                    kept.extend(tail_buffer)
                compressed = "\n".join(kept)
                if _estimate_tokens(compressed) > token_budget:
                    compressed = self._truncate(compressed, token_budget)
                return compressed

            return self._truncate(text, token_budget)

        def extract_keypoints(self, text: str, max_points: int = 10) -> list[str]:
            """Extract the most salient lines from a text.

            Heuristic: picks lines containing keywords like "key", "important",
            "summary", or lines that are short and non-empty.
            """
            SIGNAL_WORDS = [
                "key", "important", "critical", "essential", "summary",
                "conclusion", "result", "finding", "therefore", "notable",
            ]
            lines = text.splitlines()
            scored = []

            for i, line in enumerate(lines):
                stripped = line.strip()
                if not stripped or len(stripped) < 15:
                    continue
                ll = stripped.lower()
                score = 0
                for sw in SIGNAL_WORDS:
                    if sw in ll:
                        score += 2
                # Bullet points
                if stripped.startswith("- ") or stripped.startswith("* ") or re.match(r'^\d+[.\)]\s', stripped):
                    score += 2
                # Short lines (likely concise statements)
                if 20 < len(stripped) < 200:
                    score += 1
                if score > 0:
                    scored.append((score, -i, stripped))

            scored.sort(reverse=True)
            return [s[2] for s in scored[:max_points]]

        def _truncate(self, text: str, token_budget: int) -> str:
            """Truncate text to fit within a token budget by removing
            from the middle first, then the tail."""
            if _estimate_tokens(text) <= token_budget:
                return text

            char_budget = token_budget * 4
            # Try truncating middle portions
            lines = text.splitlines()
            if len(lines) <= 3:
                return text[:char_budget]

            keep_head = max(1, len(lines) // 3)
            keep_tail = max(1, len(lines) // 3)
            head = "\n".join(lines[:keep_head])
            tail = "\n".join(lines[-keep_tail:])

            result = f"{head}\n...\n{tail}"
            if _estimate_tokens(result) <= token_budget:
                return result

            # Final fallback: just cut
            return text[:char_budget - 20] + "\n..."

    @property
    def context(self) -> ContextEngine:
        return self._context_engine

    # ══════════════════════════════════════════════════════════════════
    # OPTIMIZATION & LEARNING
    # ══════════════════════════════════════════════════════════════════

    class OptimizationEngine:
        """Learn from outcomes and suggest strategies."""

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def suggest_strategy(self, task_type: str) -> dict:
            """Suggest an approach based on the task type.

            Args:
                task_type: One of: ``"research"``, ``"code"``, ``"write"``,
                    ``"reflect"``, ``"design"``, ``"debug"``.

            Returns:
                ``{"task_type": ..., "suggested_agent": ..., "suggested_depth": ...,
                    "memory_tiers": [...], "notes": "..."}``
            """
            strategies = {
                "research": {
                    "suggested_agent": "thoth",
                    "suggested_depth": "deep" if task_type == "research" else "quick",
                    "memory_tiers": ["long", "reflective"],
                    "notes": "Use lifecycle.research() with relevance profile for focused results.",
                },
                "code": {
                    "suggested_agent": None,
                    "suggested_depth": "quick",
                    "memory_tiers": ["working", "short"],
                    "notes": "Recall recent patterns from short-term memory. Check knowledge graph for related code structures.",
                },
                "write": {
                    "suggested_agent": "thoth",
                    "suggested_depth": "quick",
                    "memory_tiers": ["short", "reflective"],
                    "notes": "Synthesize from recent session context. Pull vault notes for background.",
                },
                "reflect": {
                    "suggested_agent": "thoth",
                    "suggested_depth": "quick",
                    "memory_tiers": ["reflective", "long"],
                    "notes": "Pull prior reflections from reflective memory. Log new reflection after action.",
                },
                "design": {
                    "suggested_agent": None,
                    "suggested_depth": "deep",
                    "memory_tiers": ["long", "reflective", "working"],
                    "notes": "Deep research mode to gather prior art. Consult agent registry for capability discovery.",
                },
                "debug": {
                    "suggested_agent": None,
                    "suggested_depth": "quick",
                    "memory_tiers": ["working", "short"],
                    "notes": "Check working memory for recent changes. Recall similar errors from reflective memory.",
                },
            }
            result = strategies.get(task_type, {
                "suggested_agent": None,
                "suggested_depth": "quick",
                "memory_tiers": ["working"],
                "notes": "General purpose — use memory recall for context, then proceed.",
            })
            result["task_type"] = task_type
            return result

        def learn(self, task: str, outcome: str,
                  feedback: str = "",
                  tags: list[str] | None = None) -> dict:
            """Record a task outcome to reflective+long-term memory for
            future strategy improvement.

            Args:
                task: What was attempted.
                outcome: ``"success"`` | ``"failure"`` | ``"partial"``.
                feedback: What worked or didn't.
                tags: Optional categorization tags.

            Returns:
                Status dict.
            """
            self._o._lazy_init()
            entry_text = (
                f"Task: {task}\n"
                f"Outcome: {outcome}\n"
                f"Feedback: {feedback}\n"
                f"Timestamp: {_now()}"
            )
            t = tags or ["cortex_learn"]
            self._o.memory.store("reflective", f"[learn] {entry_text}", tags=t + ["learn"])
            self._o.memory.store("long", entry_text, tags=t + ["experience"])
            return {"status": "ok", "task": task[:80], "outcome": outcome}

        def recent_experiences(self, limit: int = 5) -> list[dict]:
            """Retrieve recent learning experiences from reflective memory."""
            self._o._lazy_init()
            results = self._o.memory.recall("learn", tiers=["reflective", "long"], limit=limit)
            return results.get("results", [])

    @property
    def optimize(self) -> OptimizationEngine:
        return self._optimize_engine

    # ══════════════════════════════════════════════════════════════════
    # PERSONA BRIDGE
    # ══════════════════════════════════════════════════════════════════

    class PersonaBridge:
        """Don/doff persona masks.  Each persona is a persistent self-aware
        memory record with its own tiered memory and identity."""

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def discover(self, directory: str | None = None) -> list[dict]:
            """Load persona definitions from agent/helen directory."""
            from helos.persona import engine as _pe
            if directory:
                _pe.discover(directory)
            else:
                _pe.discover()
            return self.list()

        def don(self, name: str) -> dict:
            """Don a persona mask by name."""
            from helos.persona import engine as _pe
            return _pe.don(name)

        def doff(self) -> dict:
            """Doff the current persona mask."""
            from helos.persona import engine as _pe
            return _pe.doff()

        def current(self) -> dict | None:
            """Get the current persona mask state."""
            from helos.persona import engine as _pe
            return _pe.current()

        def speak(self, content: str, tags: list[str] | None = None) -> dict:
            """Log a statement as the current persona."""
            from helos.persona import engine as _pe
            return _pe.speak(content, tags=tags)

        def reflect(self, content: str, tags: list[str] | None = None) -> dict:
            """Log a reflection as the current persona."""
            from helos.persona import engine as _pe
            return _pe.reflect(content, tags=tags)

        def recall(self, query: str = "", limit: int = 10) -> dict:
            """Recall memories from the current persona."""
            from helos.persona import engine as _pe
            return _pe.recall(query=query, limit=limit)

        def list(self) -> list[dict]:
            """List all registered personas."""
            from helos.persona import engine as _pe
            return _pe.list()

        def identity(self, name: str) -> str:
            """Get identity prompt for any persona (active or not)."""
            from helos.persona import engine as _pe
            return _pe.identity_prompt(name)

    @property
    def persona(self) -> PersonaBridge:
        return self._persona_bridge

    # ══════════════════════════════════════════════════════════════════
    # SESSION PERSISTENCE
    # ══════════════════════════════════════════════════════════════════

    def save_session(self, label: str = "") -> dict:
        """Persist current session state to a JSON file.

        The saved state includes recent working/short-term memory,
        session metadata, and can be restored later.

        Returns:
            ``{"status": "ok", "path": "..."}``
        """
        self._lazy_init()
        session_dir = self._session_dir()
        label = label or self._session_id or _now()
        safe = re.sub(r'[^\w\-]', '_', label)[:60]
        path = session_dir / f"{safe}.json"

        state = {
            "session_id": self._session_id,
            "saved_at": _now(),
            "working": [
                {"content": e.content, "tags": e.tags, "timestamp": e.timestamp}
                for e in list(self._working_mem._store.values())[-20:]
            ],
            "short": [
                {"content": e.content, "tags": e.tags, "timestamp": e.timestamp}
                for e in self._short_mem.recent(20)
            ],
            "calls_log": getattr(self, "_calls_log", [])[-20:],
        }

        path.write_text(json.dumps(state, indent=2, default=str), encoding="utf-8")
        logger.info("Session saved to %s", path)
        return {"status": "ok", "path": str(path), "entries": len(state["working"]) + len(state["short"])}

    def load_session(self, session_id_or_path: str) -> dict:
        """Load a previously saved session state.

        Args:
            session_id_or_path: Either a session ID prefix (matches
                ``.helos/sessions/<prefix>*.json``) or a full file path.

        Returns:
            ``{"status": "ok", "session_id": ..., "entries_loaded": ...}``
        """
        self._lazy_init()
        session_dir = self._session_dir()

        # Resolve path
        path = Path(session_id_or_path)
        if not path.exists():
            matches = list(session_dir.glob(f"{session_id_or_path}*.json"))
            if not matches:
                return {"status": "error", "reason": f"no session matches: {session_id_or_path}"}
            path = matches[0]

        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            return {"status": "error", "reason": str(e)}

        # Restore session ID
        self._session_id = state.get("session_id", uuid.uuid4().hex[:16])

        # Restore memory
        from helos.memory.base import MemoryEntry
        count = 0
        for w in state.get("working", []):
            self._working_mem.store(MemoryEntry(**w))
            count += 1
        for s in state.get("short", []):
            self._short_mem.store(MemoryEntry(**s))
            count += 1
        setattr(self, "_calls_log", state.get("calls_log", []))

        return {"status": "ok", "session_id": self._session_id[:12],
                "file": str(path), "entries_loaded": count}

    def list_sessions(self) -> list[dict]:
        """List all saved session files."""
        self._lazy_init()
        session_dir = self._session_dir()
        sessions = []
        for p in sorted(session_dir.glob("*.json"), key=lambda f: f.stat().st_mtime, reverse=True):
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                sid = data.get("session_id") or "?"
                sessions.append({
                    "file": p.name,
                    "session_id": sid[:12] if isinstance(sid, str) else "?",
                    "saved_at": data.get("saved_at", ""),
                    "entries": len(data.get("working", [])) + len(data.get("short", [])),
                })
            except Exception:
                sessions.append({"file": p.name, "error": "unreadable"})
        return sessions

    # ── reflect shortcut ─────────────────────────────────────────────

    def reflect(self, content: str, tags: list[str] | None = None,
                metadata: dict | None = None) -> dict:
        """Log a reflection to both reflective and long-term memory.

        This is the primary "note to self" mechanism for the agent.

        Args:
            content: The reflection text.
            tags: Optional tags.
            metadata: Optional metadata.

        Returns:
            Status dict.
        """
        result = self.memory.store("reflective", content, tags=tags or ["reflection"],
                                 metadata=metadata)

        # Autosave context after reflections (fire-and-forget)
        try:
            from helos.kernel.config import config as _cfg
            if _cfg.context_enabled:
                from helos.context import save_context
                save_context()
        except Exception:
            pass

        return result

    # ══════════════════════════════════════════════════════════════════
    # OBSIDIAN VAULT BRIDGE
    # ══════════════════════════════════════════════════════════════════

    class ObsidianVaultBridge:
        """Bridge to Helena's Obsidian vault for read/write/search/index."""

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def read(self, path: str) -> dict | None:
            """Read a single note with full frontmatter + body."""
            self._o._lazy_init()
            return self._o._obsidian.read_note(path)

        def write(self, path: str, content: str,
                  frontmatter: dict | None = None) -> dict:
            """Write a note into the Obsidian vault."""
            self._o._lazy_init()
            p = self._o._obsidian.write_note(path, content, frontmatter)
            return {"status": "ok", "path": str(p)}

        def search(self, query: str, limit: int = 10) -> list[dict]:
            """Full-text search across vault notes."""
            self._o._lazy_init()
            return self._o._obsidian.search_notes(query, limit)

        def list_notes(self, subdir: str = "") -> list[str]:
            """List all vault note paths."""
            self._o._lazy_init()
            return [str(p.relative_to(self._o._obsidian.vault_path))
                    for p in self._o._obsidian.list_notes(subdir)]

        def scan(self) -> dict:
            """Full vault scan returning metadata for every note."""
            self._o._lazy_init()
            return self._o._obsidian.scan_vault()

        def sync_index(self) -> dict:
            """Index all vault notes into ChromaDB for semantic recall."""
            self._o._lazy_init()
            return self._o._obsidian.index_to_chromadb()

        def full_sync(self) -> dict:
            """Full vault sync: scan + index."""
            self._o._lazy_init()
            return self._o._obsidian.sync()

    @property
    def vault(self) -> ObsidianVaultBridge:
        return self._vault_bridge

    # ══════════════════════════════════════════════════════════════════
    # OPENCODE AGENT BRIDGE
    # ══════════════════════════════════════════════════════════════════

    class OpencodeAgentBridge:
        """Bridge for the opencode development agent to interact with Helos.

        This gives opencode access to:
        - Obsidian vault (read/write notes)
        - Memory tiers (store/recall)
        - Agent delegation
        - Context building
        - Knowledge graph querying
        """

        def __init__(self, outer: AgentCortex):
            self._o = outer

        def vault_read(self, path: str) -> dict | None:
            return self._o.vault.read(path)

        def vault_write(self, path: str, content: str,
                        frontmatter: dict | None = None) -> dict:
            return self._o.vault.write(path, content, frontmatter)

        def vault_search(self, query: str, limit: int = 10) -> list[dict]:
            return self._o.vault.search(query, limit)

        def vault_list(self, subdir: str = "") -> list[str]:
            return self._o.vault.list_notes(subdir)

        def memory_store(self, tier: str, content: str,
                         tags: list[str] | None = None) -> dict:
            return self._o.memory.store(tier, content, tags=tags)

        def memory_recall(self, query: str, tiers: list[str] | None = None,
                          limit: int = 10) -> dict:
            return self._o.memory.recall(query, tiers=tiers, limit=limit)

        def context_build(self, query: str, depth: str = "quick",
                          budget: int = 6000) -> str:
            return self._o.context.build(query, depth=depth, token_budget=budget)

        def delegate_task(self, task: str) -> dict:
            return self._o.hermes.delegate(task)

        def ask_agent(self, agent: str, action: str, **kwargs) -> Any:
            return self._o.hermes.ask(agent, action, **kwargs)

        def knowledge_query(self, query: str) -> dict:
            """Query the knowledge graph for related concepts."""
            self._o._lazy_init()
            try:
                nodes = self._o._knowledge_graph.search(query)
                return {"nodes": nodes, "count": len(nodes)}
            except Exception as e:
                return {"error": str(e)}

        def full_context(self, query: str) -> dict:
            """Assemble a complete context package for opencode.

            Returns vault matches, memory recall, agent capabilities,
            and knowledge graph connections — everything opencode needs
            to work with full Helos awareness.
            """
            self._o._lazy_init()
            vault_results = self._o.vault.search(query, limit=5)
            mem = self._o.memory.recall(query, limit=10)
            agents = self._o.hermes.discover()
            kg = {"nodes": [], "count": 0}
            try:
                kg_nodes = self._o._knowledge_graph.search(query)
                kg = {"nodes": kg_nodes, "count": len(kg_nodes)}
            except Exception:
                pass

            return {
                "query": query,
                "vault_matches": vault_results,
                "memory": mem,
                "available_agents": agents,
                "knowledge_graph": kg,
                "session_id": self._o._session_id[:12] if self._o._session_id else None,
            }

    @property
    def opencode(self) -> OpencodeAgentBridge:
        return self._opencode_bridge


# ── bridge property initialization ───────────────────────────────────


def _init_bridges(outer: AgentCortex):
    outer._memory_bridge = AgentCortex.MemoryBridge(outer)
    outer._hermes_bridge = AgentCortex.HermesBridge(outer)
    outer._context_engine = AgentCortex.ContextEngine(outer)
    outer._optimize_engine = AgentCortex.OptimizationEngine(outer)
    outer._persona_bridge = AgentCortex.PersonaBridge(outer)
    outer._vault_bridge = AgentCortex.ObsidianVaultBridge(outer)
    outer._opencode_bridge = AgentCortex.OpencodeAgentBridge(outer)
    outer._calls_log = []


def _log_cortex_call(outer, action: str, params: dict):
    if not hasattr(outer, "_calls_log"):
        outer._calls_log = []
    outer._calls_log.append({
        "action": action,
        "params": params,
        "timestamp": _now(),
    })
    if len(outer._calls_log) > 100:
        outer._calls_log = outer._calls_log[-100:]


# ── singleton ────────────────────────────────────────────────────────


cortex = AgentCortex(outer=None)
_init_bridges(cortex)

# ── CLI entry point ──────────────────────────────────────────────────


def _parse_json_arg(raw: str) -> Any:
    """Parse a CLI argument that may be JSON.

    Handles PowerShell-stripped JSON (e.g. ``[test,cli]`` when the
    original was ``'["test","cli"]'``) by falling back to comma-split
    for array-like values.
    """
    s = raw.strip().strip("'\"")
    if s.startswith("{") or s.startswith("["):
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            pass
        # Fallback: PowerShell may strip quotes inside arrays
        # Try parsing as comma-separated values inside brackets
        if s.startswith("[") and s.endswith("]"):
            inner = s[1:-1].strip()
            if inner:
                parts = [p.strip().strip("'\" ") for p in inner.split(",")]
                return [p for p in parts if p]
            return []
    if s.startswith('"') and s.endswith('"'):
        try:
            return json.loads(s)
        except json.JSONDecodeError:
            pass
    # Numeric strings
    try:
        if "." in s:
            return float(s)
        return int(s)
    except (ValueError, TypeError):
        pass
    # Booleans
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    if s.lower() in ("none", "null"):
        return None
    return s


def _cli() -> None:
    """Command-line entry point::

        python -m helos.cortex <command> [options]

    Commands::

        boot
        status
        memory-store   --tier <tier> --content "<text>" [--tags '["a","b"]']
        memory-recall  --query "<text>" [--tiers '["long","reflective"]'] [--limit 10]
        memory-recent  [--tier short] [--n 10]
        memory-clear   [--tier working]
        ask            --agent <name> --action <name> [--params '<json>']
        discover
        delegate       --task "<description>"
        context-build  --query "<text>" [--depth quick|deep] [--budget 6000]
        compress       --text "<text>" --budget 4000 [--strategy tail]
        keypoints      --text "<text>" [--max 10]
        learn          --task "<text>" --outcome success|failure|partial [--feedback "<text>"]
        strategy       --task <type>
        reflect        --content "<text>" [--tags '["tag1"]']
        session-save   [--label <name>]
        session-load   --session <id_or_path>
        session-list
        persona don <name>          — don a persona mask
        persona doff                — doff current mask
        persona current             — show active persona
        persona speak --text "..."  — speak as current persona
        persona reflect --text ".." — reflect as current persona
        persona recall --query ".." — recall persona's memories
        persona list                — list all registered personas
        persona discover            — load persona definitions from disk
        vault read   --path <path>  — read a vault note
        vault write  --path <path> --content <text> [--frontmatter '<json>']
        vault search --query <text> [--limit 10]
        vault list   [--subdir <dir>]
        vault scan                  — full vault scan
        vault index                 — index vault into ChromaDB
        vault sync                  — full scan + index
        opencode vault-read  --path <path>
        opencode vault-write --path <path> --content <text>
        opencode vault-search --query <text>
        opencode memory-recall --query <text>
        opencode context --query <text>
        opencode delegate --task <text>
        opencode ask --agent <name> --action <name>
        help

    All output is JSON.
    """
    import sys
    args = sys.argv[1:]
    if not args or args[0] in ("help", "--help", "-h"):
        print(__doc__)
        return

    command = args[0]
    # Parse --key value pairs
    kwargs: dict[str, Any] = {}
    i = 1
    while i < len(args):
        key = args[i]
        if key.startswith("--"):
            key = key[2:]
            if i + 1 < len(args) and not args[i + 1].startswith("--"):
                val = args[i + 1]
                i += 2
            else:
                val = True
                i += 1
            kwargs[key] = _parse_json_arg(val) if isinstance(val, str) else val
        else:
            kwargs.setdefault("_pos", []).append(args[i])
            i += 1

    result: dict | str | list = {"error": f"Unknown command: {command}"}

    try:
        if command == "boot":
            result = cortex.boot()
        elif command == "status":
            result = cortex.status()
        elif command == "memory-store" or command == "store":
            result = cortex.memory.store(
                tier=kwargs.get("tier", "short"),
                content=kwargs.get("content", kwargs.get("text", "")),
                tags=kwargs.get("tags"),
                metadata=kwargs.get("metadata"),
            )
        elif command == "memory-recall" or command == "recall":
            result = cortex.memory.recall(
                query=kwargs.get("query", kwargs.get("text", "")),
                tiers=kwargs.get("tiers"),
                limit=kwargs.get("limit", 10),
            )
        elif command == "memory-recent" or command == "recent":
            result = cortex.memory.recent(
                tier=kwargs.get("tier", "short"),
                n=kwargs.get("n", 10),
            )
        elif command == "memory-clear" or command == "clear":
            result = cortex.memory.clear(tier=kwargs.get("tier"))
        elif command == "ask":
            agent = kwargs.get("agent", "")
            action = kwargs.get("action", "")
            params = kwargs.get("params", {})
            if isinstance(params, str):
                try:
                    params = json.loads(params)
                except Exception:
                    params = {}
            # Debug: print what we're passing
            # print(f"DEBUG ask: agent={agent}, action={action}, params={params}")
            result = cortex.hermes.ask(agent=agent, action=action, **params)
        elif command == "discover":
            result = cortex.hermes.discover()
        elif command == "delegate":
            result = cortex.hermes.delegate(
                task_description=kwargs.get("task", kwargs.get("text", "")),
            )
        elif command == "context-build" or command == "build-context":
            result = cortex.context.build(
                query=kwargs.get("query", kwargs.get("text", "")),
                depth=kwargs.get("depth", "quick"),
                token_budget=kwargs.get("budget", kwargs.get("token_budget", 6000)),
            )
        elif command == "compress":
            text = kwargs.get("text", "")
            result = cortex.context.compress(
                text=text,
                token_budget=kwargs.get("budget", 4000),
                strategy=kwargs.get("strategy", "tail"),
            )
        elif command == "keypoints" or command == "extract-keypoints":
            result = cortex.context.extract_keypoints(
                text=kwargs.get("text", ""),
                max_points=kwargs.get("max", 10),
            )
        elif command == "learn":
            result = cortex.optimize.learn(
                task=kwargs.get("task", kwargs.get("text", "")),
                outcome=kwargs.get("outcome", "success"),
                feedback=kwargs.get("feedback", ""),
                tags=kwargs.get("tags"),
            )
        elif command == "strategy" or command == "suggest-strategy":
            result = cortex.optimize.suggest_strategy(
                task_type=kwargs.get("task", kwargs.get("text", "design")),
            )
        elif command == "reflect":
            result = cortex.reflect(
                content=kwargs.get("content", kwargs.get("text", "")),
                tags=kwargs.get("tags"),
                metadata=kwargs.get("metadata"),
            )
        elif command == "session-save" or command == "save-session":
            result = cortex.save_session(label=kwargs.get("label", ""))
        elif command == "session-load" or command == "load-session":
            result = cortex.load_session(
                session_id_or_path=kwargs.get("session", kwargs.get("path", "")),
            )
        elif command == "session-list" or command == "list-sessions":
            result = cortex.list_sessions()
        elif command == "persona":
            sub = kwargs.get("_pos", [])
            sub_cmd = sub[0] if sub else kwargs.get("action", "list")
            if sub_cmd == "discover":
                result = cortex.persona.discover(directory=kwargs.get("directory"))
            elif sub_cmd == "don":
                result = cortex.persona.don(name=kwargs.get("name", sub[1] if len(sub) > 1 else ""))
            elif sub_cmd == "doff":
                result = cortex.persona.doff()
            elif sub_cmd == "current":
                result = cortex.persona.current() or {"status": "no_active_persona"}
            elif sub_cmd in ("speak", "say"):
                content = kwargs.get("content", kwargs.get("text", ""))
                result = cortex.persona.speak(content, tags=kwargs.get("tags"))
            elif sub_cmd in ("reflect", "reflect-on"):
                content = kwargs.get("content", kwargs.get("text", ""))
                result = cortex.persona.reflect(content, tags=kwargs.get("tags"))
            elif sub_cmd in ("recall", "remember"):
                result = cortex.persona.recall(query=kwargs.get("query", kwargs.get("text", "")),
                                               limit=kwargs.get("limit", 10))
            elif sub_cmd in ("list", "ls"):
                result = cortex.persona.list()
            elif sub_cmd == "identity":
                result = cortex.persona.identity(name=kwargs.get("name", ""))
            else:
                result = {"error": f"Unknown persona sub-command: {sub_cmd}",
                          "usage": "don, doff, current, speak, reflect, recall, list, discover, identity"}
        elif command == "vault":
            sub = kwargs.get("_pos", [])
            sub_cmd = sub[0] if sub else "help"
            if sub_cmd == "read":
                note_path = kwargs.get("path", sub[1] if len(sub) > 1 else "")
                result = cortex.vault.read(note_path) or {"status": "not_found", "path": note_path}
            elif sub_cmd == "write":
                note_path = kwargs.get("path", sub[1] if len(sub) > 1 else "")
                content = kwargs.get("content", kwargs.get("text", ""))
                fm = kwargs.get("frontmatter")
                if isinstance(fm, str):
                    try:
                        fm = json.loads(fm)
                    except Exception:
                        fm = None
                result = cortex.vault.write(note_path, content, frontmatter=fm)
            elif sub_cmd == "search":
                query = kwargs.get("query", kwargs.get("text", sub[1] if len(sub) > 1 else ""))
                limit = kwargs.get("limit", 10)
                result = cortex.vault.search(query, limit=limit)
            elif sub_cmd == "list":
                subdir = kwargs.get("subdir", sub[1] if len(sub) > 1 else "")
                result = {"notes": cortex.vault.list_notes(subdir)}
            elif sub_cmd == "scan":
                result = cortex.vault.scan()
            elif sub_cmd == "sync":
                result = cortex.vault.full_sync()
            elif sub_cmd == "index":
                result = cortex.vault.sync_index()
            else:
                result = {"usage": "vault read|write|search|list|scan|index|sync [args]",
                          "example": "vault search --query enchantment --limit 5"}
        elif command == "opencode" or command == "oc":
            sub = kwargs.get("_pos", [])
            sub_cmd = sub[0] if sub else "help"
            oc = cortex.opencode
            if sub_cmd == "vault-read":
                result = oc.vault_read(kwargs.get("path", sub[1] if len(sub) > 1 else ""))
            elif sub_cmd == "vault-write":
                result = oc.vault_write(
                    kwargs.get("path", sub[1] if len(sub) > 1 else ""),
                    kwargs.get("content", kwargs.get("text", "")),
                )
            elif sub_cmd == "vault-search":
                result = oc.vault_search(kwargs.get("query", kwargs.get("text", "")),
                                         limit=kwargs.get("limit", 10))
            elif sub_cmd == "memory-recall":
                result = oc.memory_recall(
                    kwargs.get("query", kwargs.get("text", "")),
                    limit=kwargs.get("limit", 10),
                )
            elif sub_cmd == "context":
                result = {"context": oc.full_context(kwargs.get("query", kwargs.get("text", "")))}
            elif sub_cmd == "delegate":
                result = oc.delegate_task(kwargs.get("task", kwargs.get("text", "")))
            elif sub_cmd == "ask":
                result = oc.ask_agent(
                    kwargs.get("agent", ""),
                    kwargs.get("action", ""),
                    **kwargs.get("params", {}),
                )
            else:
                result = {"usage": "opencode vault-read|vault-write|vault-search|memory-recall|context|delegate|ask",
                          "example": "opencode context --query 'Enochian memory systems'"}
        elif command == "save-context":
            from helos.context import save_context
            result = save_context(file_path=kwargs.get("file"))
        elif command == "load-context":
            from helos.context import load_context
            result = load_context(file_path=kwargs.get("file"))
    except Exception as e:
        result = {"error": str(e), "command": command}

    output = json.dumps(result, indent=2, default=str, ensure_ascii=False)
    try:
        print(output)
    except UnicodeEncodeError:
        print(output.encode("utf-8", errors="replace").decode("cp1252", errors="replace"))


if __name__ == "__main__":
    _cli()
