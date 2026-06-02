# Setup Guide

## Prerequisites

- **Node.js** ≥ 18 (for Ilium)
- **Python** ≥ 3.11 (for Helos)
- **Obsidian** (vault at `C:\Ilium\Ilium Vault`)
- **Windows** (primary development OS)

## Install Ilium (Node.js)

```powershell
cd C:\Ilium
npm install
```

Dependencies: `express`, `ws`, `cors`, `axios`, `chokidar`, `glob`, `react`, `react-dom`, `reactflow`, `zustand`, `webpack`

## Install Helos (Python)

```powershell
cd C:\Ilium\helos
pip install -e .
```

Dependencies: `chromadb`, `pyyaml`, `pydantic`, `pydantic-settings`, `httpx`

## Configuration

### Ilium (`C:\Ilium\config.js`)
Edit for your environment:
- Vault path: `C:\Ilium\Ilium Vault`
- Event bus port: `3001`
- Frontend port: `3000`

### Helos (`C:\Ilium\helos\.env` or env vars)
```
HELOS_HOME=C:\Ilium\helos
HELOS_VAULT_PATH=C:\Ilium\helos\vault
HELOS_OBSIDIAN_PATH=C:\Ilium\Ilium Vault
HELOS_LOG_LEVEL=INFO
```

## Verify Installation

```powershell
# Start the Daimon Event Bus
cd C:\Ilium
node src/index.js

# In another terminal, verify
curl http://localhost:3001/health
# Should return: {"status":"healthy","daimon_event_bus":true,"daimons":5,...}

curl http://localhost:3001/daimons
# Should list all 5 Daimons

curl http://localhost:3001/duties
# Should show duty assignments
```

## Start the Frontend

```powershell
cd C:\Ilium\frontend
npm start
# → http://localhost:3000
```

## Next Steps

- Read [Quickstart](quickstart.md) for your first 5 minutes
- Read [Architecture Overview](../architecture/overview.md) for system understanding
- Read [Development Guide](development.md) for coding standards and backlog
