import json, os, subprocess, pathlib
from mcp_client import MCPClient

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