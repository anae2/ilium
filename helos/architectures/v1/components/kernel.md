# Kernel Component

**Version**: 1.0
**Status**: Implemented

## Responsibilities
- System bootstrap and environment validation
- Configuration management (env vars + pydantic)
- Task/agent scheduling
- Lifecycle hooks (start/stop)

## Dependencies
- pydantic-settings
- rich (CLI output)

## Files
- `helos/kernel/boot.py`
- `helos/kernel/config.py`
- `helos/kernel/lifecycle.py`
- `helos/kernel/scheduler.py`
