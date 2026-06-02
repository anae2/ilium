// CLI Interface for Ilium
// Provides command-line interface for interacting with the Ilium self-development system

const { AgentManager } = require('./agents/agentManager');
const { ConnectorManager } = require('./connectors/connectorManager');
const { SystemOptimizer } = require('./core/systemOptimizer');
const fs = require('fs');
const path = require('path');

class IliumCLI {
  constructor() {
    this.agentManager = null;
    this.connectorManager = null;
    this.systemOptimizer = null;
    this.isRunning = false;
  }
  
  // Initialize Ilium components
  async initialize() {
    console.log('Initializing Ilium CLI...');
    
    this.agentManager = new AgentManager();
    this.connectorManager = new ConnectorManager();
    this.systemOptimizer = new SystemOptimizer();
    
    // Initialize agent manager with task scheduler
    this.agentManager.initializeTaskScheduler();
    
    // Connect to Helos
    await this.connectorManager.connectToHelos();
    
    console.log('Ilium CLI initialized successfully');
  }
  
  // Start the Ilium system
  async start() {
    if (this.isRunning) {
      console.log('Ilium is already running');
      return;
    }
    
    await this.initialize();
    this.isRunning = true;
    
    console.log('Starting Ilium self-development system...');
    
    // Start system optimization cycle
    this.systemOptimizer.optimize();
    
    // Add some initial tasks to demonstrate
    this.agentManager.addDevelopmentTask(
      'Analyze current system performance and identify bottlenecks',
      'optimization',
      'high'
    );
    
    this.agentManager.addDevelopmentTask(
      'Create documentation for the agent coding suite',
      'documentation',
      'medium'
    );
    
    console.log('Ilium is now running in development mode');
    console.log('Use Ctrl+C to stop');
    console.log('Available commands: status, tasks, metrics, help');
  }
  
  // Stop the Ilium system
  async stop() {
    if (!this.isRunning) {
      console.log('Ilium is not running');
      return;
    }
    
    console.log('Stopping Ilium...');
    await this.agentManager.stop();
    await this.connectorManager.disconnect();
    this.isRunning = false;
    console.log('Ilium stopped');
  }
  
  // Show system status
  async status() {
    if (!this.isRunning) {
      console.log('Ilium is not running');
      return;
    }
    
    console.log('=== Ilium System Status ===');
    console.log(`Status: Running`);
    console.log(`Uptime: ${process.uptime().toFixed(2)} seconds`);
    
    // Agent manager stats
    const queueStats = this.agentManager.getQueueStats();
    console.log(`\\nTask Queue:`);
    console.log(`  Pending: ${queueStats.pending}`);
    console.log(`  Active: ${queueStats.active}`);
    console.log(`  Completed: ${queueStats.completed}`);
    console.log(`  By Priority:`);
    console.log(`    High: ${queueStats.byPriority.high}`);
    console.log(`    Medium: ${queueStats.byPriority.medium}`);
    console.log(`    Low: ${queueStats.byPriority.low}`);
    
    // Connector status
    const connStatus = this.connectorManager.getConnectionStatus();
    console.log(`\\nHelos Connection:`);
    console.log(`  Status: ${connStatus.status}`);
    if (connStatus.status === 'connected') {
      console.log(`  Endpoint: ${connStatus.endpoint}`);
      console.log(`  Connected: ${new Date(connStatus.connectedAt).toLocaleTimeString()}`);
    }
    
    // System metrics
    const metrics = this.systemOptimizer.getCurrentMetrics();
    console.log(`\\nSystem Metrics:`);
    console.log(`  Token Usage: ${metrics.tokenUsage.toFixed(2)}`);
    console.log(`  Request Count: ${metrics.requestCount}`);
    console.log(`  Efficiency Score: ${(metrics.efficiencyScore * 100).toFixed(1)}%`);
    
    // Optimization history
    const history = this.systemOptimizer.getOptimizationHistory();
    if (history.length > 0) {
      console.log(`\\nRecent Optimizations: ${history.length} cycles completed`);
      const latest = history[history.length - 1];
      console.log(`  Last optimization: ${new Date(latest.timestamp).toLocaleTimeString()}`);
      console.log(`  Opportunities found: ${latest.opportunities.length}`);
    }
  }
  
  // Show task details
  async tasks() {
    if (!this.isRunning) {
      console.log('Ilium is not running');
      return;
    }
    
    console.log('=== Task Queue Details ===');
    
    // Pending tasks
    // Note: In a real implementation, we'd need to expose the task queue properly
    // For now, we'll show what we can from the stats
    const queueStats = this.agentManager.getQueueStats();
    console.log(`Pending Tasks: ${queueStats.pending}`);
    console.log(`Active Tasks: ${queueStats.active}`);
    console.log(`Completed Tasks: ${queueStats.completed}`);
    
    if (queueStats.pending > 0 || queueStats.active > 0) {
      console.log(`\\nUse 'ilium tasks --detail' for more information (not yet implemented)`);
    }
  }
  
