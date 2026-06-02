import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict

from . import agents, mcp_client

LOGGER = logging.getLogger(__name__)

# Default interval (seconds) for the scheduler loop
DEFAULT_INTERVAL = 15

async def _check_heartbeats() -> None:
    """Iterate over all registered agents and restart any that missed a heartbeat.

    An agent is considered stale if the time since its last heartbeat exceeds
    ``heartbeat_interval * 2``. This simple policy can be tuned later.
    """
    now = datetime.utcnow()
    for agent_id, agent in list(agents.items()):
        # Agents that have never sent a heartbeat are ignored until they start
        if not agent.last_heartbeat:
            continue
        stale_threshold = agent.heartbeat_interval * 2
        if now - agent.last_heartbeat > timedelta(seconds=stale_threshold):
            LOGGER.warning(
                "Agent %s (%s) stale – last heartbeat %s seconds ago; restarting",
                agent.name,
                agent_id,
                (now - agent.last_heartbeat).total_seconds(),
            )
            # Attempt a graceful restart: stop then start with same config
            await agent.stop()
            await agent.start()
            # Notify any listeners via MCP
            await mcp_client.publish(
                "helos/agent/restarted",
                {"id": agent_id, "name": agent.name, "timestamp": datetime.utcnow().isoformat()},
            )

async def run_scheduler(interval: int = DEFAULT_INTERVAL) -> None:
    """Background task that runs forever, checking agent health.

    Args:
        interval: Seconds between each scheduler tick. Defaults to 15 s.
    """
    LOGGER.info("Helos scheduler started with %s‑second interval", interval)
    while True:
        await _check_heartbeats()
        await asyncio.sleep(interval)
