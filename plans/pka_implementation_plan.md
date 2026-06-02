# Personal Knowledge Assistant (PKA) Implementation Plan for Ilium

## Executive Summary

This plan outlines the implementation of the Personal Knowledge Assistant (PKA) system into the existing Ilium codebase. The PKA system integrates four foundational pillars: Oh My OpenAgent (OMO), Hermes Agent, Zep/Graphiti Knowledge Graph, and Self-Developing UI Dashboard.

Based on analysis of the current Ilium codebase, OMO and Hermes integration are partially implemented via the hermes-opencode-plugin, but the full PKA architecture requires significant additional work.

## Current State Assessment

### Existing Components
- ✅ OMO (oh-my-openagent) plugin configured in opencode.json
- ✅ Hermes-opencode-plugin configured in opencode.json
- ⚠️ Minimal omo-integration module exists (src/omo-integration/omo-integration.js)
- ✅ Basic React frontend with webpack
- ✅ Agent configuration in agents.json (includes hermes-integrator)

### Missing Components
- ❌ Zep/Graphiti Knowledge Graph implementation
- ❌ AG-UI Event Bus implementation
- ❌ Self-Developing UI Dashboard
- ❌ Memory Bridge (OMO ↔ Graphiti synchronization)
- ❌ Temporal Explorer surface
- ❌ Trusted Component Catalog
- ❌ Surface Definition Language compiler
- ❌ Self-Development Engine
- ❌ Full Hermes agent functionality (memory tiers, skills, soul, crons, self-improving loop)

## Implementation Roadmap

### Phase 1: Foundation (Weeks 1-2)
**Goal**: Establish core infrastructure and basic agent communication

#### Tasks:
1. **Set up Graphiti Knowledge Graph service**
   - Choose backend (Kuzu for development, Neo4j for production)
   - Implement Graphiti Python service with MCP server
   - Configure connection parameters in oh-my-opencode.json

2. **Implement AG-UI Event Bus**
   - Create Node.js SSE server for real-time event transport
   - Define 28 event types with schemas
   - Implement multiplexing layer for multiple agent connections

3. **Enhance OMO-Hermes Integration**
   - Expand omo-integration.js to handle full bridge functionality
   - Implement task delegation between OMO agents and Hermes
   - Create Hermes Validation Agent Pattern infrastructure

#### Deliverables:
- Running Graphiti service with MCP endpoints
- Functional AG-UI Event Bus with SSE connections
- Basic OMO-Hermes task delegation working
- Updated opencode.json with Graphiti configuration

### Phase 2: Live Visualization (Weeks 3-4)
**Goal**: Implement real-time dashboard visualization and agent status rendering

#### Tasks:
1. **Build Workflow Canvas with React Flow**
   - Create custom node types for each OMO agent category
   - Implement real-time state updates from AG-UI events
   - Add panning, zooming, and node selection capabilities

2. **Implement Agent Status Panels**
   - Create detailed views for each agent type
   - Show current activity, tool usage, and performance metrics
   - Add error reporting and validation findings display

3. **Develop Notification System**
   - Alerts for agent errors, long-running task completion
   - Validation findings notifications
   - Keyboard shortcuts for common operations

#### Deliverables:
- Next.js dashboard with Workflow Canvas showing live agent states
- Agent status panels with detailed information
- Notification system for important events
- Persistent state management for dashboard layout

### Phase 3: Graphiti Integration (Weeks 5-6)
**Goal**: Integrate temporal knowledge graph and implement memory bridges

#### Tasks:
1. **Implement Memory Bridge Functions**
   - syncNotepadsToGraphiti: Convert agent notepads to Graphiti episodes
   - syncGraphitiToAgentsMd: Update AGENTS.md with relevant knowledge
   - syncConversationToGraphiti: Full conversation history sync at session end

2. **Create Graphiti Memory Hooks**
   - chat.message auto-search: Inject relevant context before LLM calls
   - tool.execute.after auto-store: Persist significant tool results
   - event hook for session stop: Full conversation synchronization

3. **Deploy Knowledge Graph Tools**
   - graphiti_search: Unified search with semantic, BM25, and graph traversal
   - graphiti_remember: Store new episodes and entities
   - graphiti_timeline: Temporal retrieval for knowledge evolution

4. **Build Temporal Explorer Surface**
   - Visual timeline of knowledge graph changes
   - Entity, fact, and community tracks with temporal navigation
   - Comparison mode for analyzing knowledge evolution

