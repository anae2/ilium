import type { Plugin } from "@opencode-ai/plugin"

/** Run a helos tool via the Python JSON bridge and return parsed output. */
async function helosCall(tool: string, args: Record<string, unknown> = {}): Promise<string> {
  const b64 = Buffer.from(JSON.stringify(args)).toString("base64")
  const result = await Bun.$`python -m helos.bridge ${tool} ${b64}`.text()
  return result.trim()
}

export const HelosPlugin: Plugin = async (ctx) => {
  return {
    tool: {
      // ── System ──────────────────────────────────────────────
      helos_boot: {
        description: "Boot the Helos kernel — init memory, load profiles, start scheduler",
        args: {
          profile: ctx.tool.schema.string().optional().describe("Optional profile name"),
        },
        async execute(args) {
          return await helosCall("boot", args)
        },
      },

      helos_status: {
        description: "Show Helos system status — kernel, memory, agents, Helen model",
        args: {},
        async execute() {
          return await helosCall("status")
        },
      },

      // ── Reflection ──────────────────────────────────────────
      helos_reflect: {
        description: "Run system self-reflection and save to vault",
        args: {
          topic: ctx.tool.schema.string().optional().describe("Optional reflection topic"),
        },
        async execute(args) {
          return await helosCall("reflect", args)
        },
      },

      // ── Research ────────────────────────────────────────────
      helos_research: {
        description: "Full research pipeline — search, synthesize, graph, vault",
        args: {
          query: ctx.tool.schema.string().describe("Research query"),
          depth: ctx.tool.schema
            .enum(["quick", "deep"])
            .optional()
            .default("quick")
            .describe("quick = search+summarize+vault; deep = scrape+provenance+graph+reflect"),
        },
        async execute(args) {
          return await helosCall("research", args)
        },
      },

      helos_research_skill: {
        description: "Call a single research skill directly (bypass pipeline). Skills: question_refine, web_search, web_scrape, source_track, synthesize, knowledge_ingest, vault_write, reflect",
        args: {
          skill: ctx.tool.schema
            .enum(["question_refine", "web_search", "web_scrape", "source_track", "synthesize", "knowledge_ingest", "vault_write", "reflect"])
            .describe("Skill to call"),
          query: ctx.tool.schema.string().optional().describe("Query for question_refine / web_search / synthesize"),
          urls: ctx.tool.schema.array(ctx.tool.schema.string()).optional().describe("URLs for web_scrape"),
          num_results: ctx.tool.schema.number().int().optional().describe("Max results for web_search"),
          findings: ctx.tool.schema.array(ctx.tool.schema.any()).optional().describe("Findings for synthesize"),
          synthesis: ctx.tool.schema.any().optional().describe("Synthesis dict for knowledge_ingest / vault_write / reflect"),
        },
        async execute(args) {
          return await helosCall("research_skill", args)
        },
      },

      // ── Memory ──────────────────────────────────────────────
      helos_memory_store: {
        description: "Store content into a helos memory tier",
        args: {
          content: ctx.tool.schema.string().describe("Memory content"),
          tier: ctx.tool.schema
            .enum(["working", "short", "long", "reflective"])
            .describe("Target memory tier"),
          tags: ctx.tool.schema
            .array(ctx.tool.schema.string())
            .optional()
            .describe("Tags for categorization"),
        },
        async execute(args) {
          return await helosCall("memory_store", args)
        },
      },

      helos_memory_recall: {
        description: "Recall memories from any tier by semantic query",
        args: {
          query: ctx.tool.schema.string().describe("Search query"),
          tier: ctx.tool.schema
            .enum(["working", "short", "long", "reflective"])
            .optional()
            .default("short")
            .describe("Memory tier to search"),
          limit: ctx.tool.schema.number().int().optional().default(10).describe("Max results"),
        },
        async execute(args) {
          return await helosCall("memory_recall", args)
        },
      },

      // ── Agent Discovery ─────────────────────────────────────
      helos_agent_discover: {
        description: "Find agents by capability or list all agents",
        args: {
          capability: ctx.tool.schema
            .string()
            .optional()
            .describe("Capability to search for (substring match)"),
        },
        async execute(args) {
          return await helosCall("agent_discover", args)
        },
      },

      // ── Esoteric ────────────────────────────────────────────
      helos_esoteric_now: {
        description: "Get current astrological and esoteric data",
        args: {
          date: ctx.tool.schema
            .string()
            .optional()
            .describe("ISO date override (default: now)"),
        },
        async execute(args) {
          return await helosCall("esoteric_now", args)
        },
      },

      // ── Vault ───────────────────────────────────────────────
      helos_vault_sync: {
        description: "Sync the Obsidian vault — scan notes, report count",
        args: {},
        async execute() {
          return await helosCall("vault_sync")
        },
      },

      // ── R&D Loop ──────────────────────────────────────────
      helos_rd_loop: {
        description: "Run the full Research-Development loop: research, branch on future avenues, self-improve, reflect. Cycles N times with wiki-formatted output.",
        args: {
          query: ctx.tool.schema.string().describe("Starting research query"),
          iterations: ctx.tool.schema.number().int().optional().default(3).describe("Number of R&D cycles"),
          branch_depth: ctx.tool.schema.enum(["quick", "deep"]).optional().default("quick").describe("Depth for branched child research"),
        },
        async execute(args) {
          return await helosCall("rd_loop", args)
        },
      },

      // ── Agent Dispatch ─────────────────────────────────────
      helos_agent_call: {
        description: "Call an agent by name.  Agents: thoth (research agent).  Example: {agent:'thoth', action:'research', query:'...'}",
        args: {
          agent: ctx.tool.schema
            .enum(["thoth"])
            .describe("Agent name to call"),
          action: ctx.tool.schema
            .enum(["research", "web_search", "web_scrape", "synthesize", "question_refine", "source_track", "knowledge_ingest", "vault_write", "reflect"])
            .describe("Action for the agent to perform"),
          query: ctx.tool.schema.string().optional().describe("Query for research / web_search / question_refine"),
          depth: ctx.tool.schema.enum(["quick", "deep"]).optional().default("quick").describe("Research depth"),
          urls: ctx.tool.schema.array(ctx.tool.schema.string()).optional().describe("URLs for web_scrape"),
          num_results: ctx.tool.schema.number().int().optional().describe("Max results for web_search"),
          synthesis: ctx.tool.schema.any().optional().describe("Synthesis dict for knowledge_ingest / vault_write / reflect"),
          findings: ctx.tool.schema.array(ctx.tool.schema.any()).optional().describe("Findings for synthesize / source_track"),
        },
        async execute(args) {
          return await helosCall("agent_call", args)
        },
      },

      // ── Hermes Launcher ──────────────────────────────────────
      helos_launch_hermes: {
        description: "Launch a Hermes interface — new chat, oneshot prompt, dashboard, or resume session",
        args: {
          mode: ctx.tool.schema
            .enum(["chat", "oneshot", "dashboard", "session"])
            .describe("Launch mode"),
          prompt: ctx.tool.schema
            .string()
            .optional()
            .describe("Prompt for oneshot mode"),
          session: ctx.tool.schema
            .string()
            .optional()
            .describe("Session name to resume or create"),
          model: ctx.tool.schema
            .string()
            .optional()
            .describe("Model override"),
          provider: ctx.tool.schema
            .string()
            .optional()
            .describe("Provider override"),
          worktree: ctx.tool.schema
            .boolean()
            .optional()
            .describe("Isolated git worktree"),
          headless: ctx.tool.schema
            .boolean()
            .optional()
            .describe("Run dashboard detached"),
        },
        async execute(args) {
          return await helosCall("launch_hermes", args)
        },
      },
    },

    // ── Lifecycle hooks ────────────────────────────────────
    "session.created": async (_input, _output) => {
      await helosCall("boot")
    },
  }
}
