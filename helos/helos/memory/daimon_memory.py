"""
Daimon Memory Integration — Bridges Daimon Soul with MemoryModule.

Connects the three-component Daimon anatomy (Spirit/Soul/Body) to the
Memory Module for persistent session continuity.

Each Daimon gets:
    - Soul state (dialogue, opinions, growth, connections) persisted to disk
    - Session history (last N sessions) for continuity
    - Graphiti episodes for cross-session knowledge
    - Automatic save on deactivate, restore on activate

Usage:
    from helos.memory import DaimonMemoryIntegration, get_memoryModule

    mem = get_memoryModule()
    daimon_mem = DaimonMemoryIntegration(mem)

    # When Daimon initializes
    await daimon_mem.on_daimon_init(daimon)

    # When Daimon handles an event
    await daimon_mem.on_daimon_handle(daimon, event_type, result)

    # When Daimon deactivates (save state)
    await daimon_mem.on_daimon_deactivate(daimon)

    # When Daimon activates (restore state)
    await daimon_mem.on_daimon_activate(daimon)
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger("helos.memory.daimon")


class DaimonMemoryIntegration:
    """
    Connects a Daimon's Soul to the MemoryModule for persistence.

    The Soul state is serialized as:
    {
        "traits": [...],
        "voice": "...",
        "dialogue": [{timestamp, type, content}],
        "opinionMaps": {topic: {stance, confidence, lastUpdated}},
        "growthPathways": {skill: {level, progress, milestonesReached}},
        "connections": {daimonName: {strength, type}},
        "selfPerception": {duties, offices, skillInventory, responsibilities},
        "session_count": N,
        "total_events_handled": N,
    }
    """

    def __init__(self, memory_module=None):
        self.mem = memory_module
        self._session_data: dict[str, dict] = {}  # daimon_name → session buffer

    def _soul_to_state(self, soul: Any) -> dict:
        """Serialize a DaimonSoul to a persistable dict."""
        return {
            "traits": list(getattr(soul, "traits", [])),
            "voice": getattr(soul, "voice", ""),
            "dialogue": list(getattr(soul, "dialogue", [])),
            "opinionMaps": dict(getattr(soul, "opinionMaps", {})),
            "growthPathways": {
                k: dict(v) for k, v in getattr(soul, "growthPathways", {}).items()
            },
            "connections": {
                k: dict(v) for k, v in getattr(soul, "connections", {}).items()
            },
            "selfPerception": dict(getattr(soul, "selfPerception", {})),
            "_version": "1.0",
        }

    def _state_to_soul_updates(self, state: dict) -> dict:
        """Convert persisted state back to Soul update instructions."""
        return {
            "traits": state.get("traits", []),
            "voice": state.get("voice", ""),
            "dialogue": state.get("dialogue", []),
            "opinionMaps": state.get("opinionMaps", {}),
            "growthPathways": state.get("growthPathways", {}),
            "connections": state.get("connections", {}),
            "selfPerception": state.get("selfPerception", {}),
        }

    async def on_daimon_init(self, daimon: Any) -> None:
        """
        Called when a Daimon is initialized.
        Restores previous Soul state if available.
        """
        name = daimon.name

        # Try to restore previous state
        state = await self.mem.daimon_souls.restore(name)
        if state:
            updates = self._state_to_soul_updates(state)
            # Restore dialogue (last 50 entries to avoid flooding)
            daimon.soul.dialogue = updates.get("dialogue", [])[-50:]
            # Restore opinions
            daimon.soul.opinionMaps = updates.get("opinionMaps", {})
            # Restore growth pathways
            daimon.soul.growthPathways = updates.get("growthPathways", {})
            # Restore connections
            daimon.soul.connections = updates.get("connections", {})
            # Restore self-perception
            daimon.soul.selfPerception = updates.get("selfPerception", {})
            # Don't overwrite traits/voice — those are Spirit-defined

            daimon.soul.reflect(
                "reflection",
                f"{name} initialized with restored soul state. "
                f"{len(daimon.soul.dialogue)} dialogue entries restored."
            )
            logger.info(f"Daimon [{name}] soul restored on init")
        else:
            daimon.soul.reflect("reflection", f"{name} initialized with fresh soul.")
            logger.info(f"Daimon [{name}] fresh start — no previous soul state")

        # Initialize session buffer
        self._session_data[name] = {
            "started_at": datetime.now(timezone.utc).isoformat(),
            "events_handled": 0,
            "errors": 0,
            "reflections": [],
        }

    async def on_daimon_handle(self, daimon: Any, event_type: str, result: Any) -> None:
        """
        Called after a Daimon handles an event.
        Buffers session data and stores significant results in Graphiti.
        """
        name = daimon.name
        session = self._session_data.get(name, {})
        session["events_handled"] = session.get("events_handled", 0) + 1

        # Store significant results in Graphiti (limit: 1 per 10 events to avoid flooding)
        if session["events_handled"] % 10 == 0:
            try:
                content = (
                    f"Session progress for [{name}] after {session['events_handled']} events. "
                    f"Last event: {event_type}. Result summary: {str(result)[:200]}"
                )
                await self.mem.store(
                    content=content,
                    tier="short",
                    source=f"daimon_session:{name}",
                    tags=["session", "progress"],
                )
            except Exception:
                pass

    async def on_daimon_deactivate(self, daimon: Any) -> None:
        """
        Called when a Daimon is deactivated.
        Persists full Soul state to disk.
        """
        name = daimon.name
        session = self._session_data.get(name, {})

        # Update session stats
        session["ended_at"] = datetime.now(timezone.utc).isoformat()
        stats = daimon.body.stats if hasattr(daimon.body, "stats") else {}
        session["total_events_handled"] = stats.get("eventsHandled", 0)
        session["total_errors"] = stats.get("eventsFailed", 0)

        # Persist Soul state
        soul_state = self._soul_to_state(daimon.soul)
        soul_state["session_count"] = soul_state.get("session_count", 0) + 1
        soul_state["last_session"] = session

        try:
            path = await self.mem.persist_daimon_soul(name, soul_state)
            daimon.soul.reflect(
                "reflection",
                f"{name} deactivated. Soul persisted to {path.name}. "
                f"Total events this session: {session.get('events_handled', 0)}."
            )
        except Exception as e:
            logger.error(f"Failed to persist [{name}] soul: {e}")

        # Save session snapshot
        try:
            await self.mem.save_daimon_session(name, session)
        except Exception:
            pass

        # Cleanup buffer
        self._session_data.pop(name, None)
        logger.info(f"Daimon [{name}] deactivated, soul persisted")

    async def on_daimon_activate(self, daimon: Any) -> None:
        """
        Called when a Daimon is activated.
        Soul state is already restored by on_daimon_init (called before activate).
        This method handles any post-restore setup.
        """
        name = daimon.name

        # Get last session for continuity context
        last_session = await self.mem.get_last_daimon_session(name)
        if last_session:
            events = last_session.get("total_events_handled", 0)
            daimon.soul.reflect(
                "reflection",
                f"{name} activated. Previous session handled {events} events. "
                f"Ready to resume duties."
            )
        else:
            daimon.soul.reflect("reflection", f"{name} activated. No previous session found.")

        # Initialize new session buffer
        self._session_data[name] = {
            "started_at": datetime.now(timezone.utc).isoformat(),
            "events_handled": 0,
            "errors": 0,
            "reflections": [],
        }