#### Deliverables:
- Functional Memory Bridge synchronizing OMO and Graphiti
- Graphiti memory hooks enhancing agent context awareness
- Temporal Explorer surface in dashboard showing knowledge evolution
- End-to-end test demonstrating knowledge flow from agents to graph to dashboard

### Phase 4: Self-Development Engine (Weeks 7-8)
**Goal**: Implement the self-developing UI capabilities

#### Tasks:
1. **Build Trusted Component Catalog**
   - Implement 8 core components: EntityCard, TimelineStrip, FactList, AgentStatusBadge, SearchInput, GraphMiniView, ConversationThread, MetricGauge
   - Define component interfaces, accessibility attributes, and responsive behavior
   - Create validation schema for component registration

2. **Develop Surface Definition Language (SDL)**
   - Create JSON Schema for SDL validation
   - Implement SDL compiler that transforms documents to React components
   - Add conditional rendering capabilities with expression language

3. **Implement Self-Development Engine**
   - Analysis phase: Process usage telemetry to identify patterns and unmet needs
   - Generation phase: Use LLM to propose new surfaces in SDL format
   - Validation phase: Check SDL schema, accessibility, and visual coherence
   - Pruning phase: Remove unused surfaces based on engagement metrics

4. **Create User Interaction Layer**
   - Staging area for previewing proposed surfaces
   - Accept/reject/modify workflow for new surfaces
   - Pinning mechanism to protect valuable surfaces from pruning

#### Deliverables:
- Complete Trusted Component Catalog with 8 validated components
- Functional SDL compiler and validation pipeline
- Self-Development Engine that generates, validates, and deploys new surfaces
- User interface for interacting with proposed surfaces

### Phase 5: Advanced Features (Weeks 9-12)
**Goal**: Implement advanced capabilities and prepare for production

#### Tasks:
1. **Implement Time-Travel Feature**
   - Use Graphiti's bi-temporal edges for historical knowledge reconstruction
   - Create interface for navigating to specific points in time
   - Enable temporal queries for "what did we know as of date X?"

2. **Integrate Hermes Full Functionality**
   - Implement four-tier memory system (working, episodic, semantic, procedural)
   - Add skills acquisition and practice system
   - Implement soul/personality layer for consistent behavior
   - Add crons for scheduled and recurring tasks
   - Implement self-improving loop for continuous enhancement

3. **Add Multi-Project Support**
   - Cross-project entity resolution
   - Project-scoped knowledge graph contexts
   - Unified search across multiple projects

4. **Activate Memory Consolidation System**
   - Implement compression, promotion, and archival processes
   - Configure forgetting policies with safety nets
   - Schedule consolidation during low-activity periods

5. **Performance Optimization and Load Testing**
   - Implement query result caching with time-based invalidation
   - Add progressive indexing for frequent query patterns
   - Offload community detection to asynchronous workers
   - Conduct load testing with simulated agent workloads

#### Deliverables:
- Time-travel interface for historical knowledge navigation
- Fully functional Hermes agent with all five pillars
- Multi-project knowledge management capabilities
- Production-ready memory consolidation and optimization
- Performance benchmarks and optimization recommendations

## Technical Implementation Details

### Configuration Updates

#### oh-my-opencode.json additions:
```json
{
  "graphiti_memory": {
    "backend": "kuzu",
    "connection_parameters": {
      "database_path": "./data/graphiti.db"
    },
    "auto_search": true,
    "auto_store": true,
    "sync_on_session_stop": true,
    "search_depth": 3,
    "consolidation_interval": 3600
  },
  "validation": {
    "enabled": true,
    "model": "nemotron-3-super",
    "trigger_threshold": "medium",
    "human_in_loop": true
  }
}
```

### Key Integration Points

1. **Agent Runtime Layer**
   - OMO agents communicate via delegate_task and call_omo_agent
   - Hermes integrates as both agent and tool through hermes-opencode-plugin
   - All agent actions emit AG-UI events to the event bus

2. **Memory Layer**
   - Graphiti serves as shared temporal knowledge graph
   - Memory Bridge synchronizes OMO notepads ↔ Graphiti episodes
   - AGENTS.md updated periodically with relevant Graphiti knowledge

3. **Event Bus Layer**
   - AG-UI protocol over SSE for real-time agent-dashboard communication
   - 28 event types covering full agent lifecycle
   - Correlation IDs for tracing related events across layers

4. **Dashboard Layer**
   - Next.js 16 with React Flow for workflow visualization
   - Zustand store for persistent dashboard state
   - Self-developing engine generates new UI surfaces from usage patterns

### Risk Mitigation Strategies

