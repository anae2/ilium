import json, os, time
import psutil
from mcp_client import MCPClient

client = MCPClient()

# Example telemetry: click counts per component
metrics = {}

# Simulated UI event emitter (front-end should call the MCP endpoint `ui.telemetry` via WebSocket)
# For illustration we produce dummy data
while True:
    # fake event
    event = {"screen":"TaskSidebar","component":"ProgressBar","event":"click","timestamp":int(time.time())}
    metrics.setdefault((event["screen"],event["component"],event["event"]),0)
    metrics[(event["screen"],event["component"],event["event"])] += 1
    client.publish("ui.telemetry", event)
    time.sleep(5)