/**
 * Daimon — The Agent-Profile Unit with Three-Component Anatomy
 *
 * Spirit: Tells Helos how to initialize this Daimon (boot instructions,
 *          model preference, initialization hooks)
 *
 * Soul:   Persistent self-dialogue, memory scope, personality, self-evolution
 *         rules, opinion maps, growth pathways
 *
 * Body:   Connectors, skills, tools, and handled duties (event subscriptions)
 */

const { EventEmitter } = require('events');
const { DAIMON_EVENTS, DutyRegistry } = require('./daimon-events');

// ── Spirit ─────────────────────────────────────────────────────────────
// Configuration that tells the system HOW to initialize this Daimon.
// Read-only after creation.  Contains no runtime state.

class DaimonSpirit {
  constructor({ name, version = '1.0.0', model = null, initHooks = [],
                persona = null, affinity = [], provider = null }) {
    this.name       = name;
    this.version    = version;
    this.model      = model;          // Preferred model (e.g. 'nemotron-3-super-free')
    this.provider   = provider;       // 'nvidia', 'openrouter', 'ollama', etc.
    this.persona    = persona;        // Name of persona to don on init
    this.affinity   = affinity;       // ['research', 'writing', ...]
    this.initHooks  = initHooks;      // Functions to run during initialization
  }
}

// ── Soul ───────────────────────────────────────────────────────────────
// The evolving, persistent identity of the Daimon.
// Contains memory, personality traits, self-dialogue journal, opinion maps.

class DaimonSoul {
  constructor({ daimonName, traits = [], voice = '',
                memoryScope = 'daimon', selfEvolution = true }) {
    this.daimonName     = daimonName;
    this.traits         = traits;           // e.g. ['meticulous', 'curious', 'patient']
    this.voice           = voice;            // Description of communication style
    this.memoryScope    = memoryScope;      // 'daimon' | 'global' | 'system'
    this.selfEvolution  = selfEvolution;    // Whether this Daimon can modify itself

    // Persistent self-dialogue journal
    this.dialogue = [];   // [{timestamp, type: 'reflection'|'opinion'|'growth', content}]

    // Evolving opinion maps: topic → {stance, confidence, lastUpdated}
    this.opinionMaps = new Map();

    // Growth pathways: tracked skills this Daimon is developing
    this.growthPathways = new Map();  // skill → {level, progress, milestonesReached: []}

    // Connections to other Daimons
    this.connections = new Map();  // daimonName → {strength, type: 'collaborates'|'reports'|'advises'}

    // Perception of own duties and offices
    this.selfPerception = {
      duties: [],         // What duties I believe I hold
      offices: [],        // My role titles
      skillInventory: [], // Skills I believe I possess
      responsibilities: [], // What I believe I'm responsible for
    };
  }

  /**
   * Add a self-dialogue entry.
   */
  reflect(type, content) {
    this.dialogue.push({
      timestamp: new Date().toISOString(),
      type,
      content,
    });
    // Keep only last 200 entries in memory
    if (this.dialogue.length > 200) {
      this.dialogue = this.dialogue.slice(-200);
    }
  }

  /**
   * Update or create an opinion on a topic.
   */
  setOpinion(topic, stance, confidence = 0.5) {
    this.opinionMaps.set(topic, {
      stance,
      confidence: Math.max(0, Math.min(1, confidence)),
      lastUpdated: new Date().toISOString(),
    });
  }

  /**
   * Track progress on a skill.
   */
  growSkill(skill, progressDelta = 0.1, milestone = null) {
    if (!this.growthPathways.has(skill)) {
      this.growthPathways.set(skill, { level: 0, progress: 0, milestonesReached: [] });
    }
    const sp = this.growthPathways.get(skill);
    sp.progress = Math.min(1, sp.progress + progressDelta);
    if (sp.progress >= 1) {
      sp.level += 1;
      sp.progress = 0;
    }
    if (milestone) {
      sp.milestonesReached.push({ milestone, at: new Date().toISOString() });
    }
  }

