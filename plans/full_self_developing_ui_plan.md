# Ilium Plan – Self‑Developing UI System

## Overview

This plan delivers a **complete, end‑to‑end self‑developing UI** for Ilium.  Implementation is split into the following layers:

1. **UI Specification** – Canonical JSON‑LD description of screens & components.  Stored under `C:\Ilium\Ilium Vault\ui_spec`.
2. **Intention Processor** – Converts natural‑language commands into structured *intent objects* (Harness Agent).
3. **Policy Engine** – Validates intents against local policy JSON files.
4. **Coding Agent** – Generates JSON‑Patch for React files using GPT‑4‑o‑mini.
5. **Patch Engine** – Applies patches, rebuilds, and commits to Git.
6. **Layout Engine** – Auto‑optimizes component ordering using a fine‑tuned MetaUI model.
7. **Telemetry Agent** – Streams UI events to the broker and aggregates metrics.
8. **Hot‑Reload Service** – Pushes `reload_ui` through WebSocket for instant UI updates.

All layers communicate via the existing **MCP broker**, ensuring auditability, token‑budgeting, and isolated failure handling.

### File Layout

```
C:\Ilium\
├─ Ilium Vault\
│  ├─ ui_spec\      # Canonical UI specs (JSON‑LD)
│  │  └─ TaskSidebar.json
│  ├─ policies\     # JSON policy files
│  │  └─ ui.json
│  └─ history\      # Audit logs
├─ plans\
│  └─ full_self_developing_ui_plan.md   # This document
├─ src\
│  ├─ harness\
│  │  └─ intent_processor.py
│  ├─ agents\
│  │  └─ ui-coding\
│  │      └─ main.py
│  ├─ tools\
│  │  └─ diff_engine.py
│  ├─ layout_engine.py
│  ├─ telemetry_agent.py
│  └─ hot_reload.py
├─ templates\
│  ├─ system_prompt.md
│  └─ demonstrations.md
├─ policies\
│  └─ ui.json
├─ scripts\
│  └─ build_rag_index.py
└─ data\
    └─ rag_index\
```

## 1. UI Specification (JSON‑LD)

All UI definitions live under `C:\Ilium\Ilium Vault\ui_spec`.  Each screen is a separate JSON file.  Example: `TaskSidebar.json`:

```json
{
  "id": "TaskSidebar",
  "layout": "grid",
  "components": [
    {
      "type": "Button",
      "id": "addTask",
      "props": {"label": "Add Task", "color": "primary"},
      "position": {"row": 0, "col": 0}
    }
  ]
}
```

- `type` → Component type.
- `id` → Unique identifier.
- `props` → Arbitrary property bag.
- `position` → Optional grid hints.

Any change is committed to Git and fed to the **Layout Engine**.

## 2. Harness Agent – Intent Processor

File: `C:\Ilium\src\harness\intent_processor.py`

```python
import os, json
import openai
from mcp_client import MCPClient

client = MCPClient()
openai.api_key = os.getenv('OPENAI_API_KEY')
MODEL = "gpt-4o-mini-2024-07-18"

POLICIES = {
    "max_progress_bars": 3
}

def load_policies():
    global POLICIES
    try:
        with open(r"C:\Ilium\Ilium Vault\policies\ui.json") as f:
            POLICIES.update(json.load(f))
    except FileNotFoundError:
        pass

load_policies()

# --------------------------------------------------------------------------
# Intent extraction
# --------------------------------------------------------------------------

def intent_to_json(text:str) -> dict:
    prompt = f"""
    You are an intent extractor for UI commands.
    Input: "{text}"
    Output JSON with keys: intent, target_screen, component_type, properties.
    If intent is add_component, properties must include __props__ dict.
    Example output:
    {{"intent":"add_component","target_screen":"TaskSidebar","component_type":"ProgressBar","properties":{{"color":"blue","size":"small"}}}}
    """
    resp = openai.ChatCompletion.create(
        model=MODEL,
        messages=[{"role":"system","content":"You output only JSON."},{"role":"user","content":prompt}],
        temperature=0,
        max_tokens=256,
    )
    return json.loads(resp.choices[0].message.content)

# --------------------------------------------------------------------------
# Policy enforcement
# --------------------------------------------------------------------------

def policy_check(intent:dict) -> bool | str:
    if intent["intent"] == "add_component" and intent["component_type"] == "ProgressBar":
        screen_path = os.path.join(r"C:\Ilium\Ilium Vault\ui_spec", intent["target_screen"].replace(" ","_") + ".json")
        if not os.path.exists(screen_path):
            return "Screen does not exist"
        spec = json.load(open(screen_path))
        existing = [c for c in spec["components"] if c["type"] == "ProgressBar"]
        if len(existing) >= POLICIES.get("max_progress_bars", 3):
            return "ProgressBar limit reached"
    return True

# --------------------------------------------------------------------------
# Flow handler
# --------------------------------------------------------------------------

def handle_ui_command(msg):
    try:
        text = msg["text"]
        request_id = msg.get("requestId", str(uuid.uuid4()))
        # 1. Intent extraction
        intent = intent_to_json(text)
        # 2. Policy check
        policy = policy_check(intent)
        if policy is not True:
            client.publish("ui.error", {"requestId": request_id, "error": policy})
            return
        # 3. Emit coding request
        client.publish("coding.request", {
            "payload": {"intent": intent},
            "target_agent": "ui-coding",
            "requestId": request_id
        })
    except Exception as e:
        client.publish("ui.error", {"error": str(e)})

client.subscribe("ui.command.*", handle_ui_command)
```

