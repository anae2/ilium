# Real-time Vault Watcher CLI Guide

## Starting the service
```bash
hermes daemon start ilium_vault_watcher
```

## Configuration
Edit `C:/Ilium/config/ilium_watcher.yaml`:
```yaml
watch_path: "C:/helos/vault"
redis_channel: "vault:update"
```

## Behavior
- Monitors all `.md` files under the vault.
- On modification, runs `python -m helos.cortex vault sync --path <changed>`.
- Publishes a Redis message with the changed file path.

## Stopping the service
```bash
hermes daemon stop ilium_vault_watcher
```