  /**
   * Form / strengthen a connection with another Daimon.
   */
  connect(daimonName, type = 'collaborates', strength = 0.5) {
    const existing = this.connections.get(daimonName) || { strength: 0, type };
    existing.strength = Math.min(1, existing.strength + strength);
    existing.type = type;
    this.connections.set(daimonName, existing);
  }

  /**
   * Serialize for context injection (what another Daimon sees).
   */
  toContextSummary() {
    return {
      name: this.daimonName,
      traits: this.traits,
      voice: this.voice,
      opinionsTopicCount: this.opinionMaps.size,
      skillCount: this.growthPathways.size,
      connectionCount: this.connections.size,
      recentDialogue: this.dialogue.slice(-5).map(d => ({
        type: d.type,
        preview: d.content.substring(0, 80),
      })),
      selfPerception: this.selfPerception,
    };
  }
}

// ── Body ───────────────────────────────────────────────────────────────
// The working machinery: event handlers, tool invocations, duty fulfillment.

class DaimonBody {
  constructor({ daimonName, handlers = {}, tools = [], duties = [] }) {
    this.daimonName = daimonName;
    this.handlers   = handlers;   // Map<eventType, handlerFn>
    this.tools      = tools;      // Tool names this Daimon can invoke
    this.duties     = duties;     // Event patterns this Daimon is registered for

    // Runtime stats
    this.stats = {
      eventsHandled: 0,
      eventsFailed:  0,
      lastEventAt:   null,
      lastErrorAt:   null,
      lastError:     null,
    };
  }

  /**
   * Handle an event.  Returns a result or throws.
   */
  async handle(eventType, eventData, eventContext) {
    const handler = this.handlers[eventType];
    if (!handler) {
      throw new Error(`Daimon "${this.daimonName}" has no handler for "${eventType}"`);
    }
    try {
      this.stats.eventsHandled++;
      this.stats.lastEventAt = new Date().toISOString();
      return await handler(eventData, eventContext);
    } catch (err) {
      this.stats.eventsFailed++;
      this.stats.lastErrorAt = new Date().toISOString();
      this.stats.lastError = err.message;
      throw err;
    }
  }
}

// ── Daimon (Composite) ─────────────────────────────────────────────────

class Daimon extends EventEmitter {
  constructor({ spirit, soul, body }) {
    super();
    this.spirit  = new DaimonSpirit(spirit);
    this.soul    = new DaimonSoul(soul);
    this.body    = new DaimonBody(body);
    this._active = false;
    this._initializedAt = null;
  }

  get name()        { return this.spirit.name; }
  get version()     { return this.spirit.version; }
  get model()       { return this.spirit.model; }
  get provider()    { return this.spirit.provider; }
  get persona()     { return this.spirit.persona; }
  get affinity()    { return this.spirit.affinity; }
  get traits()      { return this.soul.traits; }
  get active()      { return this._active; }
  get stats()       { return { ...this.body.stats }; }

  /**
   * Initialize the Daimon — run Spirit init hooks, don persona, register duties.
   */
  async initialize(dutyRegistry) {
    console.log(`[Daimon] Initializing "${this.name}" v${this.version}...`);

    // Run Spirit init hooks
    for (const hook of (this.spirit.initHooks || [])) {
      try {
        await hook(this);
      } catch (err) {
        console.error(`[Daimon] Init hook failed for "${this.name}":`, err.message);
      }
    }

    // Self-dialogue: record initialization
    this.soul.reflect('reflection',
      `${this.name} initialized. Traits: ${this.traits.join(', ')}. ` +
      `Duties: ${this.body.duties.join(', ')}.`);

    // Register all duties in the duty registry
    if (dutyRegistry) {
      for (const duty of this.body.duties) {
        dutyRegistry.register(this.name, duty);
      }
    }

    this._initializedAt = new Date().toISOString();
    this.emit(DAIMON_EVENTS.DAIMON_INITIALIZED, { daimon: this.name });
    console.log(`[Daimon] "${this.name}" initialized successfully.`);
    return this;
  }