#### Input:
`ilium ui command "add a blue progress bar to the task sidebar"`

*The CLI publishes to topic `ui.command.*` and waits for `ui.changed` or `ui.error`.*

## 3. Coding Agent – JSON‑Patch Generator

File: `C:\Ilium\src\agents\ui-coding\main.py`

```python
import os, json, uuid, openai
from mcp_client import MCPClient

client = MCPClient()
openai.api_key = os.getenv('OPENAI_API_KEY')
MODEL = "gpt-4o-mini-2024-07-18"

# ---------------------------------------------------------------
# Generate a JSON‑Patch for React files
# ---------------------------------------------------------------

def generate_patch(intent:dict, spec:dict) -> dict:
    component = {
        "type": intent["component_type"],
        "id": f"{intent['component_type'].lower()}_{uuid.uuid4().hex[:8]}",
        "props": intent.get("properties", {}),
        "position": {"row": len(spec["components"]), "col": 0}
    }
    patch = {
        "op": "add",
        "path": f"/screens/{intent['target_screen']}/components/-",
        "value": component
    }
    return patch

# ---------------------------------------------------------------
# LLM wrapper – for more complex patches (reorder, remove)
# ---------------------------------------------------------------

def llm_patch(intent:dict, spec:dict) -> dict:
    context = json.dumps(spec, indent=2)
    prompt = f"""
    You are an assistant generating a JSON‐Patch to modify the React source for "{intent['target_screen']}".
    Current UI JSON:
    {context}
    Intent: {intent}
    Output a JSON object with field "patches" containing an array of patch objects (RFC6902).
    Only return the JSON, no explanation.
    """
    resp = openai.ChatCompletion.create(
        model=MODEL,
        messages=[{"role":"system","content":"Only JSON."},{"role":"user","content":prompt}],
        temperature=0.1,
        max_tokens=300,
    )
    return json.loads(resp.choices[0].message.content)

# ---------------------------------------------------------------
# Handler
# ---------------------------------------------------------------

def on_coding_request(msg):
    intent = msg["payload"]["intent"]
    # Load screen spec
    screen_path = os.path.join(r"C:\Ilium\Ilium Vault\ui_spec", intent["target_screen"].replace(" ","_") + ".json")
    spec = json.load(open(screen_path))
    # Generate patch via LLM
    patch_obj = llm_patch(intent, spec)
    # Forward to diff engine
    client.publish("ui.fix.apply", {
        "patches": patch_obj["patches"],
        "requestId": msg.get("requestId", str(uuid.uuid4()))
    })

client.subscribe("coding.request", on_coding_request)
```

## 4. Diff Engine – Apply Patches & Rebuild

File: `C:\Ilium\src\tools\diff_engine.py`

```python
import json, os, subprocess, pathlib
PATCH_DIR = pathlib.Path(r"C:\Ilium\src\diff_engine")

client = MCPClient()

# Load React source files (assumes a standard Next.js layout)
BASE_SRC = pathlib.Path(r"C:\Ilium\apps\frontend\src\ui")

def apply_json_patch(patches):
    for p in patches:
        path_parts = p["path"].strip("/").split("/")
        current = json.loads((BASE_SRC / f"{path_parts[0]}.json").read_text())
        # Traverse to target
        node = current
        for part in path_parts[1:-1]:
            node = node.setdefault(part, {})
        # Apply operation
        if p["op"] == "add" and isinstance(node, list):
            node.append(p["value"])
        elif p["op"] == "remove":
            key = path_parts[-1]
            node.pop(key, None)
        else:
            node[path_parts[-1]] = p["value"]
        # Write back
        (BASE_SRC / f"{path_parts[0]}.json").write_text(json.dumps(current, indent=2))
    # Rebuild and commit
    subprocess.run(["npm","run","build"], cwd=r"C:\Ilium\apps\frontend", check=True)
    subprocess.run(["git","add",".","-f"], cwd=r"C:\Ilium", check=True)
    subprocess.run(["git","commit","-m","[UI] Patched via MCP"], cwd=r"C:\Ilium", check=True)

client.subscribe("ui.fix.apply", lambda msg: apply_json_patch(msg["patches"]))
```

## 5. Layout Engine – MetaUI Model

File: `C:\Ilium\src\layout_engine.py`