  // Show detailed metrics
  async metrics() {
    if (!this.isRunning) {
      console.log('Ilium is not running');
      return;
    }
    
    console.log('=== System Metrics ===');
    
    const metrics = this.systemOptimizer.getCurrentMetrics();
    console.log(`Token Usage: ${metrics.tokenUsage.toFixed(2)}`);
    console.log(`Request Count: ${metrics.requestCount}`);
    console.log(`Efficiency Score: ${(metrics.efficiencyScore * 100).toFixed(1)}%`);
    
    const history = this.systemOptimizer.getOptimizationHistory();
    console.log(`\\nOptimization History (last 5):`);
    const recent = history.slice(-5).reverse();
    recent.forEach((entry, index) => {
      console.log(`  ${index + 1}. ${new Date(entry.timestamp).toLocaleTimeString()} ` +
        `- ${entry.opportunities.length} opportunities`);
    });
  }
  
  // Add a development task manually
  async addTask(description, type = 'feature', priority = 'medium') {
    if (!this.isRunning) {
      console.log('Ilium is not running. Start it first with "ilium start"');
      return;
    }
    
    const taskId = this.agentManager.addDevelopmentTask(description, type, priority);
    console.log(`Task added with ID: ${taskId}`);
    console.log(`Description: ${description}`);
    console.log(`Type: ${type}`);
    console.log(`Priority: ${priority}`);
  }
  
  // Show help
  help() {
    console.log('=== Ilium CLI Help ===');
    console.log('');
    console.log('Usage:');
    console.log('  ilium start          Start the Ilium self-development system');
    console.log('  ilium stop           Stop the Ilium system');
    console.log('  ilium status         Show current system status');
    console.log('  ilium tasks          Show task queue information');
    console.log('  ilium metrics        Show system metrics and optimization history');
    console.log('  ilium add-task <desc> [--type TYPE] [--priority PRIORITY]');
    console.log('                       Add a manual development task');
    console.log('  ilium help           Show this help message');
    console.log('');
    console.log('Examples:');
    console.log('  ilium start');
    console.log('  ilium status');
    console.log('  ilium add-task "Implement new API endpoint" --type feature --priority high');
    console.log('');
    console.log('Task Types:');
    console.log('  feature, refactor, test, bug, optimization, documentation, dependency, architecture');
    console.log('');
    console.log('Priorities:');
    console.log('  high, medium, low');
  }
  
  // Handle shutdown gracefully
  async shutdown() {
    if (this.isRunning) {
      await this.stop();
    }
    process.exit(0);
  }
}

// Command line interface
async function runCLI() {
  const ilium = new IliumCLI();
  
  // Handle shutdown signals
  process.on('SIGINT', async () => {
    await ilium.shutdown();
  });
  
  process.on('SIGTERM', async () => {
    await ilium.shutdown();
  });
  
  // Parse command line arguments
  const args = process.argv.slice(2);
  const command = args[0];
  
  try {
    switch (command) {
      case 'start':
        await ilium.start();
        // Keep process running
        break;
        
      case 'stop':
        await ilium.stop();
        break;
        
      case 'status':
        await ilium.initialize();
        await ilium.status();
        await ilium.agentManager.stop();
        await ilium.connectorManager.disconnect();
        break;
        
      case 'tasks':
        await ilium.initialize();
        await ilium.tasks();
        await ilium.agentManager.stop();
        await ilium.connectorManager.disconnect();
        break;
        
      case 'metrics':
        await ilium.initialize();
        await ilium.metrics();
        await ilium.agentManager.stop();
        await ilium.connectorManager.disconnect();
        break;
        
       case 'ui':
         if (!args[1]) {
           console.log('Error: UI command required');
           console.log('Usage: ilium ui "<command>"');
           process.exit(1);
         }
         
         const uiCommand = args.slice(1).join(' ');
         
         await ilium.initialize();
         // Publish UI command to MCP topic
         await ilium.connectorManager.publishUICommand(uiCommand);
         await ilium.connectorManager.disconnect();
         break;
         
       case 'add-task':
         if (!args[1]) {
           console.log('Error: Task description required');
           console.log('Usage: ilium add-task "<description>" [--type TYPE] [--priority PRIORITY]');
           process.exit(1);
         }
         
         const description = args[1];
         let type = 'feature';
         let priority = 'medium';
         
         // Parse options
         for (let i = 2; i < args.length; i++) {
           if (args[i] === '--type' && args[i + 1]) {
             type = args[i + 1];
             i++;
           } else if (args[i] === '--priority' && args[i + 1]) {
             priority = args[i + 1];
             i++;
           }
         }
         
         await ilium.initialize();
         await ilium.addTask(description, type, priority);
         await ilium.agentManager.stop();
         await ilium.connectorManager.disconnect();
         break;
         
       case 'help':
       default:
         ilium.help();
         break;
    }
  } catch (error) {
    console.error('Error:', error.message);
    process.exit(1);
  }
}

// If this file is run directly, start the CLI
if (require.main === module) {
  runCLI();
}

module.exports = { IliumCLI };