/**
 * Daimon Event Bus Server
 *
 * Extends the AG-UI event bus with:
 * - Daimon lifecycle management (register, activate, deactivate)
 * - Duty-based event routing (events → Daimons that handle them)
 * - Daimon-to-Daimon messaging
 * - REST API for Daimon management
 * - WebSocket stream of Daimon events to frontend dashboard
 *
 * Reuses the existing AG-UI WebSocket transport on port 3001.
 * Adds REST endpoints on the same HTTP server.
 */

const http = require('http');
const { WebSocketServer } = require('ws');
const url = require('url');
const cors = require('cors');
const express = require('express');

const { DutyRegistry, DAIMON_EVENTS, EVENT_CATEGORIES, getDefaultDuties } = require('./daimon-events');
const { Daimon } = require('./daimon');

// ── Daimon Event Bus ───────────────────────────────────────────────────

class DaimonEventBus {
  constructor(port = 3001) {
    this.port = port;
    this.app = express();
    this.server = null;
    this.wss = null;

    // Daimon registry
    this.daimons = new Map();       // name → Daimon
    this.dutyRegistry = new DutyRegistry();

    // Client connections (same as AG-UI)
    this.clients = new Map();       // clientId → { ws, subscriptions }
    this.clientIdCounter = 0;

    // Event history
    this.eventHistory = [];         // All events (sliding window)
    this.HISTORY_LIMIT = 500;

    this._setupExpress();
  }

