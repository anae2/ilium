import { create } from 'zustand';

// ── Daimon Initial State ───────────────────────────────────────────────
// Populated from the Event Bus on connection

const emptySoul = () => ({ thoughts: [], opinions: {}, growth: {} });

const initialDaimons = {
  thoth: {
    id: 'thoth', name: 'Thoth', type: 'research', status: 'idle',
    activity: 'Awaiting research queries',
    tooltip: 'Research Daimon — writing, archival, knowledge graph, vault, language',
    domain: 'research', duties: ['research.*'], color: '#C0C0C0', glyph: '𓅤',
    skills: ['language_style', 'language_translate', 'language_report', 'prompt_optimization', 'word_processing'],
    soul: emptySoul(),
  },
  ptah: {
    id: 'ptah', name: 'Ptah', type: 'development', status: 'idle',
    activity: 'Development Workshop ready',
    tooltip: 'Development Daimon — planning, coding, architecture, testing',
    domain: 'development', duties: ['development.*'], color: '#DAA520', glyph: '𓊪',
    soul: emptySoul(),
  },
  seshat: {
    id: 'seshat', name: 'Seshat', type: 'system', status: 'idle',
    activity: 'Monitoring system health',
    tooltip: 'System Admin (Technical) — providers, memory, monitoring',
    domain: 'system', duties: ['system.*'], color: '#4169E1', glyph: '𓋇',
    soul: emptySoul(),
  },
  maat: {
    id: 'maat', name: 'Maat', type: 'philosophy', status: 'idle',
    activity: 'Evaluating system harmony',
    tooltip: 'System Admin (Philosophy) — coherence, harmony, principles',
    domain: 'philosophy', duties: ['philosophy.*'], color: '#2E8B57', glyph: '𓁦',
    soul: emptySoul(),
  },
  anpu: {
    id: 'anpu', name: 'Anpu', type: 'daimon_mgmt', status: 'idle',
    activity: 'Ready to recommend new Daimons',
    tooltip: 'Daimon Creation — recommendations, maintenance, workflow design',
    domain: 'daimon_mgmt', duties: ['daimon_mgmt.*'], color: '#8B4513', glyph: '𓃢',
    soul: emptySoul(),
  },
};
const useAgentStore = create((set, get) => ({
  daimons: initialDaimons,

  // ── Daimon Status ──────────────────────────────────────────────────
  setDaimonStatus: (daimonId, status) => {
    set((state) => ({
      daimons: { ...state.daimons, [daimonId]: { ...state.daimons[daimonId], status } },
    }));
  },

  updateDaimonActivity: (daimonId, activity) => {
    set((state) => ({
      daimons: { ...state.daimons, [daimonId]: { ...state.daimons[daimonId], activity } },
    }));
  },

  // ── Soul Persistence ───────────────────────────────────────────────
  addDaimonSoulEntry: (daimonId, entry) => {
    set((state) => {
      const d = state.daimons[daimonId];
      if (!d) return state;
      const soul = d.soul || { thoughts: [], opinions: {}, growth: {} };
      const thoughts = [...(soul.thoughts || []), { ...entry, timestamp: new Date().toISOString() }].slice(-50);
      return {
        daimons: { ...state.daimons, [daimonId]: { ...d, soul: { ...soul, thoughts } } },
      };
    });
  },

  setDaimonOpinion: (daimonId, topic, opinion) => {
    set((state) => {
      const d = state.daimons[daimonId];
      if (!d) return state;
      const soul = d.soul || { thoughts: [], opinions: {}, growth: {} };
      return {
        daimons: {
          ...state.daimons,
          [daimonId]: { ...d, soul: { ...soul, opinions: { ...soul.opinions, [topic]: opinion } } },
        },
      };
    });
  },

  // ── Batch Sync from API ────────────────────────────────────────────
  syncDaimons: (daimonList) => {
    set((state) => {
      const updated = { ...state.daimons };
      for (const d of daimonList) {
        if (updated[d.name]) {
          updated[d.name] = {
            ...updated[d.name],
            status: d.active ? 'active' : 'inactive',
            lastEventAt: d.stats?.lastEventAt,
            eventsHandled: d.stats?.eventsHandled || 0,
            eventsFailed: d.stats?.eventsFailed || 0,
            soul: d.soul ? { ...updated[d.name].soul, ...d.soul } : updated[d.name].soul,
          };
        }
      }
      return { daimons: updated };
    });
  },

  resetAllDaimons: () => {
    set((state) => ({
      daimons: Object.keys(state.daimons).reduce((acc, id) => ({
        ...acc, [id]: { ...state.daimons[id], status: 'idle', activity: 'Ready' },
      }), {}),
    }));
  },

  getDaimonsByDomain: (domain) => Object.values(get().daimons).filter(d => d.domain === domain),

  get activeCount() {
    return Object.values(get().daimons).filter(
      d => d.status === 'active' || d.status === 'executing' || d.status === 'thinking'
    ).length;
  },

  // ── Monitoring ─────────────────────────────────────────────────────
  metrics: {},
  painPoints: [],
  improvements: [],
  recommendations: [],
  helenProfile: null,

  setMetrics: (metrics) => set({ metrics }),
  setPainPoints: (painPoints) => set({ painPoints }),
  setImprovements: (improvements) => set({ improvements }),
  setRecommendations: (recommendations) => set({ recommendations }),
  setHelenProfile: (profile) => set({ helenProfile: profile }),

  // ── UI State ───────────────────────────────────────────────────────
  activePanel: 'dashboard',
  setActivePanel: (panel) => set({ activePanel: panel }),

  selectedDaimon: null,
  setSelectedDaimon: (name) => set({ selectedDaimon: name }),

  notificationFilter: 'all',
  setNotificationFilter: (filter) => set({ notificationFilter: filter }),

  theme: 'dark',
  setTheme: (theme) => set({ theme }),

  // ── Interaction Mode ───────────────────────────────────────────────
  interactionMode: 'assisted',
  setInteractionMode: (mode) => set({ interactionMode: mode }),
}));

export default useAgentStore;
