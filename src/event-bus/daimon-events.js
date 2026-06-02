/**
 * Daimon Event Types and Duty Registry
 *
 * Extends the AG-UI event system with Daimon-specific events and
 * duty-based routing. Every Daimon declares Duties (event type patterns
 * it handles), and the event bus routes matching events to those Daimons.
 */

// ── Daimon Lifecycle Events ────────────────────────────────────────────
const DAIMON_EVENTS = {
  // Lifecycle
  DAIMON_INITIALIZED: 'daimon.initialized',
  DAIMON_ACTIVATED:   'daimon.activated',
  DAIMON_DEACTIVATED: 'daimon.deactivated',
  DAIMON_ERROR:       'daimon.error',

  // Duty routing
  DUTY_REGISTERED:    'duty.registered',
  DUTY_REVOKED:       'duty.revoked',
  DUTY_DISPATCHED:    'duty.dispatched',

  // Cross-Daimon communication
  DAIMON_MESSAGE:     'daimon.message',
  DAIMON_DELEGATION:  'daimon.delegation',
};

// ── System-Level Event Categories (map to Daimon Duties) ───────────────
//
// Each category is a namespace. Daimons register for specific categories
// or individual event types within them.
//
const EVENT_CATEGORIES = {
  // Research: web search, scraping, synthesis, knowledge graph, vault write
  RESEARCH: {
    prefix: 'research',
    events: [
      'research.query',         // New research query from Helen or system
      'research.gather',        // Gathering sources
      'research.scrape',        // Scraping a specific URL
      'research.synthesize',    // Synthesizing findings
      'research.ingest',        // Ingesting to knowledge graph
      'research.archive',       // Archiving to vault
      'research.report',        // Report written
      'research.reflect',       // Self-reflection on research quality
    ],
  },

  // Development: coding, planning, architecture, testing, refactoring
  DEVELOPMENT: {
    prefix: 'development',
    events: [
      'development.plan',       // Planning a development task
      'development.code',       // Code generation / modification
      'development.review',     // Code review
      'development.test',       // Testing
      'development.refactor',   // Refactoring
      'development.build',      // Build process
      'development.deploy',     // Deployment
      'development.maintain',   // Maintenance / health checks
    ],
  },

  // System Administration: providers, memory, monitoring, config
  SYSTEM_ADMIN: {
    prefix: 'system',
    events: [
      'system.health_check',    // System health check
      'system.memory_check',    // Memory tier status
      'system.provider_check',  // Model provider status
      'system.config_change',   // Configuration change
      'system.monitor',         // Monitoring tick
      'system.alert',           // System alert
      'system.backup',          // Backup operation
      'system.restore',          // Restore operation
    ],
  },

  // Philosophy / Maat: coherence, harmony, principle checks
  PHILOSOPHY: {
    prefix: 'philosophy',
    events: [
      'philosophy.coherence_check',    // System coherence evaluation
      'philosophy.harmony_check',      // Overall harmony evaluation
      'philosophy.principle_violation', // Something violated a principle
      'philosophy.guidance',           // Philosophical guidance to Helen
      'philosophy.audit',              // Full system audit against principles
    ],
  },

  // Daimon Management: creation, recommendation, evolution
  DAIMON_MGMT: {
    prefix: 'daimon_mgmt',
    events: [
      'daimon_mgmt.create_request',    // Request to create a new Daimon
      'daimon_mgmt.recommend',         // Recommend a new Daimon
      'daimon_mgmt.evolve',            // Request Daimon self-evolution
      'daimon_mgmt.merge',             // Merge two Daimons
      'daimon_mgmt.split',             // Split a Daimon
      'daimon_mgmt.decommission',      // Decommission a Daimon
    ],
  },
};

// Flatten all events into a single lookup
const ALL_DAIMON_EVENTS = new Map();
for (const [category, def] of Object.entries(EVENT_CATEGORIES)) {
  for (const event of def.events) {
    ALL_DAIMON_EVENTS.set(event, { category, prefix: def.prefix });
  }
}

// ── Duty Registry ───────────────────────────────────────────────────────
//
// Maps event types/patterns → Daimon names.  Wildcards supported:
//   'research.*'        → all research events
//   'development.code'  → specific event
//   '*'                 → all events (dangerous, use sparingly)
//

class DutyRegistry {
  constructor() {
    // Map<eventPattern, Set<daimonName>>
    this._duties = new Map();
    // Map<daimonName, Set<eventPattern>>
    this._daimonDuties = new Map();
  }