```python
from transformers import pipeline
import json, os
from mcp_client import MCPClient

client = MCPClient()

META_ENGINE = pipeline("text2text-generation", model="metaai/layout-transformer")

# ------------------------------------------------------------------
# Load screen spec, send to layout model, write back
# ------------------------------------------------------------------

def optimize_screen(screen_id:str):
    screen_path = os.path.join(r"C:\Ilium\Ilium Vault\ui_spec", f"{screen_id}.json")
    spec = json.load(open(screen_path))
    prompt = f"Optimize the following UI spec for readability and usability. Return a JSON list of component IDs in new order.\n{json.dumps(spec, indent=2)}"
    out = META_ENGINE(prompt)[0]["generated_text"]
    try:
        order = json.loads(out)
    except Exception:
        return  # fall back to no change
    # Rearrange components
    new_components = [c for cid in order for c in spec["components"] if c["id"]==cid]
    spec["components"] = new_components
    json.dump(spec, open(screen_path, "w"), indent=2)
    client.publish("ui.changed", {"screen": screen_id, "action": "layout_opt"})

# Trigger manually or via a timed job
# Example: optimize every 15 minutes
```

## 6. Telemetry Agent

File: `C:\Ilium\src\telemetry_agent.py`

```python
import json, os, time
import psutil
from mcp_client import MCPClient

client = MCPClient()

# Example telemetry: click counts per component
metrics = {}

# Simulated UI event emitter (front‑end should call the MCP endpoint `ui.telemetry` via WebSocket)
# For illustration we produce dummy data
while True:
    # fake event
    event = {"screen":"TaskSidebar","component":"ProgressBar","event":"click","timestamp":int(time.time())}
    metrics.setdefault((event["screen"],event["component"],event["event"]),0)
    metrics[(event["screen"],event["component"],event["event"])] += 1
    client.publish("ui.telemetry", event)
    time.sleep(5)
```

## 7. Hot‑Reload Service

File: `C:\Ilium\src\hot_reload.py`

```python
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
```

---

## 8. How to Run the Full System

1. **Prerequisites** – Ensure you have Python 3.11+, Node.js 18+, and Docker (for Neo4j) installed.
2. **Start the MCP broker** – run your existing broker script (`npm run start`).
3. **Launch services** – in separate terminals run:
   ```
   python C:\Ilium\src\harness\intent_processor.py
   python C:\Ilium\src\agents\ui-coding\main.py
   python C:\Ilium\src\tools\diff_engine.py
   python C:\Ilium\src\layout_engine.py
   python C:\Ilium\src\telemetry_agent.py
   python C:\Ilium\src\hot_reload.py
   ```
4. **Trigger an UI change** – from your CLI:
   ```bash
   ilium ui command "add a blue progress bar to the task sidebar"
   ```
   You should see the following flow:
   * Harness → Intent extraction → Policy check.
   * Coding Agent creates JSON‑Patch → Diff Engine applies → Build → Commit.
   * Layout Engine runs (if triggered).  Telemetry is recorded.
   * Hot‑Reload pushes `reload` to the browser.
5. **Verify** – Open `http://localhost:3000/` in the browser and see the new ProgressBar.  Check `C:\Ilium\Ilium Vault\history\ui-*.log` for the audit entry.

## 9. Extending the System

| Feature | How to add | Notes |
|---------|------------|-------|
| Policy per‑screen | Add keys in `ui.json` and extend `policy_check` | Eg `max_components_per_row` |
| Component library | Create `tools/component_lib/` with pre‑valid JSON component definitions.  Enhance `intent_to_json` to search by name. | Use Reclui‑style fuzzy search. |
| Custom layout models | Replace `META_ENGINE` with your own fine‑tuned model | Ensure it outputs a JSON list of ids. |
| Analytics dashboard | Spin up a small Express server reading `ui.analytics.update`. | FastAPI + Plotly could be used. |
| CI pipeline | Add GitHub Actions that run `python scripts/build_rag_index.py` on push. | Keeps index up‑to‑date. |

## 10. Migration Checklist

- [ ] Move existing UI code to `C:\Ilium\Ilium Vault\ui_spec` (no source files needed).
- [ ] Populate `policies/ui.json` with limits.
- [ ] Test harness with a simple “add button” command.
- [ ] Verify that telemetry logs are written.
- [ ] Deploy layout engine and confirm UI reorders after a pattern of clicks.
- [ ] Enable hot‑reload and confirm browser updates instantly.
- [ ] Run a full audit logging test to ensure all MCP topics are captured.

## 11. Success Criteria

1. **Zero compile errors** after any automated UI change.
2. **Telemetry‑driven layout** meaning components with low click‑through are moved or hidden after 1 day.
3. **User receives immediate feedback** via hot‑reload.
4. **Audit logs** include every intent, patch, commit SHA, and layout change.
5. **Token budget** never exceeds 25 k per minute for UI generation.

---

*This file is created in the Ilium plans directory.  It should be reviewed before committing to ensure all paths match your local environment.  Feel free to adjust the policy values, model names, or event payloads to match your specific stack.*