"""
Python ↔ Node.js Event Bridge for Helos-Ilium Integration.

Allows the Helos Python backend to:
  - Publish events to the Daimon Event Bus (via HTTP POST to /events/publish)
  - Subscribe to Daimon events (via local callback registry)
  - Query Daimon status (via HTTP GET to /daimons, /duties)

Usage:
    from helos.event_bridge import EventBridge
    bridge = EventBridge()          # defaults to localhost:3001
    bridge.publish('research.query', {'query': 'Enochian Aethyrs', 'depth': 'deep'})
    status = bridge.get_daimon_status('thoth')

This is a lean HTTP client — no WebSocket dependency in Python.
For real-time subscription, Heles can poll /status or we can
add a webhook callback pattern later.
"""

from __future__ import annotations

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Callable, Optional
from dataclasses import dataclass, field
from datetime import datetime, timezone

logger = logging.getLogger("helos.event_bridge")


@dataclass
class EventBridgeConfig:
    host: str = "localhost"
    port: int = 3001
    graphiti_url: str = "http://localhost:3100"
    timeout_sec: float = 10.0
    retry_count: int = 3

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    def __repr__(self) -> str:
        return f"EventBridgeConfig({self.base_url})"


class EventBridge:
    """HTTP client that bridges Python (Helos) to the Node.js Daimon Event Bus."""

    def __init__(self, config: Optional[EventBridgeConfig] = None):
        self.config = config or EventBridgeConfig()
        self._callbacks: dict[str, list[Callable]] = {}  # event_type → [handlers]
        self._connected = False

    # ── Connection ─────────────────────────────────────────────────────

    def connect(self) -> bool:
        """Test connection to the event bus."""
        try:
            resp = self._get("/health")
            self._connected = resp.get("status") == "healthy"
            if self._connected:
                logger.info(
                    "EventBridge connected: %s (daimons=%d)",
                    self.config.base_url,
                    resp.get("daimons", 0),
                )
            return self._connected
        except Exception as e:
            logger.warning("EventBridge connection failed: %s", e)
            self._connected = False
            return False

    @property
    def connected(self) -> bool:
        return self._connected

    # ── Event Publishing ───────────────────────────────────────────────

    def publish(self, event_type: str, data: dict | None = None,
                source: str = "helos", correlation_id: str | None = None) -> dict:
        """
        Publish an event to the Daimon Event Bus.
        The duty registry will route it to the appropriate Daimon(s).

        Args:
            event_type: e.g. 'research.query', 'system.health_check'
            data: event payload
            source: origin identifier
            correlation_id: optional correlation ID for tracing

        Returns:
            EventBus response dict with status, eventId, handlers, results
        """
        event = {
            "type": event_type,
            "data": data or {},
            "source": source,
            "correlationId": correlation_id,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        try:
            result = self._post("/events/publish", event)
            logger.debug(
                "Published '%s' → %d handler(s): %s",
                event_type,
                result.get("handlers", 0),
                result.get("results", []),
            )
            return result
        except Exception as e:
            logger.error("Failed to publish event '%s': %s", event_type, e)
            raise

    def publish_and_wait(self, event_type: str, data: dict | None = None,
                         source: str = "helos", timeout_sec: float = 30.0) -> dict:
        """
        Publish an event and wait for handler results.
        Same as publish() for now; in the future this could block
        until all Daimons have finished processing.
        """
        return self.publish(event_type, data, source)

    # ── Daimon Management ──────────────────────────────────────────────

    def register_daimon(self, daimon_def: dict) -> dict:
        """
        Register a new Daimon with the event bus.

        Args:
            daimon_def: { spirit: {...}, soul: {...}, body: {...} }

        Returns:
            Registration result with Daimon status
        """
        return self._post("/daimons/register", daimon_def)

    def activate_daimon(self, name: str) -> dict:
        return self._post(f"/daimons/{name}/activate", {})

    def deactivate_daimon(self, name: str) -> dict:
        return self._post(f"/daimons/{name}/deactivate", {})

    def get_daimon_status(self, name: str) -> dict | None:
        try:
            return self._get(f"/daimons/{name}")
        except Exception:
            return None

    def get_all_daimons(self) -> list[dict]:
        try:
            return self._get("/daimons") or []
        except Exception:
            return []

    def get_daimon_soul(self, name: str) -> dict | None:
        try:
            return self._get(f"/daimons/{name}/soul")
        except Exception:
            return None

    def decommission_daimon(self, name: str) -> dict:
        return self._delete(f"/daimons/{name}")

    # ── Duty Management ────────────────────────────────────────────────

    def register_duty(self, daimon_name: str, event_pattern: str) -> dict:
        """Register a duty: a Daimon handles an event pattern."""
        return self._post("/duties/register", {
            "daimonName": daimon_name,
            "eventPattern": event_pattern,
        })

    def get_duties(self) -> dict:
        """Get all Daimon → duty mappings."""
        try:
            return self._get("/duties") or {}
        except Exception:
            return {}

    def resolve_duty(self, event_type: str) -> list[str]:
        """Find which Daimon(s) handle a given event type."""
        try:
            result = self._get(f"/duties/resolve/{event_type}")
            return result.get("handlers", [])
        except Exception:
            return []

    # ── Daimon-to-Daimon Messaging ─────────────────────────────────────

    def send_message(self, from_daimon: str, to_daimon: str,
                     content: str, msg_type: str = "info") -> dict:
        """Send a message from one Daimon to another."""
        return self._post(f"/daimons/{from_daimon}/message", {
            "target": to_daimon,
            "content": content,
            "type": msg_type,
        })

    # ── System Status ──────────────────────────────────────────────────

    def get_status(self) -> dict:
        """Get full system status (Daimons, duties, event types)."""
        try:
            return self._get("/status") or {}
        except Exception:
            return {}

    def get_health(self) -> dict:
        """Get event bus health."""
        try:
            return self._get("/health") or {}
        except Exception:
            return {"status": "unreachable"}

    # ── Graphiti Knowledge Graph ─────────────────────────────────────────

    def graphiti_search(
        self,
        query: str,
        entity_types: list[str] | None = None,
        num_results: int = 10,
    ) -> list[dict]:
        """Search the Graphiti knowledge graph."""
        import urllib.request
        import urllib.error
        url = f"{self.config.graphiti_url}/search"
        body = json.dumps({
            "query": query,
            "entity_types": entity_types or [],
            "num_results": num_results,
        }).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("results", [])
        except Exception as e:
            logger.error(f"Graphiti search failed: {e}")
            return []

    def graphiti_remember(
        self,
        content: str,
        source: str = "helos",
        source_description: str = "",
        entity_types: list[str] | None = None,
    ) -> str:
        """Store knowledge in the Graphiti knowledge graph."""
        import urllib.request
        import urllib.error
        url = f"{self.config.graphiti_url}/remember"
        body = json.dumps({
            "content": content,
            "source": source,
            "source_description": source_description,
            "entity_types": entity_types or [],
        }).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=60) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("episode_id", "unknown")
        except Exception as e:
            logger.error(f"Graphiti remember failed: {e}")
            return "error"

    def graphiti_timeline(
        self,
        entity_ids: list[str] | None = None,
        start_time: str | None = None,
        end_time: str | None = None,
        num_results: int = 20,
    ) -> list[dict]:
        """Retrieve temporal timeline from Graphiti."""
        import urllib.request
        import urllib.error
        url = f"{self.config.graphiti_url}/timeline"
        payload: dict = {"entity_ids": entity_ids or [], "num_results": num_results}
        if start_time:
            payload["start_time"] = start_time
        if end_time:
            payload["end_time"] = end_time
        body = json.dumps(payload).encode("utf-8")
        try:
            req = urllib.request.Request(url, data=body, method="POST")
            req.add_header("Content-Type", "application/json")
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("timeline", [])
        except Exception as e:
            logger.error(f"Graphiti timeline failed: {e}")
            return []

    def graphiti_status(self) -> dict:
        """Check Graphiti service status."""
        import urllib.request
        import urllib.error
        url = f"{self.config.graphiti_url}/health"
        try:
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception as e:
            return {"status": "unreachable", "error": str(e)}

    def graphiti_sync_obsidian(self, max_entities: int = 50) -> dict:
        """Sync Graphiti knowledge into Obsidian vault."""
        return self._post("/graphiti/sync_obsidian", {"max_entities": max_entities})

    # ── HTTP Helpers ───────────────────────────────────────────────────

    def _get(self, path: str) -> Any:
        url = self.config.base_url + path
        req = urllib.request.Request(url, method="GET")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _post(self, path: str, data: dict) -> Any:
        url = self.config.base_url + path
        body = json.dumps(data).encode("utf-8")
        req = urllib.request.Request(url, data=body, method="POST")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _delete(self, path: str) -> Any:
        url = self.config.base_url + path
        req = urllib.request.Request(url, method="DELETE")
        req.add_header("Content-Type", "application/json")
        with urllib.request.urlopen(req, timeout=self.config.timeout_sec) as resp:
            return json.loads(resp.read().decode("utf-8"))


# ── Module-level singleton ─────────────────────────────────────────────

_bridge: EventBridge | None = None


def get_bridge(host: str = "localhost", port: int = 3001) -> EventBridge:
    """Get or create the module-level EventBridge singleton."""
    global _bridge
    if _bridge is None:
        _bridge = EventBridge(EventBridgeConfig(host=host, port=port))
    return _bridge