  /**
   * Activate this Daimon for event processing.
   */
  activate() {
    this._active = true;
    this.soul.reflect('reflection', `${this.name} activated and ready for duties.`);
    this.emit(DAIMON_EVENTS.DAIMON_ACTIVATED, { daimon: this.name });
    console.log(`[Daimon] "${this.name}" activated.`);
  }

  /**
   * Deactivate — stop processing events but keep state.
   */
  deactivate() {
    this._active = false;
    this.soul.reflect('reflection', `${this.name} deactivated.`);
    this.emit(DAIMON_EVENTS.DAIMON_DEACTIVATED, { daimon: this.name });
    console.log(`[Daimon] "${this.name}" deactivated.`);
  }

  /**
   * Handle an event routed to this Daimon by the duty registry.
   */
  async handleEvent(eventType, eventData, eventContext) {
    if (!this._active) {
      console.warn(`[Daimon] "${this.name}" received event "${eventType}" but is inactive.`);
      return { status: 'inactive', daimon: this.name };
    }

    try {
      const result = await this.body.handle(eventType, eventData, eventContext);
      // Self-reflection on successful handling
      if (this.soul.selfEvolution) {
        this.soul.growSkill(eventType, 0.02);
      }
      return { status: 'ok', daimon: this.name, result };
    } catch (err) {
      this.soul.reflect('reflection',
        `Failed to handle "${eventType}": ${err.message}`);
      this.emit(DAIMON_EVENTS.DAIMON_ERROR, { daimon: this.name, error: err.message });
      return { status: 'error', daimon: this.name, error: err.message };
    }
  }

  /**
   * Send a message to another Daimon.
   */
  messageTo(targetDaimonName, content, type = 'info') {
    this.soul.connect(targetDaimonName, 'collaborates', 0.05);
    this.emit(DAIMON_EVENTS.DAIMON_MESSAGE, {
      from: this.name,
      to: targetDaimonName,
      type,
      content,
    });
  }

  /**
   * Get a full status snapshot.
   */
  getStatus() {
    return {
      name:       this.name,
      version:    this.version,
      model:      this.model,
      provider:   this.provider,
      persona:    this.persona,
      traits:     this.traits,
      affinity:   this.affinity,
      active:     this._active,
      initializedAt: this._initializedAt,
      duties:     this.body.duties,
      stats:      this.body.stats,
      soul: {
        dialogueEntries: this.soul.dialogue.length,
        opinions: this.soul.opinionMaps.size,
        skills: this.soul.growthPathways.size,
        connections: this.soul.connections.size,
      },
    };
  }

  /**
   * Serialize for persistence.
   */
  toJSON() {
    return {
      spirit: {
        name:      this.spirit.name,
        version:   this.spirit.version,
        model:     this.spirit.model,
        provider:  this.spirit.provider,
        persona:   this.spirit.persona,
        affinity:  this.spirit.affinity,
      },
      soul: {
        traits:          this.soul.traits,
        voice:           this.soul.voice,
        dialogue:        this.soul.dialogue,
        opinionMaps:     Object.fromEntries(this.soul.opinionMaps),
        growthPathways:  Object.fromEntries(this.soul.growthPathways),
        connections:     Object.fromEntries(this.soul.connections),
        selfPerception:  this.soul.selfPerception,
      },
      body: {
        duties: this.body.duties,
        tools:  this.body.tools,
        stats:  this.body.stats,
      },
      active:        this._active,
      initializedAt: this._initializedAt,
    };
  }
}

module.exports = {
  Daimon,
  DaimonSpirit,
  DaimonSoul,
  DaimonBody,
};
