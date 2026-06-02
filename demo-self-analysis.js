// Demo script showing Ilium's self-monitoring and self-analysis capabilities

const { AgentManager } = require('./src/agents/agentManager');
const { SystemOptimizer } = require('./src/core/systemOptimizer');

async function runSelfAnalysisDemo() {
  console.log('=== Ilium Self-Monitoring and Self-Analysis Demo ===\n');
  
  // Create agent manager
  const agentManager = new AgentManager();
  
  // Initialize the task scheduler
  agentManager.initializeTaskScheduler();
  
  // Create system optimizer for self-monitoring
  const systemOptimizer = new SystemOptimizer();
  
  console.log('Ilium Self-Monitoring System Initialized\n');
  
  // Collect initial metrics
  console.log('Collecting initial system metrics...');
  const initialMetrics = await systemOptimizer.collectMetrics();
  console.log('Initial metrics collected\n');
  
  // Run self-analysis
  console.log('Running self-analysis...');
  const insights = systemOptimizer.generateInsights();
  const ideas = systemOptimizer.generateProjectIdeas();
  
  // Display insights
  console.log(`\n=== Generated Insights (${insights.length}) ===\n`);
  if (insights.length > 0) {
    insights.forEach((insight, index) => {
      console.log(`${index + 1}. [${insight.type.toUpperCase()}] ${insight.message}`);
      console.log(`   Suggestion: ${insight.suggestion}`);
      console.log(`   Metric: ${insight.metric} = ${insight.value}\n`);
    });
  } else {
    console.log('No insights generated at this time.\n');
  }
  
  // Display project ideas
  console.log(`=== Generated Project Ideas (${ideas.length}) ===\n`);
  if (ideas.length > 0) {
    ideas.forEach((idea, index) => {
      console.log(`${index + 1}. [${idea.priority.toUpperCase()}] ${idea.title}`);
      console.log(`   Description: ${idea.description}`);
      console.log(`   Motivation: ${idea.motivation}`);
      console.log(`   Estimated Impact: ${idea.estimatedImpact}`);
      console.log(`   Related Metrics: ${idea.relatedMetrics.join(', ')}\n`);
    });
  } else {
    console.log('No project ideas generated at this time.\n');
  }
  
  // Show how these could be turned into development tasks
  console.log('=== Converting Top Ideas to Development Tasks ===\n');
  if (ideas.length > 0) {
    const topIdea = ideas[0]; // Take the first idea
    console.log(`Based on the top idea: "${topIdea.title}"`);
    console.log(`Creating development task...`);
    
    const taskId = agentManager.addDevelopmentTask(
      topIdea.description,
      'feature',
      topIdea.priority,
      {
        source: 'self-analysis',
        relatedMetrics: topIdea.relatedMetrics,
        estimatedImpact: topIdea.estimatedImpact
      }
    );
    
    console.log(`Task created with ID: ${taskId}`);
    
    // Show some stats
    const stats = agentManager.getQueueStats();
    console.log(`\nTask Queue Stats:`);
    console.log(`  Pending: ${stats.pending}`);
    console.log(`  Active: ${stats.active}`);
    console.log(`  Completed: ${stats.completed}`);
  }
  
  // Wait briefly to show task processing
  console.log(`\nProcessing tasks for 5 seconds...\n`);
  await new Promise(resolve => setTimeout(resolve, 5000));
  
  // Final stats
  const finalStats = agentManager.getQueueStats();
  console.log(`Final Task Queue Stats:`);
  console.log(`  Pending: ${finalStats.pending}`);
  console.log(`  Active: ${finalStats.active}`);
  console.log(`  Completed: ${finalStats.completed}`);
  
  // Clean up
  await agentManager.stop();
  console.log('\nSelf-analysis demo completed.');
}

// Run the demo
runSelfAnalysisDemo().catch(console.error);