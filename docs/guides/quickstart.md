# Quickstart — First 5 Minutes

## 1. Start the System

```powershell
cd C:\Ilium
node src/index.js
```

You should see:
```
═══════════════════════════════════════════════════
  Daimon System Bootstrap
═══════════════════════════════════════════════════
  Event Bus:    ws://localhost:3001
  REST API:     http://localhost:3001
  Daimons:      5 registered
  Active:       5
  [●] thoth      | research.*
  [●] ptah       | development.*
  [●] seshat     | system.*
  [●] maat       | philosophy.*
  [●] anpu       | daimon_mgmt.*
```

## 2. Verify via REST API

```powershell
# Health check
curl http://localhost:3001/health

# List all Daimons
curl http://localhost:3001/daimons

# See duty assignments
curl http://localhost:3001/duties

# Check a specific Daimon
curl http://localhost:3001/daimons/thoth
```

## 3. Publish Your First Event

```powershell
# Send a research query to Thoth
curl -X POST http://localhost:3001/events/publish `
  -H "Content-Type: application/json" `
  -d '{"type":"research.query","data":{"query":"Enochian Aethyrs","depth":"deep"}}'
```

Expected response:
```json
{
  "status": "processed",
  "eventId": "evt-...",
  "handlers": 1,
  "results": [{"status":"ok","daimon":"thoth","result":{"status":"accepted"}}]
}
```

## 4. Open the Dashboard

```powershell
cd C:\Ilium\frontend
npm start
```

Open `http://localhost:3000` in your browser. You should see:
- Green connection dot (WebSocket connected)
- 5 Daimon badges in the header (color-coded)
- Workflow Canvas with agent nodes

## 5. Activate/Deactivate a Daimon

```powershell
# Deactivate Thoth
curl -X POST http://localhost:3001/daimons/thoth/deactivate

# Reactivate
curl -X POST http://localhost:3001/daimons/thoth/activate
```

## 6. Check the Python Bridge

```powershell
cd C:\Ilium\helos
python -c "
from helos.event_bridge import get_bridge
b = get_bridge(port=3001)
b.connect()
print('Connected:', b.connected)
print('Daimons:', len(b.get_all_daimons()))
print('Thoth:', b.get_daimon_status('thoth')['name'])
"
```

## What's Next?

- [Architecture Overview](architecture/overview.md) — understand the full system
- [Development Guide](guides/development.md) — coding standards and backlog
- [Daimon System](architecture/daimon-system.md) — Spirit/Soul/Body anatomy
- [API Reference](architecture/event-system.md) — all event types and endpoints
