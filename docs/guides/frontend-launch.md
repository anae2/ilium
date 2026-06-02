# Frontend Launch Protocol

> How to start the Ilium Frontend dashboard (Event Bus + React UI).

## Prerequisites

1. Node.js installed
2. `npm install` run in `C:\Ilium\`
3. `npm install` run in `C:\Ilium\frontend\`

## Method 1: Start Event Bus + Frontend Together

```powershell
# Terminal 1: Daimon Event Bus
cd C:\Ilium
node src/index.js

# Terminal 2: Frontend
cd C:\Ilium\frontend
npm start
```

## Method 2: Manual Launch (Debug)

```powershell
# Terminal 1: Start only the event bus
cd C:\Ilium\src\event-bus
node daimon-server.js

# Terminal 2: Start frontend
cd C:\Ilium\frontend
npm start
```

## Verification

After launching, verify both services:

1. **Check Event Bus** (port 3001):
   ```powershell
   curl http://localhost:3001/health
   ```
   Expected: `{"status":"healthy","daimons":5,...}`

2. **Check Frontend** (port 3000):
   Open browser to `http://localhost:3000`

3. **What You Should See**:
   - Header with "Ilium — Daimon System" title
   - Connection status dot (green = connected)
   - Daimon status bar with 5 color-coded badges (Thoth, Ptah, Seshat, Maat, Anpu)
   - Workflow Canvas with agent nodes
   - Notification Center
   - Real-time updates when events are published

## Troubleshooting

**"Loading UI..." indefinitely**:
1. Ensure Event Bus is running on port 3001 — UI waits for initial data
2. Clear browser cache or use Incognito mode
3. Check browser console (F12) for specific errors

**Connection status dot is red**:
1. Verify `node src/index.js` is running
2. Check `curl http://localhost:3001/health`
3. Check for port conflicts (another service on 3001)

**Daimons not appearing**:
1. Check `curl http://localhost:3001/daimons`
2. If empty, the Event Bus may not have completed initialization
3. Restart the Event Bus

## Port Map

| Port | Service | Protocol |
|------|---------|----------|
| 3000 | Frontend (React) | HTTP |
| 3001 | Daimon Event Bus | HTTP + WebSocket |

## Dependencies

- The UI depends on the Event Bus for real-time data
- Both services must be running for full functionality
- The Event Bus auto-creates and activates all 5 Daimons on startup
