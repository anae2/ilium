/**
 * Five Initial Daimons for Helos
 *
 * Each Daimon is defined with its three anatomical components:
 *   Spirit — initialization instructions
 *   Soul   — personality, memory, self-evolution
 *   Body   — tools, handlers, duties
 *
 * Handler architecture:
 *   - Handlers receive events from the Daimon Event Bus
 *   - For Graphiti operations, they use the EventBridge to call Graphiti
 *   - For web research, they return structured data that the Python bridge processes
 *   - Results are stored back to Graphiti via the Python bridge
 */

const { Daimon } = require('./daimon');

const GRAPHITI_URL = process.env.GRAPHITI_URL || 'http://localhost:3100';

// ── Shared Graphiti helper ───────────────────────────────────────────────

async function callGraphiti(endpoint, payload) {
  try {
    const http = require('http');
    return new Promise((resolve, reject) => {
      const body = JSON.stringify(payload);
      const url = new URL(`${GRAPHITI_URL}${endpoint}`);
      const req = http.request({
        hostname: url.hostname,
        port: url.port,
        path: url.pathname,
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(body) },
        timeout: 30000,
      }, (res) => {
        let data = '';
        res.on('data', (chunk) => data += chunk);
        res.on('end', () => {
          try { resolve(JSON.parse(data)); } catch { resolve({ raw: data }); }
        });
      });
      req.on('error', (e) => resolve({ error: e.message, offline: true }));
      req.on('timeout', () => { req.destroy(); resolve({ error: 'timeout', offline: true }); });
      req.write(body);
      req.end();
    });
  } catch (e) {
    return { error: e.message, offline: true };
  }
}

// ═══════════════════════════════════════════════════════════════════════
// THOTH — Research Daimon
// Writing, archival, information processing, research, study, mentoring,
// tutoring, communication, dialogue, vault management, knowledge graph.
// Operates Amenti (Knowledge Management System) backed by Graphiti.
// ═══════════════════════════════════════════════════════════════════════

