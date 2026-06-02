// Agent Manager for Ilium
// Manages OpenCode agents for self-development
const { TaskScheduler } = require('./taskScheduler');
const fs = require('fs');
const path = require('path');

class AgentManager {
  constructor() {
    this.agents = new Map();
    this.taskScheduler = null;
    this.agentTypes = this.loadAgentTypes();
    // Auto-create agent instances for each type
    this.initializeAgentInstances();
  }
  
  // Load agent types from configuration
  loadAgentTypes() {
    try {
      const configPath = path.join(__dirname, '..', '..', 'agents.json');
      const configData = fs.readFileSync(configPath, 'utf8');
      const config = JSON.parse(configData);
      
      // Create a map of agent name to configuration
      const agentTypes = new Map();
      config.agents.forEach(agent => {
        agentTypes.set(agent.name, agent);
      });
      
      return agentTypes;
    } catch (error) {
      console.error('Failed to load agent types configuration:', error);
      return new Map();
    }
  }
  
  // Initialize agent instances for each type
  initializeAgentInstances() {
    this.agentTypes.forEach((config, typeName) => {
      // Create one instance of each agent type
      this.createAgent(typeName);
    });
    console.log(`Initialized ${this.agents.size} agent instances`);
  }
  
  // Register a new agent instance
  registerAgent(agentInstance) {
    // Use the agent's name as ID if not explicitly set
    const agentId = agentInstance.id || agentInstance.name;
    this.agents.set(agentId, agentInstance);
    console.log(`Registered agent: ${agentId}`);
  }
  
  // Create and register an agent instance based on type
  createAgent(agentTypeName, instanceId = null) {
    const agentType = this.agentTypes.get(agentTypeName);
    if (!agentType) {
      throw new Error(`Unknown agent type: ${agentTypeName}`);
    }
    
    // In a real implementation, we would instantiate the actual agent class
    // For now, we'll create a simple agent object that represents the agent type
    const agentInstance = {
      id: instanceId || `${agentTypeName}-${Date.now()}-${Math.floor(Math.random() * 1000)}`,
      name: agentType.name,
      type: agentTypeName,
      description: agentType.description,
      model: agentType.model,
      tools: agentType.tools
    };
    
    this.registerAgent(agentInstance);
    return agentInstance;
  }
  
  // Initialize the task scheduler
  initializeTaskScheduler() {
    this.taskScheduler = new TaskScheduler(this);
    this.taskScheduler.startProcessing();
    console.log('Task scheduler initialized');
  }
  
  // Add a development task to the scheduler
  addDevelopmentTask(taskDescription, taskType = 'feature', priority = 'medium', metadata = {}) {
    return this.taskScheduler.addTask(taskDescription, taskType, priority, metadata);
  }
  
  // Get task status
  getTaskStatus(taskId) {
    return this.taskScheduler.getTaskStatus(taskId);
  }
  
  // Get queue statistics
  getQueueStats() {
    return this.taskScheduler.getQueueStats();
  }
  
  // Stop all agents and scheduler
  async stop() {
    console.log('Stopping all agents and task scheduler...');
    if (this.taskScheduler) {
      this.taskScheduler.stop();
    }
    this.agents.clear();
  }
}

module.exports = { AgentManager };