1. **Context Window Bloat from MCP Servers**
   - Dynamic tool loading: Include only task-relevant tools in model context
   - Tool description compression: Summarize while retaining essential info
   - Context utilization monitoring with alerts

2. **Memory Consolidation Failures**
   - Atomic transaction-based consolidation with shadow copies
   - Verification steps with automatic rollback on inconsistency
   - Low-activity period scheduling with automatic pausing

3. **Agent-Generated UI Validation Gaps**
   - Multi-layer validation: schema, accessibility, visual regression, human review
   - Canary deployment with automated monitoring
   - Automatic rollback for poorly performing surfaces

4. **Vendor Lock-In Risks**
   - Abstraction layers: Graphiti API, model resolver provider chain, harness-agnostic OMO
   - Swappable backends: Neo4j/Kuzu/FalkorDB for Graphiti
   - LLM provider independence through model resolution

### Dependencies and Prerequisites

#### Backend Dependencies:
- Python 3.9+ for Graphiti service
- Node.js 18+ for AG-UI event bus and OMO runtime
- Kuzu/Neo4j for graph database backend
- Redis for optional caching layer

#### Frontend Dependencies:
- Next.js 16
- React Flow 12+
- Zustand 5+
- Tailwind CSS 4
- Axios for HTTP requests

## Success Criteria

### Phase Completion Metrics:
- **Phase 1**: Graphiti service responding to MCP calls, AG-UI event bus transmitting events, basic OMO-Hermes delegation working
- **Phase 2**: Dashboard showing live agent states with <100ms latency, agent status panels functional, notification system operational
- **Phase 3**: Memory Bridge synchronizing data bidirectionally, Temporal Explorer showing knowledge evolution, end-to-end knowledge flow test passing
- **Phase 4**: Self-development engine generating at least 3 useful surfaces from usage patterns, validation pipeline rejecting invalid surfaces, user interaction workflow complete
- **Phase 5**: Time-travel feature navigable to specific historical points, Hermes demonstrating all five pillars, memory consolidation running without errors, system handling simulated load of 50+ concurrent agent operations

### Quality Gates:
- All Graphiti memory hooks tested with unit and integration tests
- SDL validation schema comprehensive and enforced
- Accessibility compliance (WCAG AA) for all dashboard surfaces
- Performance benchmarks: <500ms for knowledge graph queries, <100ms for event bus latency
- Security review completed for all new components and data flows

## Rollback and Fallback Procedures

### Immediate Rollback:
- Feature flags for each major component (graphiti, agui, selfdev, hermes-full)
- Ability to disable components via opencode.json configuration
- Database migration scripts with down procedures

### Fallback Options:
- If Graphiti proves too complex: Implement simplified JSON-file based episode storage
- If self-development engine too aggressive: Manual approval mode for all surface changes
- If Hermes integration problematic: Operate with OMO-only mode using existing plugins

## Estimated Timeline and Resources

### Timeline:
- Phase 1: 2 weeks (Weeks 1-2)
- Phase 2: 2 weeks (Weeks 3-4) 
- Phase 3: 2 weeks (Weeks 5-6)
- Phase 4: 2 weeks (Weeks 7-8)
- Phase 5: 4 weeks (Weeks 9-12)
- **Total: 12 weeks**

### Resource Requirements:
- 2 Full-stack developers (TypeScript/JavaScript/Python)
- 1 DevOps engineer for infrastructure and deployment
- 1 UX designer for dashboard and component design
- Part-time AI/ML consultant for LLM prompt engineering and validation

## Next Steps

1. **Immediate (Week 1)**:
   - Set up development environment for Graphiti service
   - Create basic AG-UI event bus skeleton
   - Begin Workflow Canvas implementation in frontend

2. **Short-term (Weeks 2-4)**:
   - Complete Phase 1 and Phase 2 deliverables
   - Integrate initial Graphiti memory hooks
   - Establish baseline dashboard with live agent visualization

3. **Medium-term (Weeks 5-8)**:
   - Complete Memory Bridge and self-development engine
   - Deploy Temporal Explorer and Trusted Component Catalog
   - Begin usage telemetry collection for self-development engine

4. **Long-term (Weeks 9-12)**:
   - Implement advanced features and optimizations
   - Conduct load testing and performance tuning
   - Prepare production deployment documentation and procedures

This implementation plan provides a structured approach to integrating the full PKA system into Ilium, building upon the existing OMO and Hermes foundation while adding the critical knowledge graph, event bus, and self-developing UI components that make the PKA system unique.