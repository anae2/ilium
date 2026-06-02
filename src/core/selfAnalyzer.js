// Self Analyzer for Ilium
// Uses metrics to generate insights and project ideas for self-improvement

const { SystemOptimizer } = require('./systemOptimizer');

class SelfAnalyzer {
  constructor() {
    this.systemOptimizer = new SystemOptimizer();
    this.analysisInterval = null;
    this.isRunning = false;
  }
  
  // Initialize the self-analyzer
  initialize() {
    console.log('Initializing self-analyzer...');
    this.startAnalysisCycle();
    this.isRunning = true;
  }
  
  // Start the analysis cycle
  startAnalysisCycle() {
    console.log('Starting self-analysis cycle...');
    
    // Run analysis immediately
    this.runAnalysis();
    
    // Schedule periodic analysis (every 5 minutes)
    this.analysisInterval = setInterval(() => {
      this.runAnalysis();
    }, 5 * 60 * 1000); // 5 minutes
  }
  
  // Run a single analysis cycle
  async runAnalysis() {
    try {
      console.log('Running self-analysis...');
      
      // Get enhanced metrics
      const metrics = this.systemOptimizer.getEnhancedMetrics();
      if (!metrics) {
        console.log('No metrics available for analysis');
        return;
      }
      
      // Generate insights
      const insights = this.systemOptimizer.generateInsights();
      
      // Generate project ideas
      const ideas = this.systemOptimizer.generateProjectIdeas();
      
      // Log insights
      if (insights.length > 0) {
        console.log(`Generated ${insights.length} insights:`);
        insights.forEach(insight => {
          console.log(`  - [${insight.type.toUpperCase()}] ${insight.message}`);
        });
      } else {
        console.log('No insights generated in this cycle');
      }
      
      // Log project ideas
      if (ideas.length > 0) {
        console.log(`Generated ${ideas.length} project ideas:`);
        ideas.forEach(idea => {
          console.log(`  - [${idea.priority.toUpperCase()}] ${idea.title}`);
          console.log(`    ${idea.description}`);
        });
        
        // Optionally, we could add the top idea as a development task
        // For now, we'll just log them
        // In a more advanced system, we could prioritize and add tasks automatically
      } else {
        console.log('No project ideas generated in this cycle');
      }
      
      // Check for anomalies in critical metrics
      this.checkForAnomalies();
    } catch (error) {
      console.error('Error during self-analysis:', error);
    }
  }
  
  // Check for anomalies in critical metrics
  checkForAnomalies() {
    const criticalMetrics = [
      'system.cpuUsage',
      'system.memoryUsage',
      'application.taskFailureRate',
      'helos.tokenUsage.efficiency',
      'helos.responseTimes.average'
    ];
    
    let anomalyFound = false;
    criticalMetrics.forEach(metric => {
      const anomalies = this.systemOptimizer.detectAnomalies(metric, 50, 2.5); // Last 50 points, 2.5 sigma
      if (anomalies.length > 0) {
        anomalyFound = true;
        console.log(`Anomaly detected in ${metric}: ${anomalies.length} anomalous points`);
        // In a real system, we might generate a task to investigate
      }
    });
    
    if (!anomalyFound) {
      console.log('No significant anomalies detected in critical metrics');
    }
  }
  
  // Stop the analysis cycle
  async stop() {
    console.log('Stopping self-analyzer...');
    if (this.analysisInterval) {
      clearInterval(this.analysisInterval);
      this.analysisInterval = null;
    }
    this.isRunning = false;
  }
  
  // Get the latest insights
  getLatestInsights() {
    return this.systemOptimizer.generateInsights();
  }
  
  // Get the latest project ideas
  getLatestProjectIdeas() {
    return this.systemOptimizer.generateProjectIdeas();
  }
}

module.exports = { SelfAnalyzer };