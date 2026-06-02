/**
 * Daimon System Bootstrap
 *
 * Creates and initializes the five initial Daimons, registers them with
 * the Duty Registry, and starts the Daimon Event Bus server.
 *
 * Memory integration:
 *   - On init: restore Daimon Soul from disk (memory module)
 *   - On shutdown: persist all Daimon Souls to disk
 *   - Memory events wired to event bus for audit trail
 */

const { DaimonEventBus } = require('./daimon-server');
const { createInitialDaimons } = require('./daimons');
const { DAIMON_EVENTS } = require('./daimon-events');

let _bus = null;
let _daimons = null;
let _memoryIntegration = null; // { restoreDaimon, persistDaimon, persistAll }

async function boot(port = 3001, activateAll = true) {
  console.log('═══════════════════════════════════════════════════');
  console.log('  Daimon System Bootstrap');
  console.log('═══════════════════════════════════════════════════');

  // Create the event bus
  _bus = new DaimonEventBus(port);
  await _bus.start();

  // Create the five initial Daimons
  _daimons = createInitialDaimons();

  // Initialize Memory Integration (if Python bridge available)
  try {
    // The Python bridge provides memory operations via HTTP
    // If the bridge is not running, memory operations are skipped gracefully
    const http = require('http');
    const memCheck = await new Promise((resolve) => {
      const req = http.request({
        hostname: 'localhost', port: 3001,
        path: '/api/memory/health', method: 'GET', timeout: 2000,
      }, (res) => {
        let d = '';
        res.on('data', c => d += c);
        res.on('end', () => resolve({ ok: true, data: d }));
      });
      req.on('error', () => resolve({ ok: false }));
      req.on('timeout', () => { req.destroy(); resolve({ ok: false }); });
      req.end();
    });

    if (memCheck.ok) {
      console.log('[Bootstrap] Memory Module bridge detected');
      _memoryIntegration = {
        restoreDaimon: async (name, soul) => {
          return new Promise((resolve) => {
            const body = JSON.stringify({ name, action: 'restore' });
            const req = http.request({
              hostname: 'localhost', port: 3001,
              path: '/api/memory/daimon', method: 'POST',
              headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
              timeout: 5000,
            }, (res) => {
              let d = '';
              res.on('data', c => d += c);
              res.on('end', () => {
                try { resolve(JSON.parse(d)); } catch { resolve(null); }
              });
            });
            req.on('error', () => resolve(null));
            req.on('timeout', () => { req.destroy(); resolve(null); });
            req.write(body);
            req.end();
          });
        },
        persistDaimon: async (name, soulState) => {
          return new Promise((resolve) => {
            const body = JSON.stringify({ name, action: 'persist', soul: soulState });
            const req = http.request({
              hostname: 'localhost', port: 3001,
              path: '/api/memory/daimon', method: 'POST',
              headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
              timeout: 5000,
            }, (res) => {
              let d = '';
              res.on('data', c => d += c);
              res.on('end', () => resolve(d));
            });
            req.on('error', () => resolve(null));
            req.on('timeout', () => { req.destroy(); resolve(null); });
            req.write(body);
            req.end();
          });
        },
        persistAll: async (daimonsMap) => {
          const results = {};
          for (const [name, daimon] of daimonsMap) {
            try {
              const soulState = daimon.toJSON ? daimon.toJSON() : null;
              if (soulState) {
                results[name] = await _memoryIntegration.persistDaimon(name, soulState);
              }
            } catch (err) {
              console.error(`[Memory] Failed to persist [${name}]:`, err.message);
              results[name] = null;
            }
          }
          return results;
        },
      };
    }
  } catch (e) {
    // Memory bridge not available — run without persistence
    _memoryIntegration = null;
  }

  // Initialize each Daimon (registers duties, runs init hooks, restores soul)
  for (const [name, daimon] of Object.entries(_daimons)) {
    try {
      // Restore soul state from memory module (if available)
      if (_memoryIntegration) {
        const restored = await _memoryIntegration.restoreDaimon(name, daimon.soul);
        if (restored && restored.soul) {
          // Apply restored state to daimon soul
          const s = restored.soul;
          if (s.dialogue) daimon.soul.dialogue = s.dialogue.slice(-50);
          if (s.opinionMaps) daimon.soul.opinionMaps = new Map(Object.entries(s.opinionMaps));
          if (s.growthPathways) daimon.soul.growthPathways = new Map(Object.entries(s.growthPathways));
          if (s.connections) daimon.soul.connections = new Map(Object.entries(s.connections));
          if (s.selfPerception) daimon.soul.selfPerception = s.selfPerception;
          daimon.soul.reflect('reflection',
            `${name} soul restored from memory. ${daimon.soul.dialogue.length} entries.`);
        }
      }

      daimon.initialize(_bus.dutyRegistry);
      _bus.daimons.set(name, daimon);
      _bus._wireDaimonEvents(daimon);
      if (activateAll) daimon.activate();
    } catch (err) {
      console.error(`[Bootstrap] Failed to initialize "${name}":`, err.message);
    }
  }

  console.log('───────────────────────────────────────────────────');
  console.log(`  Event Bus:    ws://localhost:${port}`);
  console.log(`  REST API:     http://localhost:${port}`);
  console.log(`  Daimons:      ${_bus.daimons.size} registered`);
  console.log(`  Active:       ${[..._bus.daimons.values()].filter(d => d.active).length}`);
  console.log(`  Memory:       ${_memoryIntegration ? 'connected' : 'offline'}`);
  console.log('───────────────────────────────────────────────────');

  // Print status
  for (const daimon of _bus.daimons.values()) {
    const s = daimon.getStatus();
    console.log(`  [${s.active ? '●' : '○'}] ${s.name.padEnd(10)} | ${s.duties.join(', ')} | soul: ${s.soul.dialogueEntries} entries`);
  }
  console.log('═══════════════════════════════════════════════════');

  return { bus: _bus, daimons: _daimons };
}

async function shutdown() {
  console.log('[Shutdown] Persisting Daimon souls...');

  // Persist all Daimon souls before shutting down
  if (_memoryIntegration && _daimons) {
    try {
      const results = await _memoryIntegration.persistAll(Object.entries(_daimons));
      const persisted = Object.values(results).filter(Boolean).length;
      console.log(`[Shutdown] Persisted ${persisted} Daimon souls`);
    } catch (err) {
      console.error('[Shutdown] Soul persistence failed:', err.message);
    }
  }

  // Deactivate all Daimons
  if (_daimons) {
    for (const daimon of Object.values(_daimons)) {
      try {
        if (daimon.active) daimon.deactivate();
      } catch (err) {
        // ignore
      }
    }
  }

  if (_bus) {
    await _bus.stop();
    _bus = null;
    _daimons = null;
  }
}

function getBus() { return _bus; }
function getDaimons() { return _daimons; }
function getMemoryIntegration() { return _memoryIntegration; }

// Allow running directly
if (require.main === module) {
  boot().catch(err => {
    console.error('Bootstrap failed:', err);
    process.exit(1);
  });

  process.on('SIGINT', async () => {
    console.log('\nShutting down Daimon system...');
    await shutdown();
    process.exit(0);
  });
}

module.exports = { boot, shutdown, getBus, getDaimons, getMemoryIntegration };
