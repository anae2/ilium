# Ilium Real-time Vault Watcher

## Overview
Add a background service that watches the Obsidian vault for file changes, re-indexes updated notes in Helos's vector store, and optionally triggers downstream agent actions.

## Dependencies
- `watchdog` Python library (already in Helos environment)
- Helos vault sync utilities (`helos.cortex vault sync`)
- Opencode CLI for service scaffolding
- Optional: messaging queue (e.g., Redis) for event dispatch

## Implementation Steps
1. **Create service package**
   ```bash
   opencode create service ilium_vault_watcher
   ```
2. **Add watcher script** `service/ilium_vault_watcher/watcher.py`
   ```python
   import time
   from watchdog.observers import Observer
   from watchdog.events import FileSystemEventHandler
   from helos.cortex.vault import sync

   class VaultHandler(FileSystemEventHandler):
       def on_modified(self, event):
           if event.src_path.endswith('.md'):
               sync(path=event.src_path)

   if __name__ == "__main__":
       observer = Observer()
       observer.schedule(VaultHandler(), path="/c/Users/Illum/helos", recursive=True)
       observer.start()
       try:
           while True:
               time.sleep(1)
       except KeyboardInterrupt:
           observer.stop()
       observer.join()
   ```
3. **Create entry point** `service/__main__.py` to launch the watcher.
4. **Add configuration** in `config/ilium_watcher.yaml` for paths and optional queue settings.
5. **Write unit tests** for the handler (mock file events).
6. **Integrate with Helos**: register the service in `helos/services/__init__.py`.
7. **Deploy**: run as a background process via `hermes daemon start ilium_vault_watcher`.

## Testing Strategy
- Unit test: simulate a file modification event and assert `sync` is called.
- End‑to‑end: modify a note, run the watcher, then query the vector store to confirm the update is indexed.
- Load test: generate 100 rapid modifications, ensure no crashes or missed updates.

## Documentation
- Add usage instructions to `C:/Ilium/docs/vault_watcher.md`.
- Link this plan from the vault note `Research/ilium_real_time_vault_watcher_design_and.md`.

## Kanban Integration
```bash
hermes kanban create "Implement Real-time Vault Watcher" --description "See C:/Ilium/plans/ilium-real-time-vault-watcher.md"
hermes kanban create "Write tests for Real-time Vault Watcher"
hermes kanban create "Add service to Helos deployment"
```