  _setupExpress() {
    this.app.use(cors());
    this.app.use(express.json());

    // ── Health & Status ───────────────────────────────────────────────
    this.app.get('/health', (req, res) => {
      res.json({
        status: 'healthy',
        service: 'daimon-event-bus',
        port: this.port,
        daimons: this.daimons.size,
        activeDaimons: [...this.daimons.values()].filter(d => d.active).length,
        connectedClients: this.clients.size,
        eventsProcessed: this.eventHistory.length,
        timestamp: new Date().toISOString(),
      });
    });

    this.app.get('/status', (req, res) => {
      res.json({
        daimons: [...this.daimons.values()].map(d => d.getStatus()),
        duties: [...this.dutyRegistry._duties.entries()].reduce((acc, [k, v]) => {
          acc[k] = [...v]; return acc;
        }, {}),
        eventTypes: Object.keys(EVENT_CATEGORIES),
      });
    });

    // ── Daimon Management ─────────────────────────────────────────────
    this.app.post('/daimons/register', async (req, res) => {
      try {
        const { spirit, soul, body } = req.body;
        if (!spirit || !spirit.name) {
          return res.status(400).json({ error: 'Daimon spirit with name is required' });
        }
        if (this.daimons.has(spirit.name)) {
          return res.status(409).json({ error: `Daimon "${spirit.name}" already exists` });
        }
        const daimon = new Daimon({ spirit, soul: soul || {}, body: body || {} });
        await daimon.initialize(this.dutyRegistry);
        this.daimons.set(daimon.name, daimon);

        // Forward Daimon events to WebSocket clients
        this._wireDaimonEvents(daimon);

        this._broadcast({ type: DAIMON_EVENTS.DAIMON_INITIALIZED, daimon: daimon.name });
        res.json({ status: 'registered', daimon: daimon.getStatus() });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    this.app.post('/daimons/:name/activate', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      daimon.activate();
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_ACTIVATED, daimon: daimon.name });
      res.json({ status: 'active', daimon: daimon.getStatus() });
    });

    this.app.post('/daimons/:name/deactivate', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      daimon.deactivate();
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_DEACTIVATED, daimon: daimon.name });
      res.json({ status: 'inactive', daimon: daimon.getStatus() });
    });

    this.app.get('/daimons', (req, res) => {
      res.json([...this.daimons.values()].map(d => d.getStatus()));
    });

    this.app.get('/daimons/:name', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      res.json(daimon.getStatus());
    });

    this.app.get('/daimons/:name/soul', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      res.json(daimon.soul.toContextSummary());
    });

    this.app.delete('/daimons/:name', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      // Revoke all duties
      const duties = this.dutyRegistry.getDuties(daimon.name);
      for (const duty of duties) {
        this.dutyRegistry.revoke(daimon.name, duty);
      }
      daimon.deactivate();
      this.daimons.delete(daimon.name);
      this._broadcast({ type: 'daimon.decommissioned', daimon: daimon.name });
      res.json({ status: 'decommissioned' });
    });

    // ── Duty Management ───────────────────────────────────────────────
    this.app.post('/duties/register', (req, res) => {
      const { daimonName, eventPattern } = req.body;
      if (!daimonName || !eventPattern) {
        return res.status(400).json({ error: 'daimonName and eventPattern are required' });
      }
      if (!this.daimons.has(daimonName)) {
        return res.status(404).json({ error: `Daimon "${daimonName}" not found` });
      }
      // Check for conflicts: is another Daimon already handling this exact event?
      const existingHandlers = this.dutyRegistry.resolve(eventPattern);
      const conflict = existingHandlers.filter(h => h !== daimonName);
      this.dutyRegistry.register(daimonName, eventPattern);
      // Update Daimon's body duties
      const d = this.daimons.get(daimonName);
      if (!d.body.duties.includes(eventPattern)) d.body.duties.push(eventPattern);
      if (!d.soul.selfPerception.duties.includes(eventPattern)) d.soul.selfPerception.duties.push(eventPattern);

      const result = { status: 'registered', daimon: daimonName, pattern: eventPattern };
      if (conflict.length > 0) {
        result.warning = `Other Daimon(s) also handle "${eventPattern}": ${conflict.join(', ')}`;
      }
      this._broadcast({ type: DAIMON_EVENTS.DUTY_REGISTERED, ...result });
      res.json(result);
    });

    this.app.get('/duties', (req, res) => {
      const duties = {};
      for (const daimon of this.daimons.values()) {
        duties[daimon.name] = this.dutyRegistry.getDuties(daimon.name);
      }
      res.json(duties);
    });

    this.app.get('/duties/resolve/:eventType', (req, res) => {
      const eventType = req.params.eventType;
      const handlers = this.dutyRegistry.resolve(eventType);
      res.json({ eventType, handlers });
    });

    // ── Event Publishing (entry point for all events) ─────────────────
    this.app.post('/events/publish', async (req, res) => {
      try {
        const event = req.body;
        if (!event.type) {
          return res.status(400).json({ error: 'Event must have a type field' });
        }
        const result = await this.processEvent(event);
        res.json(result);
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // ── Daimon-to-Daimon Messaging ────────────────────────────────────
    this.app.post('/daimons/:name/message', (req, res) => {
      const daimon = this.daimons.get(req.params.name);
      if (!daimon) return res.status(404).json({ error: `Daimon "${req.params.name}" not found` });
      const { target, content, type = 'info' } = req.body;
      if (!target || !content) {
        return res.status(400).json({ error: 'target and content are required' });
      }
      daimon.messageTo(target, content, type);
      res.json({ status: 'sent', from: daimon.name, to: target, type });
    });

    // ── Memory API ────────────────────────────────────────────────────
    // Memory health check
    this.app.get('/api/memory/health', (req, res) => {
      res.json({
        status: 'ok',
        service: 'memory-module',
        working: this._memWorking || 0,
        shortTerm: this._memShort || 0,
        timestamp: new Date().toISOString(),
      });
    });

    // Daimon Soul persist
    this.app.post('/api/memory/daimon', (req, res) => {
      try {
        const { name, action, soul } = req.body;
        if (!name || !action) {
          return res.status(400).json({ error: 'name and action required' });
        }

        const daimon = this.daimons.get(name);

        if (action === 'persist') {
          // Persist soul state (store in server-side cache; Python bridge handles disk)
          if (!this._memSoulStore) this._memSoulStore = {};
          this._memSoulStore[name] = soul;
          // Also update the live daimon if it exists
          if (daimon && soul) {
            if (soul.dialogue) daimon.soul.dialogue = soul.dialogue;
            if (soul.opinionMaps) daimon.soul.opinionMaps = new Map(Object.entries(soul.opinionMaps || {}));
          }
          res.json({ status: 'persisted', daimon: name });
        } else if (action === 'restore') {
          const stored = this._memSoulStore ? this._memSoulStore[name] : null;
          if (stored) {
            res.json({ status: 'restored', soul: stored });
          } else {
            res.json({ status: 'not_found', soul: null });
          }
        } else {
          res.status(400).json({ error: `Unknown action: ${action}` });
        }
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // Memory store (for event-sourced memory operations)
    this.app.post('/api/memory/store', (req, res) => {
      try {
        const { content, tier = 'working', source = 'system', tags = [] } = req.body;
        if (!content) return res.status(400).json({ error: 'content required' });

        // Track in server-side counters
        if (tier === 'working') this._memWorking = (this._memWorking || 0) + 1;
        if (tier === 'short') this._memShort = (this._memShort || 0) + 1;

        res.json({ status: 'stored', tier, source });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // ── Helen Profile API ─────────────────────────────────────────────
    this.app.get('/api/helen_profile', (req, res) => {
      // Return cached profile (updated by Python bridge)
      res.json(this._helenProfile || {
        current_focus_areas: [],
        top_topics: [],
        research_interests: [],
        total_interactions: 0,
        recommendation_acceptance_rate: 0.5,
      });
    });

    this.app.post('/api/helen/interaction', (req, res) => {
      try {
        const { category, topic, accepted } = req.body;
        // Store interaction (Python bridge will process)
        if (!this._helenInteractions) this._helenInteractions = [];
        this._helenInteractions.push({ category, topic, accepted, timestamp: new Date().toISOString() });
        res.json({ status: 'recorded' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // ── Monitoring API ─────────────────────────────────────────────────
    this.app.get('/api/monitoring/report', (req, res) => {
      res.json(this._monitoringReport || {
        generated_at: new Date().toISOString(),
        system_health: 'unknown',
        health_score: 0.5,
        metrics_summary: {},
        pain_points: [],
        improvements: [],
      });
    });

    this.app.post('/api/monitoring/update', (req, res) => {
      try {
        if (req.body.report) this._monitoringReport = req.body.report;
        res.json({ status: 'updated' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // ── Recommendations API ────────────────────────────────────────────
    this.app.get('/api/recommendations', (req, res) => {
      res.json(this._recommendations || { projects: [], research: [] });
    });

    this.app.post('/api/recommendations/update', (req, res) => {
      try {
        if (req.body.recommendations) this._recommendations = req.body.recommendations;
        res.json({ status: 'updated' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    // ── Language API ───────────────────────────────────────────────────
    this.app.post('/api/language/style', (req, res) => {
      try {
        const { text, daimon, mode } = req.body;
        // Forward to Python bridge for actual processing
        res.json({ styled: text, daimon: daimon || 'thoth', mode: mode || 'helen_dialogue' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    this.app.post('/api/language/translate', (req, res) => {
      try {
        const { text, target, source } = req.body;
        res.json({ translated: text, target: target || 'en' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });

    this.app.post('/api/language/report', (req, res) => {
      try {
        const { data, format, daimon } = req.body;
        res.json({ report: '', format: format || 'academic', daimon: daimon || 'thoth' });
      } catch (err) {
        res.status(500).json({ error: err.message });
      }
    });
  }

  /**
   * Process an event: record it, route to Daimons via duty registry, broadcast to clients.
   */
  async processEvent(event) {
    // Enrich event
    const enriched = {
      ...event,
      timestamp: event.timestamp || new Date().toISOString(),
      id: event.id || `evt-${Date.now()}-${Math.random().toString(36).substr(2, 6)}`,
    };

    // Record in history
    this.eventHistory.push(enriched);
    if (this.eventHistory.length > this.HISTORY_LIMIT) {
      this.eventHistory = this.eventHistory.slice(-this.HISTORY_LIMIT);
    }

    // Find Daimons that handle this event type
    const handlers = this.dutyRegistry.resolve(enriched.type);

    // Dispatch to each handler Daimon
    const results = [];
    for (const daimonName of handlers) {
      const daimon = this.daimons.get(daimonName);
      if (!daimon) continue;

      const eventContext = {
        publishedBy: enriched.source || 'system',
        correlationId: enriched.correlationId || enriched.id,
        timestamp: enriched.timestamp,
      };

      const result = await daimon.handleEvent(enriched.type, enriched.data || {}, eventContext);
      results.push(result);

      // Emit duty-dispatched event
      const dispatchEvent = {
        type: DAIMON_EVENTS.DUTY_DISPATCHED,
        timestamp: new Date().toISOString(),
        eventType: enriched.type,
        daimon: daimonName,
        result: result.status,
      };
      this._broadcast(dispatchEvent);
    }

    // Also broadcast the original event to all WebSocket clients (AG-UI compatibility)
    this._broadcast(enriched);

    return {
      status: 'processed',
      eventId: enriched.id,
      handlers: handlers.length,
      results,
    };
  }

  /**
   * Wire up a Daimon's internal events to broadcast to WebSocket clients.
   */
  _wireDaimonEvents(daimon) {
    daimon.on(DAIMON_EVENTS.DAIMON_INITIALIZED, (data) => {
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_INITIALIZED, ...data, timestamp: new Date().toISOString() });
    });
    daimon.on(DAIMON_EVENTS.DAIMON_ACTIVATED, (data) => {
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_ACTIVATED, ...data, timestamp: new Date().toISOString() });
    });
    daimon.on(DAIMON_EVENTS.DAIMON_DEACTIVATED, (data) => {
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_DEACTIVATED, ...data, timestamp: new Date().toISOString() });
    });
    daimon.on(DAIMON_EVENTS.DAIMON_ERROR, (data) => {
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_ERROR, ...data, timestamp: new Date().toISOString() });
    });
    daimon.on(DAIMON_EVENTS.DAIMON_MESSAGE, (data) => {
      this._broadcast({ type: DAIMON_EVENTS.DAIMON_MESSAGE, ...data, timestamp: new Date().toISOString() });
    });
  }

  /**
   * Broadcast a message to all connected WebSocket clients.
   */
  _broadcast(data) {
    const message = JSON.stringify(data);
    for (const [clientId, client] of this.clients) {
      if (client.ws.readyState === 1) { // WebSocket.OPEN
        client.ws.send(message);
      }
    }
  }

  // ── Server Lifecycle ─────────────────────────────────────────────────

  async start() {
    return new Promise((resolve, reject) => {
      this.server = http.createServer(this.app);

      // WebSocket server for real-time frontend updates
      this.wss = new WebSocketServer({ server: this.server });

      this.wss.on('connection', (ws, req) => {
        const clientId = `client_${++this.clientIdCounter}`;
        this.clients.set(clientId, { ws, subscriptions: [] });

        console.log(`[DaimonEventBus] Client connected: ${clientId}`);

        // Send welcome + current state
        ws.send(JSON.stringify({
          type: 'connection.ack',
          clientId,
          service: 'daimon-event-bus',
          timestamp: new Date().toISOString(),
          daimons: [...this.daimons.values()].map(d => d.getStatus()),
        }));

        ws.on('message', (raw) => {
          try {
            const msg = JSON.parse(raw);
            this._handleClientMessage(clientId, ws, msg);
          } catch (err) {
            ws.send(JSON.stringify({ type: 'error', message: 'Invalid JSON' }));
          }
        });

        ws.on('close', () => {
          this.clients.delete(clientId);
          console.log(`[DaimonEventBus] Client disconnected: ${clientId}`);
        });

        ws.on('error', (err) => {
          console.error(`[DaimonEventBus] WebSocket error for ${clientId}:`, err.message);
          this.clients.delete(clientId);
        });
      });

      this.server.listen(this.port, () => {
        console.log(`[DaimonEventBus] Server listening on port ${this.port}`);
        console.log(`[DaimonEventBus] WebSocket: ws://localhost:${this.port}`);
        console.log(`[DaimonEventBus] REST API: http://localhost:${this.port}`);
        resolve();
      });

      this.server.on('error', reject);
    });
  }

  async stop() {
    return new Promise((resolve) => {
      for (const [name, daimon] of this.daimons) {
        daimon.deactivate();
      }
      this.wss.close();
      this.server.close(() => {
        console.log('[DaimonEventBus] Stopped.');
        resolve();
      });
    });
  }

  _handleClientMessage(clientId, ws, msg) {
    switch (msg.type) {
      case 'ping':
        ws.send(JSON.stringify({ type: 'pong', timestamp: new Date().toISOString() }));
        break;
      case 'subscribe':
        const client = this.clients.get(clientId);
        if (client) client.subscriptions = msg.eventTypes || [];
        break;
      case 'get_daimons':
        ws.send(JSON.stringify({
          type: 'daimons.list',
          daimons: [...this.daimons.values()].map(d => d.getStatus()),
        }));
        break;
      case 'get_duties':
        ws.send(JSON.stringify({
          type: 'duties.list',
          duties: [...this.dutyRegistry._duties.entries()].reduce((acc, [k, v]) => {
            acc[k] = [...v]; return acc;
          }, {}),
        }));
        break;
      default:
        ws.send(JSON.stringify({ type: 'error', message: `Unknown message type: ${msg.type}` }));
    }
  }
}

module.exports = { DaimonEventBus };
