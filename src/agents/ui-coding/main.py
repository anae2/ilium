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