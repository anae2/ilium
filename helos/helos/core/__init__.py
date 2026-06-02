import asyncio
import json
import uuid
from datetime import datetime
from typing import Dict, Any, List

# Placeholder for Ilium MCP client – will be replaced with the real client in the monorepo
try:
    from ilium.mcp import Client  # type: ignore
except Exception:
    class Client:  # minimal stub
        async def publish(self, topic: str, payload: Dict[str, Any]):
            pass
        async def request(self, topic: str, payload: Dict[str, Any]) -> Dict[str, Any]:
            return {}

mcp_client = Client()

class Agent:
    """Async representation of a Helos agent.

    Mirrors the original Rust struct but is pure Python and uses Ilium's MCP client for inter‑agent communication.
    """

    def __init__(self, name: str, command: List[str], token_limit: int = 0, heartbeat_interval: int = 30):
        self.id = str(uuid.uuid4())
        self.name = name
        self.command = command
        self.token_limit = token_limit
        self.heartbeat_interval = heartbeat_interval
        self.state: str = "stopped"
        self.last_heartbeat: datetime | None = None
        self.tokens_used: int = 0
        self.process: asyncio.subprocess.Process | None = None

    async def start(self) -> None:
        if self.state != "stopped":
            return
        self.process = await asyncio.create_subprocess_exec(*self.command)
        self.state = "running"
        self.last_heartbeat = datetime.utcnow()
        await mcp_client.publish("helos/agent/start", {"id": self.id, "name": self.name})
        asyncio.create_task(self._heartbeat_loop())

    async def stop(self) -> None:
        if self.process and self.state == "running":
            self.process.terminate()
            await self.process.wait()
        self.state = "stopped"
        await mcp_client.publish("helos/agent/stop", {"id": self.id})

    async def ping(self) -> Dict[str, Any]:
        return {"id": self.id, "state": self.state, "tokens_used": self.tokens_used}

    async def _heartbeat_loop(self) -> None:
        while self.state == "running":
            await asyncio.sleep(self.heartbeat_interval)
            self.last_heartbeat = datetime.utcnow()
            await mcp_client.publish("helos/agent/heartbeat", {"id": self.id, "timestamp": self.last_heartbeat.isoformat()})

# Global in‑memory registry for agents (persistent storage handled elsewhere)
_agents: Dict[str, Agent] = {}

async def start_agent(name: str, cfg: Dict[str, Any]) -> str:
    agent = Agent(
        name=name,
        command=cfg.get("command", []),
        token_limit=cfg.get("token_limit", 0),
        heartbeat_interval=cfg.get("heartbeat_interval", 30),
    )
    agents[agent.id] = agent
    await agent.start()
    return agent.id

async def stop_agent(agent_id: str) -> None:
    agent = agents.get(agent_id)
    if agent:
        await agent.stop()
        agents.pop(agent_id, None)

def list_agents() -> List[Dict[str, Any]]:
    return [{"id": a.id, "name": a.name, "state": a.state, "tokens_used": a.tokens_used} for a in agents.values()]

async def update_token_budget(agent_id: str, delta: int) -> None:
    agent = agents.get(agent_id)
    if agent:
        agent.tokens_used += delta
        await mcp_client.publish("helos/agent/token_update", {"id": agent_id, "tokens_used": agent.tokens_used})
