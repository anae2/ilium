import json
import os
import sys
from pathlib import Path

# Add Helos core to sys.path
sys.path.append(str(Path(__file__).resolve().parents[1]))
from helos.core.context import save_snapshot

def main():
    src_path = Path(os.getenv("HELOS_CONTEXT_JSON", "C:/Ilium/helos/helos_context.json"))
    if not src_path.is_file():
        print(f"[error] Source context file not found: {src_path}")
        sys.exit(1)
    with src_path.open() as f:
        data = json.load(f)
    # Save to SQLite via core helper
    snapshot_id = save_snapshot(data, operation="migrate", details=f"Migrated from {src_path}")
    print(f"[info] Migrated context to SQLite (snapshot id {snapshot_id})")

if __name__ == "__main__":
    main()
