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

import uuid
client.subscribe("ui.command.*", handle_ui_command)