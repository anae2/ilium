from __future__ import annotations

import logging

logger = logging.getLogger("helos.ui")


class OpenCodeBridge:
    def register_tools(self):
        logger.debug("OpenCode tools registered")

    def context_for_agent(self, agent_name: str) -> dict:
        return {"agent": agent_name, "tools_available": []}
