"""
UI API Bridge — Python backend endpoints for the Ilium Frontend.

Bridges the new Helos modules (Monitoring, Recommendations, Language, Personalization, StudyHelen)
to the Node.js Event Bus so the React frontend can access them.

This module runs as part of the Hermes plugin — it registers additional
API event types with the Event Bus that the Node.js server can proxy.

Usage:
    from helos.ui_api import UIAPIBridge
    bridge = UIAPIBridge(event_bridge=bridge)
    bridge.register_all()
"""

from __future__ import annotations

import json
import logging
from typing import Any, Optional

logger = logging.getLogger("helos.ui_api")


class UIAPIBridge:
    """
    Bridges Helos Python modules to the frontend via the Event Bus.

    When the frontend calls /api/monitoring/report, the Node.js server
    caches the result from the last Python update. Python pushes updates
    via the Event Bridge, and the server makes them available via REST.
    """

    def __init__(self, event_bridge=None):
        self.bridge = event_bridge
        self._monitoring_module = None
        self._recommendations_module = None
        self._language_module = None
        self._personalization_module = None
        self._study_helen_module = None
        self._self_improvement_module = None

    def set_modules(self, monitoring=None, recommendations=None, language=None,
                    personalization=None, study_helen=None, self_improvement=None):
        """Wire up the modules (called after all modules are initialized)."""
        self._monitoring_module = monitoring
        self._recommendations_module = recommendations
        self._language_module = language
        self._personalization_module = personalization
        self._study_helen_module = study_helen
        self._self_improvement_module = self_improvement

    def push_monitoring_update(self, report: dict) -> None:
        """Push monitoring report to the Event Bus for frontend consumption."""
        if not self.bridge or not self.bridge.connected:
            return
        try:
            self.bridge.publish("api.update", {
                "type": "monitoring.report",
                "report": report,
            }, source="helos.monitoring")
        except Exception as e:
            logger.warning("Failed to push monitoring update: %s", e)

    def push_helen_profile(self, profile: dict) -> None:
        """Push Helen profile update to the Event Bus."""
        if not self.bridge or not self.bridge.connected:
            return
        try:
            self.bridge.publish("api.update", {
                "type": "helen.profile",
                "profile": profile,
            }, source="helos.study_helen")
        except Exception as e:
            logger.warning("Failed to push Helen profile: %s", e)

    def push_recommendations(self, recommendations: dict) -> None:
        """Push recommendations update to the Event Bus."""
        if not self.bridge or not self.bridge.connected:
            return
        try:
            self.bridge.publish("api.update", {
                "type": "recommendations.update",
                "recommendations": recommendations,
            }, source="helos.recommendations")
        except Exception as e:
            logger.warning("Failed to push recommendations: %s", e)

    def process_api_request(self, endpoint: str, data: dict | None = None) -> dict:
        """
        Process an API request from the frontend (via Node.js proxy).

        Called by the Hermes plugin when it receives /api/* requests
        that need Python processing.
        """
        data = data or {}

        if endpoint == "monitoring/report":
            return self._get_monitoring_report()

        elif endpoint == "helen/profile":
            return self._get_helen_profile()

        elif endpoint == "recommendations":
            return self._get_recommendations()

        elif endpoint == "language/style":
            return self._style_text(data)

        elif endpoint == "language/translate":
            return self._translate_text(data)

        elif endpoint == "language/report":
            return self._generate_report(data)

        elif endpoint == "helen/interaction":
            return self._record_interaction(data)

        else:
            return {"error": f"Unknown endpoint: {endpoint}"}

    def _get_monitoring_report(self) -> dict:
        if self._monitoring_module:
            try:
                return self._monitoring_module.generate_report().__dict__
            except Exception as e:
                return {"error": str(e)}
        return {"system_health": "unknown", "health_score": 0.5}

    def _get_helen_profile(self) -> dict:
        if self._study_helen_module:
            try:
                return self._study_helen_module.get_profile().to_dict()
            except Exception as e:
                return {"error": str(e)}
        return {"current_focus_areas": [], "total_interactions": 0}

    def _get_recommendations(self) -> dict:
        if self._recommendations_module:
            try:
                projects = self._recommendations_module.get_recommended_projects(limit=5)
                research = self._recommendations_module.get_recommended_research(limit=5)
                return {
                    "projects": [p.__dict__ for p in projects],
                    "research": [r.__dict__ for r in research],
                }
            except Exception as e:
                return {"error": str(e), "projects": [], "research": []}
        return {"projects": [], "research": []}

    def _style_text(self, data: dict) -> dict:
        if self._language_module:
            try:
                result = self._language_module.style(
                    text=data.get("text", ""),
                    daimon=data.get("daimon", "thoth"),
                    mode=data.get("mode", "helen_dialogue"),
                )
                return {"styled": result}
            except Exception as e:
                return {"error": str(e), "styled": data.get("text", "")}
        return {"styled": data.get("text", "")}

    def _translate_text(self, data: dict) -> dict:
        if self._language_module:
            try:
                result = self._language_module.translate(
                    text=data.get("text", ""),
                    target=data.get("target", "en"),
                )
                return {"translated": result}
            except Exception as e:
                return {"error": str(e), "translated": data.get("text", "")}
        return {"translated": data.get("text", "")}

    def _generate_report(self, data: dict) -> dict:
        if self._language_module:
            try:
                result = self._language_module.write_report(
                    data=data.get("data", {}),
                    format=data.get("format", "academic"),
                    daimon=data.get("daimon", "thoth"),
                )
                return {"report": result}
            except Exception as e:
                return {"error": str(e), "report": ""}
        return {"report": ""}

    def _record_interaction(self, data: dict) -> dict:
        if self._study_helen_module:
            try:
                self._study_helen_module.record_interaction(
                    category=data.get("category", "interaction"),
                    topic=data.get("topic", "unknown"),
                    accepted=data.get("accepted"),
                )
                return {"status": "recorded"}
            except Exception as e:
                return {"error": str(e)}
        return {"status": "recorded"}


# ── Module-level singleton ──────────────────────────────────────────────────

_ui_api: UIAPIBridge | None = None


def get_ui_api(event_bridge=None) -> UIAPIBridge:
    global _ui_api
    if _ui_api is None:
        _ui_api = UIAPIBridge(event_bridge=event_bridge)
    return _ui_api