  /**
   * Register a duty: a Daimon claims responsibility for an event pattern.
   * @param {string} daimonName
   * @param {string} eventPattern  - event type or wildcard like 'research.*'
   */
  register(daimonName, eventPattern) {
    if (!this._duties.has(eventPattern)) {
      this._duties.set(eventPattern, new Set());
    }
    this._duties.get(eventPattern).add(daimonName);

    if (!this._daimonDuties.has(daimonName)) {
      this._daimonDuties.set(daimonName, new Set());
    }
    this._daimonDuties.get(daimonName).add(eventPattern);

    console.log(`[DutyRegistry] ${daimonName} registered for "${eventPattern}"`);
  }

  /**
   * Revoke a duty.
   */
  revoke(daimonName, eventPattern) {
    const handlers = this._duties.get(eventPattern);
    if (handlers) {
      handlers.delete(daimonName);
      if (handlers.size === 0) this._duties.delete(eventPattern);
    }
    const duties = this._daimonDuties.get(daimonName);
    if (duties) {
      duties.delete(eventPattern);
      if (duties.size === 0) this._daimonDuties.delete(daimonName);
    }
  }

  /**
   * Find all Daimons that should handle a given event type.
   * Checks exact matches, prefix wildcards, and global wildcard.
   */
  resolve(eventType) {
    const handlers = new Set();

    // Exact match
    if (this._duties.has(eventType)) {
      for (const d of this._duties.get(eventType)) handlers.add(d);
    }

    // Prefix wildcard: 'research.query' matches 'research.*'
    const dotIdx = eventType.lastIndexOf('.');
    if (dotIdx > 0) {
      const prefix = eventType.substring(0, dotIdx) + '.*';
      if (this._duties.has(prefix)) {
        for (const d of this._duties.get(prefix)) handlers.add(d);
      }
    }

    // Global wildcard
    if (this._duties.has('*')) {
      for (const d of this._duties.get('*')) handlers.add(d);
    }

    return [...handlers];
  }

  /**
   * Get all duties for a Daimon.
   */
  getDuties(daimonName) {
    return [...(this._daimonDuties.get(daimonName) || [])];
  }

  /**
   * Get full registry snapshot.
   */
  snapshot() {
    const duties = {};
    for (const [pattern, daimonSet] of this._duties) {
      duties[pattern] = [...daimonSet];
    }
    return duties;
  }

  /**
   * Clear all registrations (use when reloading Daimons).
   */
  clear() {
    this._duties.clear();
    this._daimonDuties.clear();
  }
}

// ── Default Duty Assignments ───────────────────────────────────────────
//
// These are the canonical first-run Daimon → Duty mappings.
// They're applied when no persisted configuration exists.
//

function getDefaultDuties() {
  return {
    // Thoth: all research events
    thoth: ['research.*'],

    // Ptah: all development events
    ptah: ['development.*'],

    // Seshat: system administration
    seshat: ['system.*'],

    // Maat: philosophy, plus wildcard to observe all events (read-only)
    maat: ['philosophy.*'],

    // Anpu: Daimon management
    anpu: ['daimon_mgmt.*'],
  };
}

// ── AG-UI Compatibility Events ─────────────────────────────────────────
// The Daimon Event Bus subsumes the AG-UI event bus. These types ensure
// backward compatibility with the existing frontend (WorkflowCanvas, etc.)

const AGUI_EVENTS = {
  // Lifecycle
  RUN_STARTED:   'run_started',
  RUN_FINISHED:  'run_finished',
  RUN_ERROR:     'run_error',

  // Text
  TEXT_MESSAGE_START:   'text_message_start',
  TEXT_MESSAGE_CONTENT:  'text_message_content',
  TEXT_MESSAGE_END:     'text_message_end',

  // Tool calls
  TOOL_CALL_START: 'tool_call_start',
  TOOL_CALL_ARGS:  'tool_call_args',
  TOOL_CALL_END:   'tool_call_end',

  // State
  STATE_SNAPSHOT: 'state_snapshot',
  STATE_DELTA:    'state_delta',

  // Custom
  STEP_STARTED:  'step_started',
  STEP_FINISHED: 'step_finished',
  CUSTOM:        'custom',
};

module.exports = {
  DAIMON_EVENTS,
  EVENT_CATEGORIES,
  ALL_DAIMON_EVENTS,
  AGUI_EVENTS,
  DutyRegistry,
  getDefaultDuties,
};
