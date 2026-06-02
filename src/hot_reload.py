import os
import json
from mcp_client import MCPClient
from websocket import create_connection

client = MCPClient()

# After successful patch & build, broker publishes `ui.changed`.  This service forwards to front‑end.

def on_ui_changed(msg):
    ws = create_connection("ws://localhost:3000/ui-reload")
    ws.send(json.dumps({"type":"reload","payload":msg}))
    ws.close()

client.subscribe("ui.changed", on_ui_changed)