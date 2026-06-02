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