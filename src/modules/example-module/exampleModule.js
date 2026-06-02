// Example Module Demonstrating Integration with System Administrator Agent Suite
// This shows how any module that requires agents can use the base agent classes

const { MonitoringAgent } = require('../system-admin/agents/monitoringAgent');
const { AnalysisAgent } = require('../system-admin/agents/analysisAgent');
const { SystemAdministratorAgent } = require('../system-admin/systemAdminAgent');

class ExampleModule {
  /**
   * @param {Object} options - Configuration options
   * @param {string} options.mode - Operation mode: 'hermes' (primary) or 'opencode' (dev)
   */
  constructor({ mode = 'hermes' } = {}) {
    this.mode = mode;
    this.moduleId = `example-module-${mode}-${Date.now()}`;
    
    // Initialize the system administrator agent (this would typically be shared)
    this.systemAdmin = new SystemAdministratorAgent({ mode });
    
    // Initialize monitoring agent (example of a module that requires monitoring agent)
    this.monitoringAgent = new MonitoringAgent({ 
      mode,
      dependencies: {
        // In a real implementation, these would be actual service instances
        // For demonstration, we'll use placeholder objects
        agentManager: {}, // Would be injected AgentManager instance
        connectorManager: {} // Would be injected ConnectorManager instance
      }
    });
    
    // Initialize analysis agent (example of a module that requires analysis agent)
    this.analysisAgent = new AnalysisAgent({ 
      mode,
      dependencies: {
        // In a real implementation, these would be actual service instances
        agentManager: {}, // Would be injected AgentManager instance
        connectorManager: {} // Would be injected ConnectorManager instance
      }
    });
    
    // Set up event listeners for agent communication
    this._setupAgentCommunication();
    
    console.log(`[ExampleModule:${this.moduleId}] Initialized in ${this.mode} mode`);
  }
  
  /**
   * Set up communication between agents in this module
   * @private
   */
  _setupAgentCommunication() {
    // Monitoring agent -> Analysis agent: Send metrics for analysis
    this.monitoringAgent.on('metricsCollected', (data) => {
      // In a real implementation, we might buffer metrics or send them immediately
      // For demonstration, we'll just log that we received metrics
      console.log(`[ExampleModule:${this.moduleId}] Received metrics from monitoring agent`);
      
      // We could trigger analysis on new metrics here
      // this.analysisAgent.addTask({
      //   type: 'runAnalysisOnData',
      //   options: { data: data.metrics }
      // });
    });
    
    // Analysis agent -> Module: Send insights for action
    this.analysisAgent.on('insightsGenerated', (data) => {
      console.log(`[ExampleModule:${this.moduleId}] Received ${data.insights.length} insights from analysis agent`);
      
      // In a real implementation, we might:
      // - Display insights to users
      // - Trigger optimization tasks based on insights
      // - Store insights for reporting
    });
    
    // Monitoring agent alerts -> Module: Handle alerts
    this.monitoringAgent.on('alertsTriggered', (data) => {
      console.log(`[ExampleModule:${this.moduleId}] Received ${data.alerts.length} alerts from monitoring agent`);
      
      // In a real implementation, we might:
      // - Escalate critical alerts
      // - Trigger automated remediation
      // - Notify operators
    });
  }
  
  /**
   * Initialize the example module and all its agents
   * @returns {Promise<void>}
   */
  async initialize() {
    console.log(`[ExampleModule:${this.moduleId}] Initializing example module...`);
    
    // Initialize the system administrator agent
    await this.systemAdmin.initialize();
    
    // Initialize monitoring agent
    await this.monitoringAgent.initialize();
    
    // Initialize analysis agent
    await this.analysisAgent.initialize();
    
    // Start all agents
    await this.systemAdmin.startSystem();
    await this.monitoringAgent.start();
    await this.analysisAgent.start();
    
    // Add some initial tasks to demonstrate the agent system
    await this._addInitialTasks();
    
    console.log(`[ExampleModule:${this.moduleId}] Example module initialized and running`);
  }
  
  /**
   * Add some initial tasks to demonstrate the agent system
   * @private
   */
  async _addInitialTasks() {
    // Add a monitoring task
    this.monitoringAgent.addTask({
      type: 'getMetrics',
      description: 'Get current system metrics',
      priority: 'high'
    });
    
    // Add an analysis task
    this.analysisAgent.addTask({
      type: 'getInsights',
      description: 'Get current system insights',
      priority: 'medium'
    });
    
    // Add a custom task
    this.monitoringAgent.addTask({
      type: 'setMonitoringInterval',
      description: 'Set monitoring interval to 10 seconds',
      priority: 'medium',
      options: {
        interval: 10000 // 10 seconds
      }
    });
  }
  
  /**
   * Get the status of the example module and all its agents
   * @returns {Object} Combined status information
   */
  getStatus() {
    return {
      moduleId: this.moduleId,
      mode: this.mode,
      systemAdmin: this.systemAdmin.getSystemStatus(),
      monitoringAgent: this.monitoringAgent.getMonitoringStatus(),
      analysisAgent: this.analysisAgent.getAnalysisStatus()
    };
  }
  
  /**
   * Shutdown the example module and all its agents
   * @returns {Promise<void>}
   */
  async shutdown() {
    console.log(`[ExampleModule:${this.moduleId}] Shutting down example module...`);
    
    // Stop all agents in reverse order of initialization
    await this.analysisAgent.shutdown();
    await this.monitoringAgent.shutdown();
    await this.systemAdmin.shutdown();
    
    console.log(`[ExampleModule:${this.moduleId}] Example module shut down`);
  }
}

module.exports = { ExampleModule };