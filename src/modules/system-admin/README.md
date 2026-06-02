# System Administrator Agent Suite

This module provides a foundation for building agents in the Ilium/Helos system, with special consideration for the Hermes Agent as the primary system operator.

## Overview

The System Administrator Agent Suite provides:

1. **SystemAdministratorAgent** - The primary agent used by Hermes Agent to run and manage the system
2. **BaseAgent** - A foundation class that all other agents should extend
3. **Specialized Agents** - Examples of how to extend BaseAgent for specific functions (monitoring, analysis)
4. **Integration Examples** - Showing how modules can use these agents

## Agent Modes

All agents in this suite support two primary modes:

### Hermes Mode (Primary)
- Used by the Hermes Agent for running the system in production
- Optimized for stability, security, and performance
- Includes production-ready checks and validations
- Default mode when none is specified

### Opencode Mode (Development)
- Used for development and testing purposes
- Includes development-friendly checks and configurations
- Enables debugging tools and verbose logging
- Ideal for use with Opencode agents during development

## Core Components

### SystemAdministratorAgent
The main agent responsible for:
- System initialization and shutdown
- Starting/stopping the overall system
- Performing system health checks
- Managing system state and metrics
- Providing a foundation for system-level operations

### BaseAgent
All custom agents should extend this class, which provides:
- Standardized initialization and lifecycle management
- Task queuing and processing system
- Event-driven communication
- Metrics collection and reporting
- Error handling and logging
- Mode-aware configuration (hermes/opencode)

### Specialized Agents (Examples)
- **MonitoringAgent**: Extends BaseAgent for system monitoring responsibilities
- **AnalysisAgent**: Extends BaseAgent for system analysis and insight generation

## Usage Examples

### Creating a Custom Agent
```javascript
const { BaseAgent } = require('./baseAgent');

class MyCustomAgent extends BaseAgent {
  constructor(options) {
    super({ agentType: 'my-custom', ...options });
  }
  
  async _initializeAgent() {
    // Agent-specific initialization
  }
  
  _startProcessingLoop() {
    // Start your processing logic
  }
  
  _stopProcessingLoop() {
    // Stop your processing logic
  }
  
  async _executeTask(task) {
    // Execute specific task types
    switch (task.type) {
      case 'my-task-type':
        return await this._doMyTask(task.options);
      default:
        throw new Error(`Unknown task type: ${task.type}`);
    }
  }
}

// Usage
const agent = new MyCustomAgent({ mode: 'hermes' });
await agent.initialize();
await agent.start();
// Add tasks: agent.addTask({ type: 'my-task-type', description: 'Do something', priority: 'high' });
```

### Using Specialized Agents
```javascript
const { MonitoringAgent } = require('./agents/monitoringAgent');
const { AnalysisAgent } = require('./agents/analysisAgent');

// Monitoring agent
const monitor = new MonitoringAgent({ 
  mode: 'hermes',
  dependencies: {
    // Inject your actual dependencies here
    agentManager: agentManagerInstance,
    connectorManager: connectorManagerInstance
  }
});

await monitor.initialize();
await monitor.start();
// The monitoring agent will automatically collect metrics at its configured interval

// Analysis agent
const analyzer = new AnalysisAgent({ 
  mode: 'hermes',
  dependencies: {
    // Inject your actual dependencies here
    agentManager: agentManagerInstance,
    connectorManager: connectorManagerInstance
  }
});

await analyzer.initialize();
await analyzer.start();
// The analysis agent will automatically generate insights at its configured interval
```

## Integration with Hermes Agent

The Hermes Agent should primarily use the SystemAdministratorAgent to manage the system:

```javascript
const { SystemAdministratorAgent } = require('./systemAdminAgent');

// In Hermes Agent initialization
const systemAdmin = new SystemAdministratorAgent({ 
  mode: 'hermes', 
  dependencies: {
    // Inject actual system dependencies
    agentManager: agentManagerInstance,
    moduleRegistry: moduleRegistryInstance,
    connectorManager: connectorManagerInstance,
    systemOptimizer: systemOptimizerInstance
  }
});

await systemAdmin.initialize();
await systemAdmin.startSystem();

// The Hermes Agent can then:
 // - Check system status: systemAdmin.getSystemStatus()
 // - Execute admin tasks: systemAdmin.executeAdminTask('Perform system backup')
 // - Stop the system: await systemAdmin.stopSystem();
```

## Development Mode Usage

When using Opencode agents for development purposes, simply specify the opencode mode:

```javascript
// For development/testing with Opencode
const devSystemAdmin = new SystemAdministratorAgent({ 
  mode: 'opencode', 
  dependencies: {
    // Development dependencies
  }
});

await devSystemAdmin.initialize();
await devSystemAdmin.startSystem();
// This will use development-appropriate checks and configurations
```

## Best Practices

1. **Always specify the mode** - Be explicit about whether you're running in 'hermes' or 'opencode' mode
2. **Inject dependencies properly** - Pass actual service instances rather than empty objects in production
3. **Handle agent lifecycle** - Always initialize before starting, and shutdown properly when done
4. **Use events for communication** - Leverage the EventEmitter base class for loose coupling between agents
5. **Handle errors gracefully** - Implement proper error handling in your _executeTask methods
6. **Respect the mode** - Check this.mode when behavior should differ between hermes and opencode modes
7. **Keep agents focused** - Each agent should have a single, well-defined responsibility
8. **Use task queuing** - Offload work to the task queue rather than blocking the main thread
9. **Monitor agent health** - Use the getStatus() methods to monitor agent performance and health
10. **Clean up resources** - Always implement proper shutdown procedures to prevent resource leaks

## Extending the Suite

To add new agent types:
1. Create a new file in the `agents/` directory
2. Extend BaseAgent (or another specialized agent if appropriate)
3. Implement the required abstract methods:
   - `_initializeAgent()` - Agent-specific initialization
   - `_startProcessingLoop()` - Start your agent's main logic
   - `_stopProcessingLoop()` - Stop your agent's main logic
   - `_executeTask(task)` - Handle specific task types
4. Export your agent class from the module
5. Document any new task types your agent supports

## See Also

- `systemAdminAgent.js` - The main SystemAdministratorAgent implementation
- `baseAgent.js` - The foundation class for all agents
- `agents/monitoringAgent.js` - Example monitoring agent implementation
- `agents/analysisAgent.js` - Example analysis agent implementation
- `example-module/exampleModule.js` - Example of how to integrate these agents into a module