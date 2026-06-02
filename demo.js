// Demo script for Ilium Agent Coding Suite
// Shows how to use the agent system for self-development

const { AgentManager } = require('./src/agents/agentManager');

async function runDemo() {
  console.log('=== Ilium Agent Coding Suite Demo ===\n');
  
  // Create agent manager
  const agentManager = new AgentManager();
  
  // Initialize the task scheduler
  agentManager.initializeTaskScheduler();
  
  console.log('Agent Manager initialized with task scheduler\n');
  
  // Add some demo tasks
  console.log('Adding demo development tasks...\n');
  
  agentManager.addDevelopmentTask(
    'Create a utility function for formatting timestamps',
    'feature',
    'medium',
    { targetFile: 'src/utils/dateUtils.js' }
  );
  
  agentManager.addDevelopmentTask(
    'Write tests for the new timestamp utility',
    'test',
    'medium',
    { targetFile: 'src/utils/dateUtils.js' }
  );
  
  agentManager.addDevelopmentTask(
    'Optimize the timestamp formatting function for performance',
    'optimization',
    'low',
    { targetFile: 'src/utils/dateUtils.js' }
  );
  
  // Show initial stats
  console.log('Initial Task Queue Stats:');
  console.log(agentManager.getQueueStats());
  console.log();
  
  // Wait a bit to see tasks being processed
  console.log('Processing tasks for 20 seconds...\n');
  
  await new Promise(resolve => setTimeout(resolve, 20000));
  
  // Show final stats
  console.log('Final Task Queue Stats:');
  console.log(agentManager.getQueueStats());
  console.log();
  
  // Show some completed tasks
  const stats = agentManager.getQueueStats();
  if (stats.completed > 0) {
    console.log(`Successfully completed ${stats.completed} tasks!`);
  }
  
  // Clean up
  await agentManager.stop();
  console.log('\nDemo completed.');
}

// Run the demo
runDemo().catch(console.error);