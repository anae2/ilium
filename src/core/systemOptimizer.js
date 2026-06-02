// System Optimizer for Ilium
// Analyzes and optimizes token and request usage for Helos
const { MetricsCollector } = require('./metricsCollector');

class SystemOptimizer {
  constructor() {
    this.metricsCollector = new MetricsCollector();
    this.lastMetrics = null;
    this.optimizationHistory = [];
  }
  
  // Collect current system metrics using enhanced collector
  async collectMetrics() {
    console.log('Collecting comprehensive system metrics...');
    
    // Collect metrics using the enhanced collector
    const metrics = await this.metricsCollector.collectMetrics();
    this.lastMetrics = metrics;
    
    // Extract key metrics for backward compatibility
    const keyMetrics = {
      tokenUsage: metrics.helos.tokenUsage.current,
      requestCount: metrics.helos.requestVolume.current,
      efficiencyScore: metrics.helos.tokenUsage.efficiency
    };
    
    console.log('Current metrics:', keyMetrics);
    return keyMetrics;
  }
  
  // Analyze metrics and identify optimization opportunities
  analyzeMetrics(metrics) {
    const opportunities = [];
    
    // Check for high token usage
    if (metrics.tokenUsage > 8000) {
      opportunities.push({
        type: 'token_usage',
        severity: 'high',
        description: 'Token usage is above optimal threshold',
        suggestion: 'Implement token caching and request batching'
      });
    }
    
    // Check for low efficiency
    if (metrics.efficiencyScore < 0.7) {
      opportunities.push({
        type: 'efficiency',
        severity: 'medium',
        description: 'System efficiency is below target',
        suggestion: 'Review and optimize request patterns'
      });
    }
    
    // Check for unusual request patterns
    if (metrics.requestCount > 400) {
      opportunities.push({
        type: 'request_volume',
        severity: 'medium',
        description: 'High request volume detected',
        suggestion: 'Implement request throttling and prioritization'
      });
    }
    
    return opportunities;
  }
  
  // Generate optimization tasks based on analysis
  generateOptimizationTasks(opportunities) {
    const tasks = [];
    
    opportunities.forEach(opportunity => {
      let taskDescription = '';
      
      switch (opportunity.type) {
        case 'token_usage':
          taskDescription = 'Implement token caching mechanism to reduce redundant token usage';
          break;
        case 'efficiency':
          taskDescription = 'Optimize request processing pipeline to improve efficiency score';
          break;
        case 'request_volume':
          taskDescription = 'Implement intelligent request queuing and prioritization system';
          break;
        default:
          taskDescription = `Address ${opportunity.type} issue`;
      }
      
      tasks.push({
        description: taskDescription,
        priority: opportunity.severity === 'high' ? 'high' : 
                   opportunity.severity === 'medium' ? 'medium' : 'low',
        type: 'optimization',
        metadata: opportunity
      });
    });
    
    return tasks;
  }
  
  // Run optimization cycle
  async optimize() {
    console.log('Starting system optimization cycle...');
    
    // Collect metrics
    const metrics = await this.collectMetrics();
    
    // Analyze for optimization opportunities
    const opportunities = this.analyzeMetrics(metrics);
    
    if (opportunities.length > 0) {
      console.log(`Found ${opportunities.length} optimization opportunities`);
      
      // Generate tasks for the agent manager
      const tasks = this.generateOptimizationTasks(opportunities);
      
      // In a real implementation, we would pass these tasks to the agent manager
      // For now, we'll just log them
      tasks.forEach(task => {
        console.log(`Generated optimization task: ${task.description}`);
      });
      
      // Record in history
      this.optimizationHistory.push({
        timestamp: new Date(),
        metrics: { ...metrics },
        opportunities,
        tasks
      });
    } else {
      console.log('No optimization opportunities found at this time');
    }
    
    // Schedule next optimization cycle
    setTimeout(() => this.optimize(), 30000); // Every 30 seconds
  }
  
  // Get optimization history
  getOptimizationHistory() {
    return this.optimizationHistory;
  }
  
  // Get current metrics
  getCurrentMetrics() {
    return this.lastMetrics ? { ...this.lastMetrics } : null;
  }
  
  // Get enhanced metrics (full detail)
  getEnhancedMetrics() {
    return this.lastMetrics;
  }
  
  // Get metrics history
  getMetricsHistory(length = 100) {
    return this.metricsCollector.getHistory(length);
  }
  
  // Generate insights from metrics
  generateInsights() {
    return this.metricsCollector.generateInsights();
  }
  
  // Generate project ideas based on metrics
  generateProjectIdeas() {
    return this.metricsCollector.generateProjectIdeas();
  }
  
  // Detect anomalies in metrics
  detectAnomalies(path, length = 100, threshold = 2) {
    return this.metricsCollector.detectAnomalies(path, length, threshold);
  }
}

module.exports = { SystemOptimizer };