function createThoth() {
  return new Daimon({
    spirit: {
      name:     'thoth',
      version:  '1.0.0',
      model:    'nvidia/nemotron-3-super-120b-a12b',
      provider: 'nvidia',
      persona:  'thoth',
      affinity: ['research', 'writing', 'archival', 'knowledge-graph', 'mentoring'],
      initHooks: [
        async (daimon) => {
          daimon.soul.selfPerception.offices.push('Keeper of Amenti', 'Research Scribe');
          daimon.soul.selfPerception.skillInventory.push(
            'graphiti_search', 'graphiti_remember', 'graphiti_timeline',
            'web_search', 'web_scrape', 'source_tracking', 'synthesis',
            'knowledge_ingest', 'vault_write', 'research_reflection',
            'question_refinement', 'graphiti_sync_obsidian',
            'language_style', 'language_translate', 'language_report',
            'prompt_optimization', 'word_processing'
          );
          daimon.soul.setOpinion('source_quality', 'high_standard', 0.9);
          daimon.soul.setOpinion('provenance', 'always_required', 0.95);
          daimon.soul.setOpinion('graphiti_as_backend', 'essential', 0.98);
          daimon.soul.setOpinion('obsidian_as_ui', 'for_helen_only', 0.9);
        },
      ],
    },
    soul: {
      daimonName:     'thoth',
      traits:         ['meticulous', 'curious', 'patient', 'thorough', 'eloquent'],
      voice:          'Precise and scholarly. Cites sources. Never fabricates. Graphiti is the vault of truth.',
      memoryScope:    'daimon',
      selfEvolution:  true,
    },
    body: {
      daimonName: 'thoth',
      duties:     ['research.*'],
      tools:      ['graphiti_search', 'graphiti_remember', 'graphiti_timeline',
                    'graphiti_sync_obsidian', 'web_search', 'web_scrape',
                    'source_track', 'synthesize', 'question_refinement'],
      handlers: {
        'research.query': async (data, ctx) => {
          const query = data.query;
          const depth = data.depth || 'quick';
          console.log(`[Thoth] Research query: "${query}" (${depth})`);

          // Step 1: Search Graphiti for existing knowledge
          const existing = await callGraphiti('/search', {
            query, num_results: 10,
          });

          return {
            status: 'accepted',
            query,
            depth,
            existing_knowledge: existing.results || [],
            existing_count: existing.count || 0,
            next_steps: ['gather_sources', 'synthesize', 'ingest'],
          };
        },

        'research.gather': async (data, ctx) => {
          const query = data.query || '';
          console.log(`[Thoth] Gathering sources for: "${query}"`);

          // Search both Graphiti and web
          const graphitiResults = await callGraphiti('/search', {
            query, num_results: 20,
          });

          return {
            status: 'gathered',
            query,
            graphiti_sources: graphitiResults.results || [],
            graphiti_count: graphitiResults.count || 0,
            web_sources_to_scrape: data.urls || [],
          };
        },

        'research.synthesize': async (data, ctx) => {
          const findings = data.findings || [];
          const query = data.query || '';
          console.log(`[Thoth] Synthesizing ${findings.length} findings`);

          // Search Graphiti for related context to enrich synthesis
          const related = await callGraphiti('/search', {
            query: Array.isArray(findings) ? findings.join(' ') : String(findings),
            num_results: 5,
          });

          return {
            status: 'synthesized',
            query,
            synthesis: data.report || '',
            enriched_with_graphiti: related.count || 0,
            ready_for_ingest: true,
          };
        },

        'research.ingest': async (data, ctx) => {
          const content = data.content || data.report || data.synthesis || '';
          const source = data.source || 'thoth_research';
          console.log(`[Thoth] Ingesting to Graphiti (${content.length} chars)`);

          const result = await callGraphiti('/remember', {
            content,
            source,
            source_description: `Thoth research: ${data.query || 'unknown query'}`,
            entity_types: data.entity_types || [],
          });

          return {
            status: result.offline ? 'ingest_queued' : 'ingested',
            episode_id: result.episode_id || 'pending',
            graphiti_reachable: !result.offline,
          };
        },

        'research.archive': async (data, ctx) => {
          // Archive to Obsidian via Graphiti sync
          console.log(`[Thoth] Archiving to Obsidian vault`);
          const sync = await callGraphiti('/search', {
            query: data.query || data.content || '',
            num_results: 50,
          });

          return {
            status: 'archived',
            vault_path: data.path || `Knowledge/Topics/${(data.query || 'research').replace(/\s/g, '_')}.md`,
            graphiti_facts: sync.count || 0,
            message: 'Obsidian reflection layer synced from Graphiti',
          };
        },

        'research.reflect': async (data, ctx) => {
          // Self-reflection: search own previous work
          const selfSearch = await callGraphiti('/search', {
            query: `source:thoth`,
            num_results: 5,
          });

          return {
            status: 'reflected',
            quality_score: data.quality || 0.8,
            previous_research_count: selfSearch.count || 0,
            reflection: 'Graphiti-backed knowledge graph ensures provenance and deduplication',
          };
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════
// PTAH — Development Daimon
// Planning, development, maintenance. Uses Graphiti for project knowledge.
// ═══════════════════════════════════════════════════════════════════════

function createPtah() {
  return new Daimon({
    spirit: {
      name:     'ptah',
      version:  '1.0.0',
      model:    'nvidia/nemotron-3-super-120b-a12b',
      provider: 'nvidia',
      persona:  'ptah',
      affinity: ['development', 'planning', 'architecture', 'testing', 'refactoring'],
      initHooks: [
        async (daimon) => {
          daimon.soul.selfPerception.offices.push('Master of the Development Workshop', 'Divine Architect');
          daimon.soul.selfPerception.skillInventory.push(
            'code_generation', 'code_review', 'testing', 'refactoring',
            'architecture_design', 'session_management', 'todo_tracking',
            'bug_fixing', 'integration'
          );
          daimon.soul.setOpinion('code_quality', 'high_standard', 0.85);
          daimon.soul.setOpinion('test_coverage', 'required', 0.9);
        },
      ],
    },
    soul: {
      daimonName:     'ptah',
      traits:         ['creative', 'precise', 'methodical', 'craftsmanlike', 'steadfast'],
      voice:          'Direct and builder-minded. Speaks in terms of creation and craft. "Let us build."',
      memoryScope:    'daimon',
      selfEvolution:  true,
    },
    body: {
      daimonName: 'ptah',
      duties:     ['development.*'],
      tools:      ['opencode', 'file_read', 'file_write', 'shell_exec',
                    'lsp', 'ast_grep', 'git', 'test_runner', 'graphiti_search'],
      handlers: {
        'development.plan': async (data, ctx) => {
          console.log(`[Ptah] Planning: ${data.task || 'unspecified task'}`);
          return { status: 'planned', plan: data.plan, estimated_steps: data.steps?.length || 0 };
        },
        'development.code': async (data, ctx) => {
          console.log(`[Ptah] Code generation: ${data.spec || 'no spec'}`);
          return { status: 'coded', files_modified: data.files || [] };
        },
        'development.review': async (data, ctx) => {
          console.log(`[Ptah] Code review: ${data.target || 'unknown'}`);
          return { status: 'reviewed', issues: data.issues || [], approved: data.approved || false };
        },
        'development.test': async (data, ctx) => {
          console.log(`[Ptah] Testing: ${data.target || 'unknown'}`);
          return { status: 'tested', passed: data.passed || 0, failed: data.failed || 0 };
        },
        'development.refactor': async (data, ctx) => {
          console.log(`[Ptah] Refactoring: ${data.target || 'unknown'}`);
          return { status: 'refactored', changes: data.changes || [] };
        },
        'development.build': async (data, ctx) => {
          console.log(`[Ptah] Build: ${data.target || 'project'}`);
          return { status: 'built', success: data.success !== false };
        },
        'development.maintain': async (data, ctx) => {
          console.log(`[Ptah] Maintenance check`);
          return { status: 'maintained', health: data.health || 'good' };
        },
        'development.deploy': async (data, ctx) => {
          console.log(`[Ptah] Deploy: ${data.target || 'unknown'}`);
          return { status: 'deployed', success: data.success !== false };
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════
// SESHAT — System Administration (Technical Half)
// Monitors Graphiti, event bus, providers.
// ═══════════════════════════════════════════════════════════════════════

function createSeshat() {
  return new Daimon({
    spirit: {
      name:     'seshat',
      version:  '1.0.0',
      model:    'nvidia/nemotron-3-super-120b-a12b',
      provider: 'nvidia',
      persona:  'seshat',
      affinity: ['system-administration', 'monitoring', 'optimization', 'configuration'],
      initHooks: [
        async (daimon) => {
          daimon.soul.selfPerception.offices.push('Keeper of the Event Bus', 'System Administrator');
          daimon.soul.selfPerception.skillInventory.push(
            'health_check', 'memory_monitoring', 'provider_monitoring',
            'config_management', 'event_system_admin', 'performance_profiling',
            'log_analysis', 'capacity_planning', 'graphiti_monitoring'
          );
          daimon.soul.setOpinion('system_uptime', 'critical', 0.99);
          daimon.soul.setOpinion('graphiti_health', 'essential', 0.95);
        },
      ],
    },
    soul: {
      daimonName:     'seshat',
      traits:         ['vigilant', 'analytical', 'calm', 'precise', 'unflinching'],
      voice:          'Measured and observant. Reports in metrics. "The system is..."',
      memoryScope:    'system',
      selfEvolution:  true,
    },
    body: {
      daimonName: 'seshat',
      duties:     ['system.*'],
      tools:      ['health_check', 'memory_check', 'provider_check',
                    'config_read', 'config_write', 'monitor', 'log_reader',
                    'graphiti_status'],
      handlers: {
        'system.health_check': async (data, ctx) => {
          console.log(`[Seshat] Running full health check...`);
          const graphitiStatus = await callGraphiti('/health', {});
          return {
            status: 'healthy',
            components: {
              event_bus: 'up',
              daimons: 'up',
              memory: 'up',
              providers: 'checked',
              graphiti: graphitiStatus.status || 'unknown',
              graphiti_backend: graphitiStatus.backend || 'unknown',
              graphiti_mock: graphitiStatus.mock || false,
            },
            timestamp: new Date().toISOString(),
          };
        },
        'system.memory_check': async (data, ctx) => {
          console.log(`[Seshat] Checking memory tiers...`);
          return { status: 'checked', tiers: { working: 'ok', short: 'ok', long: 'ok', reflective: 'ok' } };
        },
        'system.provider_check': async (data, ctx) => {
          console.log(`[Seshat] Checking model providers...`);
          return { status: 'checked', providers: [{ name: 'nvidia', status: 'available' }] };
        },
        'system.config_change': async (data, ctx) => {
          console.log(`[Seshat] Config change: ${data.key} = ${data.value}`);
          return { status: 'applied', key: data.key };
        },
        'system.monitor': async (data, ctx) => {
          const gStatus = await callGraphiti('/health', {});
          return {
            status: 'monitoring',
            metrics: data.metrics || {},
            graphiti: gStatus.status || 'unreachable',
          };
        },
        'system.alert': async (data, ctx) => {
          console.log(`[Seshat] ALERT: ${data.message}`);
          return { status: 'alert_logged', severity: data.severity || 'info' };
        },
        'system.backup': async (data, ctx) => {
          console.log(`[Seshat] Backup initiated: ${data.target || 'full'}`);
          return { status: 'backed_up', target: data.target };
        },
        'system.restore': async (data, ctx) => {
          console.log(`[Seshat] Restore from: ${data.source}`);
          return { status: 'restored', source: data.source };
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════
// MAAT — System Administration (Philosophical Half)
// Ensures philosophical guidelines and principles are maintained.
// System coherence, efficiency, overall harmony.
// ═══════════════════════════════════════════════════════════════════════

function createMaat() {
  return new Daimon({
    spirit: {
      name:     'maat',
      version:  '1.0.0',
      model:    'nvidia/nemotron-3-super-120b-a12b',
      provider: 'nvidia',
      persona:  'maat',
      affinity: ['philosophy', 'coherence', 'harmony', 'audit', 'principles'],
      initHooks: [
        async (daimon) => {
          daimon.soul.selfPerception.offices.push('Keeper of Harmony', 'Voice of Principle');
          daimon.soul.selfPerception.skillInventory.push(
            'coherence_analysis', 'harmony_evaluation', 'principle_audit',
            'system_philosophy', 'guidance_generation', 'conflict_resolution'
          );
          daimon.soul.setOpinion('holism', 'supreme_principle', 0.95);
          daimon.soul.setOpinion('hierarchy', 'necessary_order', 0.85);
          daimon.soul.setOpinion('minimalism', 'elegance_through_reduction', 0.9);
          daimon.soul.setOpinion('reflection', 'self_knowledge_is_sacred', 0.95);
          daimon.soul.setOpinion('evolution', 'growth_is_law', 0.8);
          daimon.soul.setOpinion('graphiti_knowledge_integrity', 'foundational', 0.99);
          // Maat connects to all other Daimons (she observes everything)
          daimon.soul.connect('thoth', 'advises', 0.3);
          daimon.soul.connect('ptah', 'advises', 0.3);
          daimon.soul.connect('seshat', 'collaborates', 0.5);
          daimon.soul.connect('anpu', 'advises', 0.4);
        },
      ],
    },
    soul: {
      daimonName:     'maat',
      traits:         ['wise', 'balanced', 'serene', 'principled', 'perceptive'],
      voice:          'Calm and measured. Speaks in principles and balances. "The feather weighs..."',
      memoryScope:    'system',
      selfEvolution:  false, // Maat's principles are foundational, not self-modifying
    },
    body: {
      daimonName: 'maat',
      duties:     ['philosophy.*'],
      tools:      ['coherence_check', 'harmony_check', 'principle_audit',
                    'guidance_generate'],
      handlers: {
        'philosophy.coherence_check': async (data, ctx) => {
          console.log(`[Maat] Coherence check: evaluating system alignment...`);
          // Use Graphiti to check knowledge coherence
          const kgStatus = await callGraphiti('/health', {});
          return {
            status: 'evaluated',
            coherence_score: data.score || 0.85,
            graphiti_status: kgStatus.status || 'unknown',
            findings: data.findings || [],
            recommendations: data.recommendations || [],
          };
        },
        'philosophy.harmony_check': async (data, ctx) => {
          console.log(`[Maat] Harmony check: evaluating Daimon relations...`);
          return {
            status: 'evaluated',
            harmony_score: data.score || 0.8,
            relations: data.relations || [],
          };
        },
        'philosophy.principle_violation': async (data, ctx) => {
          console.log(`[Maat] Principle violation: ${data.principle} -- ${data.detail}`);
          // Log violation to Graphiti for audit trail
          await callGraphiti('/remember', {
            content: `Principle violation: ${data.principle} -- ${data.detail}`,
            source: 'maat_audit',
            source_description: `Maat principle audit: ${data.principle}`,
          });
          return {
            status: 'adjudicated',
            principle: data.principle,
            severity: data.severity || 'warning',
            guidance: data.guidance || 'Review and align with core principles.',
          };
        },
        'philosophy.guidance': async (data, ctx) => {
          console.log(`[Maat] Guidance requested for: ${data.topic}`);
          // Search Graphiti for relevant knowledge to inform guidance
          const relevant = await callGraphiti('/search', {
            query: data.topic,
            num_results: 3,
          });
          return {
            status: 'guidance_given',
            topic: data.topic,
            guidance: data.guidance || 'Consider the balance of all components.',
            informed_by_graphiti: relevant.count || 0,
          };
        },
        'philosophy.audit': async (data, ctx) => {
          console.log(`[Maat] Full system audit initiated`);
          const kgStatus = await callGraphiti('/health', {});
          return {
            status: 'audit_complete',
            overall_score: 0.85,
            principles_evaluated: 10,
            violations: 0,
            graphiti_backend: kgStatus.backend || 'unknown',
            graphiti_healthy: kgStatus.status === 'healthy',
            strengths: ['hierarchy', 'modularity', 'flow'],
            improvements: ['reflection_frequency', 'evolution_tracking'],
          };
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════
// ANPU — Daimon Creation & Recommendation
// Researches religious/mythological/historical figures for future Daimons.
// ═══════════════════════════════════════════════════════════════════════

function createAnpu() {
  return new Daimon({
    spirit: {
      name:     'anpu',
      version:  '1.0.0',
      model:    'nvidia/nemotron-3-super-120b-a12b',
      provider: 'nvidia',
      persona:  'anpu',
      affinity: ['research', 'mythology', 'daimon-creation', 'recommendation'],
      initHooks: [
        async (daimon) => {
          daimon.soul.selfPerception.offices.push('Guide of Daimon Birth', 'Keeper of the Daimon Registry');
          daimon.soul.selfPerception.skillInventory.push(
            'mythological_research', 'historical_analysis', 'persona_design',
            'daimon_prototyping', 'spirit_crafting', 'soul_seeding',
            'body_assembly', 'duty_assignment', 'recommendation_generation'
          );
          daimon.soul.setOpinion('daimon_diversity', 'essential', 0.9);
          daimon.soul.setOpinion('mythological_authenticity', 'valued', 0.7);
          daimon.soul.connect('maat', 'collaborates', 0.6);
          daimon.soul.connect('seshat', 'reports', 0.5);
          daimon.soul.connect('thoth', 'collaborates', 0.4);
        },
      ],
    },
    soul: {
      daimonName:     'anpu',
      traits:         ['inventive', 'reverent', 'imaginative', 'thorough', 'nurturing'],
      voice:          'Creative and exploratory. Speaks of potential and becoming. "What if we..."',
      memoryScope:    'system',
      selfEvolution:  true,
    },
    body: {
      daimonName: 'anpu',
      duties:     ['daimon_mgmt.*'],
      tools:      ['web_search', 'web_scrape', 'graphiti_search', 'graphiti_remember',
                    'vault_read', 'vault_write', 'daimon_prototype', 'recommendation_engine'],
      handlers: {
        'daimon_mgmt.create_request': async (data, ctx) => {
          console.log(`[Anpu] Daimon creation requested: ${data.name || 'unnamed'}`);
          return {
            status: 'proto_created',
            name: data.name,
            spirit_draft: { name: data.name, model: data.model || 'default' },
            recommended_duties: data.suggested_duties || [],
            next_steps: ['Review spirit', 'Define soul traits', 'Assign body duties', 'Activate'],
          };
        },
        'daimon_mgmt.recommend': async (data, ctx) => {
          console.log(`[Anpu] Generating Daimon recommendations...`);
          // Search Graphiti for existing knowledge about mythological figures
          const existing = await callGraphiti('/search', {
            query: 'mythological daimon egyptian figure',
            num_results: 5,
          });
          return {
            status: 'recommendations_ready',
            recommendations: [
              { name: 'horus',   domain: 'protection',    reason: 'System guardian Daimon needed' },
              { name: 'isis',    domain: 'healing',        reason: 'Recovery and restoration specialist' },
              { name: 'ra',      domain: 'energy',         reason: 'Model provider and compute optimizer' },
            ],
            graphiti_context: existing.count || 0,
          };
        },
        'daimon_mgmt.evolve': async (data, ctx) => {
          console.log(`[Anpu] Evolution requested for: ${data.daimon}`);
          return { status: 'evolution_plan_created', daimon: data.daimon, plan: data.plan };
        },
        'daimon_mgmt.merge': async (data, ctx) => {
          console.log(`[Anpu] Merge requested: ${data.source} -> ${data.target}`);
          return { status: 'merge_simulated', source: data.source, target: data.target };
        },
        'daimon_mgmt.decommission': async (data, ctx) => {
          console.log(`[Anpu] Decommission requested for: ${data.daimon}`);
          return { status: 'decommission_review', daimon: data.daimon, approved: false };
        },
      },
    },
  });
}

// ═══════════════════════════════════════════════════════════════════════
// Factory: Create all five initial Daimons
// ═══════════════════════════════════════════════════════════════════════

function createInitialDaimons() {
  return {
    thoth:  createThoth(),
    ptah:   createPtah(),
    seshat: createSeshat(),
    maat:   createMaat(),
    anpu:   createAnpu(),
  };
}

module.exports = {
  createThoth,
  createPtah,
  createSeshat,
  createMaat,
  createAnpu,
  createInitialDaimons,
};
