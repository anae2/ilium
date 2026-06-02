# Ilium Interface Design

## Overview
This document describes the interfaces for the Ilium self-optimizing container system, including command-line interface, API interfaces, and communication protocols with Helos.

## Command-Line Interface (CLI)

### Commands

#### `ilium start`
Starts the Ilium self-development system in daemon mode.

```bash
ilium start
```

#### `ilium stop`
Stops the running Ilium system.

```bash
ilium stop
```

#### `ilium status`
Displays current system status including agent activity, task queue, and system metrics.

```bash
ilium status
```

#### `ilium tasks`
Shows detailed information about the task queue including pending, active, and completed tasks.

```bash
ilium tasks
```

#### `ilium metrics`
Displays system metrics including token usage, request counts, and optimization history.

```bash
ilium metrics
```

#### `ilium add-task "<description>" [--type TYPE] [--priority PRIORITY]`
Adds a manual development task to the queue.

```bash
ilium add-task "Implement new authentication module" --type feature --priority high
```

#### `ilium help`
Shows help information for all available commands.

```bash
ilium help
```

### Task Types
- `feature`: Implement new functionality
- `refactor`: Improve code structure without changing behavior
- `test`: Create or update tests
- `bug`: Fix identified issues
- `optimization`: Improve performance or resource usage
- `documentation`: Create or update documentation
- `dependency`: Manage package installations/updates
- `architecture`: Design system structure or components

### Priority Levels
- `high`: Critical tasks that should be executed immediately
- `medium`: Standard tasks with normal priority
- `low`: Background tasks that can be deferred

## Internal Component Interfaces

### Agent Manager Interface
Responsible for managing the lifecycle of specialized agents.

```javascript
// Methods
initializeTaskScheduler() - Sets up the task processing system
addDevelopmentTask(description, type, priority, metadata) - Adds task to queue
getTaskStatus(taskId) - Retrieves status of specific task
getQueueStats() - Returns queue statistics
stop() - Shuts down all agents and scheduler
```

### Task Scheduler Interface
Manages task queuing, prioritization, and agent assignment.

```javascript
// Methods
addTask(description, type, priority, metadata) - Adds new task
assignTasks() - Assigns pending tasks to appropriate agents
executeTask(task, agent) - Executes task using specified agent
getTaskStatus(taskId) - Retrieves task status
getQueueStats() - Returns queue statistics
startProcessing() - Begins task processing loop
stop() - Stops task processing
```

### Connector Manager Interface
Handles communication with Helos and external systems.

```javascript
// Methods
connectToHelos() - Establishes connection to Helos environment
disconnect() - Closes Helos connection
sendToHelos(message) - Sends message to Helos
receiveFromHelos() - Receives message from Helos
getConnectionStatus() - Returns connection status
registerConnector(id, connector) - Registers new connector
```

### System Optimizer Interface
Analyzes system performance and generates optimization tasks.

```javascript
// Methods
collectMetrics() - Gathers current system metrics
analyzeMetrics(metrics) - Identifies optimization opportunities
generateOptimizationTasks(opportunities) - Creates tasks from opportunities
optimize() - Runs optimization cycle
getCurrentMetrics() - Returns current system metrics
getOptimizationHistory() - Returns optimization history
```

## Helos Communication Protocol

Ilium communicates with Helos using a message-based protocol over a simulated connection at `C:\helos`.

### Message Format
All messages are JSON objects with the following structure:

```json
{
  "type": "message_type",
  "timestamp": "ISO_timestamp",
  "data": {
    // Message-specific data
  }
}
```

### Message Types
- `status_update`: Periodic updates on token usage, request counts, etc.
- `optimization_request`: Request for Ilium to optimize specific aspects
- `feature_request`: Request for new functionality
- `error_report`: Notification of issues in Helos system
- `configuration_update`: Updates to Helos configuration requiring Ilium adaptation

### Example Messages

#### Helos to Ilium (Status Update)
```json
{
  "type": "status_update",
  "timestamp": "2026-05-28T10:30:00Z",
  "data": {
    "tokenUsage": 7500,
    "requestCount": 420,
    "activeConnections": 15,
    "averageResponseTime": 125
  }
}
```

#### Ilium to Helos (Optimization Complete)
```json
{
  "type": "optimization_complete",
  "timestamp": "2026-05-28T10:35:00Z",
  "data": {
    "taskId": "task-1779921818814-0",
    "description": "Implemented token caching mechanism",
    "improvement": {
      "tokenUsageReduction": 25,
      "efficiencyGain": 15
    }
  }
}
```

## API Interface (Future Enhancement)

For future versions, Ilium will expose a RESTful API for programmatic access:

### Endpoints
- `GET /status` - System status
- `GET /tasks` - Task queue information
- `GET /metrics` - System metrics
- `POST /tasks` - Add new task
- `POST /optimize` - Trigger optimization cycle
- `GET /agents` - List available agents
- `GET /agents/:type` - Get agents by type

### Authentication
API access will require token-based authentication for security.

## Data Models

### Task Model
```javascript
{
  id: string,           // Unique identifier
  description: string,  // Task description
  type: string,         // Task type (feature, refactor, etc.)
  priority: string,     // Priority level (high, medium, low)
  status: string,       // Current status (pending, assigned, etc.)
  createdAt: Date,      // Creation timestamp
  assignedAgent: string,// ID of assigned agent (if any)
  result: object        // Task result (when completed)
}
```

### Agent Model
```javascript
{
  id: string,           // Unique identifier
  name: string,         // Agent type name
  type: string,         // Agent specialization
  description: string,  // Human-readable description
  model: string,        // AI model used
  tools: string[]       // Available capabilities
}
```

### Metrics Model
```javascript
{
  tokenUsage: number,   // Current token consumption
  requestCount: number, // Number of requests processed
  efficiencyScore: number // Efficiency ratio (0.0 to 1.0)
}
```

## Error Handling

All interfaces follow consistent error handling patterns:
- Synchronous methods throw exceptions for immediate errors
- Asynchronous methods reject promises with Error objects
- Error objects include message, code, and context information
- CLI commands display user-friendly error messages
- Internal errors are logged for debugging

## Security Considerations

1. **Input Validation**: All inputs are validated and sanitized
2. **Access Control**: Future API versions will implement authentication
3. **Secure Communication**: Helos connection uses secure protocols
4. **Data Protection**: Sensitive data is encrypted at rest
5. **Audit Logging**: All significant actions are logged for audit trails

## Extensibility

The interface is designed to be extensible:
- New agent types can be added to agents.json
- New CLI commands can be added to the command handler
- New message types can be added to the Helos protocol
- New API endpoints can be added following REST conventions

## Usage Examples

### Starting Development Mode
```bash
# Start Ilium in background
npm run dev

# Or using CLI directly
ilium start
```

### Monitoring System Status
```bash
# Check current status
ilium status

# Watch task progress
ilium tasks

# View performance metrics
ilium metrics
```

### Adding Custom Work
```bash
# Add a high-priority feature task
ilium add-task "Implement user authentication system" --type feature --priority high

# Add a documentation task
ilium add-task "Update API documentation for v2 endpoints" --type documentation --priority medium
```

### Stopping the System
```bash
# Gracefully shutdown
ilium stop

# Or with Ctrl+C when running in foreground
```