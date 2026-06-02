// Enhanced Metrics Collector for Ilium
// Gathers comprehensive system data for self-monitoring and analysis

const os = require('os');
const fs = require('fs');

class MetricsCollector {
  constructor() {
    this.metricsHistory = [];
    this.maxHistoryLength = 1000; // Keep last 1000 data points
  }
  
  // Collect comprehensive system metrics
  async collectMetrics() {
    const timestamp = new Date();
    
    // System-level metrics
    const systemMetrics = await this.collectSystemMetrics();
    
    // Application-level metrics
    const appMetrics = await this.collectApplicationMetrics();
    
    // Helos-specific metrics (simulated)
    const helosMetrics = await this.collectHelosMetrics();
    
    // Combine all metrics
    const metrics = {
      timestamp: timestamp.toISOString(),
      system: systemMetrics,
      application: appMetrics,
      helos: helosMetrics
    };
    
    // Add to history
    this.addToHistory(metrics);
    
    return metrics;
  }
  
  // Collect system-level metrics (CPU, memory, etc.)
  async collectSystemMetrics() {
    return {
      cpuUsage: os.loadavg()[0], // 1-minute load average
      freeMemory: os.freemem(),
      totalMemory: os.totalmem(),
      memoryUsage: (os.totalmem() - os.freemem()) / os.totalmem(),
      uptime: os.uptime(),
      platform: os.platform(),
      arch: os.arch()
    };
  }
  
  // Collect application-level metrics
  async collectApplicationMetrics() {
    // In a real implementation, this would gather data from:
    // - Agent manager (task queue stats, agent performance)
    // - Module registry (module load times, error rates)
    // - Connector manager (connection status, message rates)
    // - Custom application metrics
    
    // For now, we'll simulate enhanced application metrics
    return {
      // Task processing metrics
      taskQueueDepth: Math.floor(Math.random() * 20),
      tasksCompletedPerMinute: Math.floor(Math.random() * 15),
      averageTaskCompletionTime: Math.random() * 5000 + 1000, // 1-6 seconds
      taskFailureRate: Math.random() * 0.1, // 0-10%
      
      // Agent performance metrics
      activeAgents: Math.floor(Math.random() * 8),
      agentUtilization: Math.random() * 0.8 + 0.2, // 20-100%
      
      // Module system metrics
      loadedModules: Math.floor(Math.random() * 10),
      moduleLoadTime: Math.random() * 100 + 50, // 50-150ms
      moduleErrorRate: Math.random() * 0.05, // 0-5%
      
      // Connector metrics
      connectorLatency: Math.random() * 50 + 10, // 10-60ms
      messageThroughput: Math.floor(Math.random() * 100),
      connectionStability: Math.random() * 0.2 + 0.8, // 80-100%
      
      // Custom application metrics
      featureDevelopmentRate: Math.floor(Math.random() * 5),
      refactoringActivity: Math.floor(Math.random() * 3),
      testCoverage: Math.random() * 0.3 + 0.6, // 60-90%
      documentationCompleteness: Math.random() * 0.4 + 0.5 // 50-90%
    };
  }
  
  // Collect Helos-specific metrics (simulated)
  async collectHelosMetrics() {
    // In a real implementation, this would query the actual Helos system
    // For now, we'll simulate realistic Helos metrics
    
    return {
      tokenUsage: {
        current: Math.random() * 10000,
        perMinute: Math.random() * 500,
        trend: this.calculateTrend('tokenUsage'),
        efficiency: Math.random() * 0.5 + 0.5 // 50-100%
      },
      requestVolume: {
        current: Math.floor(Math.random() * 1000),
        perMinute: Math.floor(Math.random() * 100),
        peakHourly: Math.floor(Math.random() * 2000),
        trend: this.calculateTrend('requestVolume')
      },
      responseTimes: {
        average: Math.random() * 200 + 50, // 50-250ms
        p95: Math.random() * 500 + 100, // 100-600ms
        p99: Math.random() * 1000 + 200, // 200-1200ms
        trend: this.calculateTrend('responseTime')
      },
      errorRates: {
        clientErrors: Math.random() * 0.02, // 0-2%
        serverErrors: Math.random() * 0.01, // 0-1%
        timeoutErrors: Math.random() * 0.005 // 0-0.5%
      },
      resourceUtilization: {
        cpu: Math.random() * 0.8,
        memory: Math.random() * 0.7,
        storage: Math.random() * 0.6
      },
      coherenceMetrics: {
        featureConsistency: Math.random() * 0.3 + 0.7, // 70-100%
        apiStability: Math.random() * 0.2 + 0.8, // 80-100%
        documentationSync: Math.random() * 0.25 + 0.75 // 75-100%
      }
    };
  }
  
  // Calculate trend for a metric (simplified)
  calculateTrend(metricType) {
    // In a real implementation, this would analyze historical data
    // For now, return a simulated trend
    const trends = ['increasing', 'decreasing', 'stable', 'volatile'];
    const weights = [0.3, 0.2, 0.4, 0.1]; // More likely to be stable
    return this.weightedRandom(trends, weights);
  }
  
  // Helper for weighted random selection
  weightedRandom(items, weights) {
    let total = 0;
    for (let w of weights) total += w;
    
    let random = Math.random() * total;
    for (let i = 0; i < items.length; i++) {
      if (random < weights[i]) return items[i];
      random -= weights[i];
    }
    return items[items.length - 1];
  }
  
  // Add metrics to history
  addToHistory(metrics) {
    this.metricsHistory.push(metrics);
    
    // Trim history if too long
    if (this.metricsHistory.length > this.maxHistoryLength) {
      this.metricsHistory = this.metricsHistory.slice(-this.maxHistoryLength);
    }
  }
  
  // Get metrics history
  getHistory(length = 100) {
    return this.metricsHistory.slice(-length);
  }
  
  // Get metric history for a specific path
  getMetricHistory(path, length = 100) {
    const history = this.getHistory(length);
    return history.map(entry => {
      let value = entry;
      const pathParts = path.split('.');
      for (let part of pathParts) {
        if (value && value[part] !== undefined) {
          value = value[part];
        } else {
          value = undefined;
          break;
        }
      }
      return {
        timestamp: entry.timestamp,
        value: value
      };
    }).filter(entry => entry.value !== undefined);
  }
  
  // Calculate statistics for a metric over time
  calculateStatistics(path, length = 100) {
    const history = this.getMetricHistory(path, length);
    if (history.length === 0) return null;
    
    const values = history.map(h => h.value);
    const sum = values.reduce((a, b) => a + b, 0);
    const mean = sum / values.length;
    
    // Calculate variance
    const variance = values.reduce((sum, v) => sum + Math.pow(v - mean, 2), 0) / values.length;
    const stdDev = Math.sqrt(variance);
    
    return {
      count: values.length,
      mean: mean,
      min: Math.min(...values),
      max: Math.max(...values),
      stdDev: stdDev,
      variance: variance,
      latest: values[values.length - 1]
    };
  }
  
  // Detect anomalies in a metric series
  detectAnomalies(path, length = 100, threshold = 2) {
    const stats = this.calculateStatistics(path, length);
    if (!stats) return [];
    
    const history = this.getMetricHistory(path, length);
    const anomalies = [];
    
    history.forEach((point, index) => {
      const deviation = Math.abs(point.value - stats.mean);
      if (deviation > threshold * stats.stdDev) {
        anomalies.push({
          index: index,
          timestamp: point.timestamp,
          value: point.value,
          deviation: deviation,
          expectedRange: [stats.mean - threshold * stats.stdDev, stats.mean + threshold * stats.stdDev]
        });
      }
    });
    
    return anomalies;
  }
  
  // Generate insights from metrics
  generateInsights() {
    const insights = [];
    
    // Check system health
    const cpuStats = this.calculateStatistics('system.cpuUsage', 50);
    if (cpuStats && cpuStats.mean > 0.8) {
      insights.push({
        type: 'warning',
        category: 'performance',
        message: 'High CPU usage detected',
        suggestion: 'Consider optimizing CPU-intensive processes or scaling resources',
        metric: 'system.cpuUsage',
        value: cpuStats.mean.toFixed(2)
      });
    }
    
    const memoryStats = this.calculateStatistics('system.memoryUsage', 50);
    if (memoryStats && memoryStats.mean > 0.85) {
      insights.push({
        type: 'warning',
        category: 'resource',
        message: 'High memory usage detected',
        suggestion: 'Check for memory leaks or consider increasing memory allocation',
        metric: 'system.memoryUsage',
        value: (memoryStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    // Check application health
    const taskFailureStats = this.calculateStatistics('application.taskFailureRate', 50);
    if (taskFailureStats && taskFailureStats.mean > 0.05) {
      insights.push({
        type: 'warning',
        category: 'reliability',
        message: 'Elevated task failure rate',
        suggestion: 'Investigate failing tasks and improve error handling',
        metric: 'application.taskFailureRate',
        value: (taskFailureStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    const agentUtilizationStats = this.calculateStatistics('application.agentUtilization', 50);
    if (agentUtilizationStats && agentUtilizationStats.mean < 0.3) {
      insights.push({
        type: 'info',
        category: 'efficiency',
        message: 'Low agent utilization detected',
        suggestion: 'Consider reducing agent count or increasing task generation',
        metric: 'application.agentUtilization',
        value: (agentUtilizationStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    // Check Helos health
    const tokenEfficiencyStats = this.calculateStatistics('helos.tokenUsage.efficiency', 50);
    if (tokenEfficiencyStats && tokenEfficiencyStats.mean < 0.6) {
      insights.push({
        type: 'warning',
        category: 'optimization',
        message: 'Low token efficiency in Helos interactions',
        suggestion: 'Implement token caching or request batching to improve efficiency',
        metric: 'helos.tokenUsage.efficiency',
        value: (tokenEfficiencyStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    const responseTimeStats = this.calculateStatistics('helos.responseTimes.average', 50);
    if (responseTimeStats && responseTimeStats.mean > 300) {
      insights.push({
        type: 'warning',
        category: 'performance',
        message: 'High response times from Helos',
        suggestion: 'Investigate network latency or consider request optimization',
        metric: 'helos.responseTimes.average',
        value: responseTimeStats.mean.toFixed(0) + 'ms'
      });
    }
    
    // Check coherence metrics
    const consistencyStats = this.calculateStatistics('helos.coherenceMetrics.featureConsistency', 50);
    if (consistencyStats && consistencyStats.mean < 0.8) {
      insights.push({
        type: 'info',
        category: 'coherence',
        message: 'Feature consistency could be improved',
        suggestion: 'Review feature implementation patterns for better consistency',
        metric: 'helos.coherenceMetrics.featureConsistency',
        value: (consistencyStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    // Positive insights
    const testCoverageStats = this.calculateStatistics('application.testCoverage', 50);
    if (testCoverageStats && testCoverageStats.mean > 0.85) {
      insights.push({
        type: 'success',
        category: 'quality',
        message: 'Excellent test coverage maintained',
        suggestion: 'Continue current testing practices',
        metric: 'application.testCoverage',
        value: (testCoverageStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    const docCompletenessStats = this.calculateStatistics('application.documentationCompleteness', 50);
    if (docCompletenessStats && docCompletenessStats.mean > 0.8) {
      insights.push({
        type: 'success',
        category: 'documentation',
        message: 'Documentation is well maintained',
        suggestion: 'Keep up the good documentation practices',
        metric: 'application.documentationCompleteness',
        value: (docCompletenessStats.mean * 100).toFixed(1) + '%'
      });
    }
    
    return insights;
  }
  
  // Generate project ideas based on metrics and insights
  generateProjectIdeas() {
    const ideas = [];
    const insights = this.generateInsights();
    
    // Convert insights to project ideas
    insights.forEach(insight => {
      let idea = null;
      
      switch (insight.category) {
        case 'performance':
          if (insight.metric === 'system.cpuUsage') {
            idea = {
              title: 'Adaptive Resource Scaling System',
              description: 'Develop a system that automatically adjusts resource allocation based on real-time CPU and memory usage patterns',
              motivation: insight.message,
              priority: 'high',
              estimatedImpact: 'Reduces performance bottlenecks during peak usage',
              relatedMetrics: ['system.cpuUsage', 'system.memoryUsage', 'application.taskQueueDepth']
            };
          } else if (insight.metric === 'helos.responseTimes.average') {
            idea = {
              title: 'Intelligent Request Caching Layer',
              description: 'Create a smart caching mechanism for Helos requests that learns from usage patterns to minimize latency',
              motivation: insight.message,
              priority: 'high',
              estimatedImpact: 'Significantly reduces response times for frequently accessed data',
              relatedMetrics: ['helos.responseTimes.average', 'helos.requestVolume.perMinute', 'helos.tokenUsage.efficiency']
            };
          }
          break;
          
        case 'reliability':
          if (insight.metric === 'application.taskFailureRate') {
            idea = {
              title: 'Self-Healing Task Execution Framework',
              description: 'Build a framework that automatically detects, diagnoses, and recovers from task failures without human intervention',
              motivation: insight.message,
              priority: 'high',
              estimatedImpact: 'Improves system reliability and reduces maintenance overhead',
              relatedMetrics: ['application.taskFailureRate', 'application.averageTaskCompletionTime', 'application.taskQueueDepth']
            };
          }
          break;
          
        case 'efficiency':
          if (insight.metric === 'application.agentUtilization') {
            idea = {
              title: 'Dynamic Agent Pool Manager',
              description: 'Develop a system that dynamically adjusts the number of active agents based on workload and task complexity',
              motivation: insight.message,
              priority: 'medium',
              estimatedImpact: 'Optimizes resource usage while maintaining responsiveness',
              relatedMetrics: ['application.agentUtilization', 'application.tasksCompletedPerMinute', 'application.taskQueueDepth']
            };
          }
          break;
          
        case 'optimization':
          if (insight.metric === 'helos.tokenUsage.efficiency') {
            idea = {
              title: 'Semantic Request Compressor',
              description: 'Create a system that analyzes and compresses Helos requests by identifying and eliminating redundant information',
              motivation: insight.message,
              priority: 'high',
              estimatedImpact: 'Reduces token usage by 30-50% while maintaining functionality',
              relatedMetrics: ['helos.tokenUsage.efficiency', 'helos.tokenUsage.current', 'helos.requestVolume.perMinute']
            };
          }
          break;
          
        case 'coherence':
          if (insight.metric === 'helos.coherenceMetrics.featureConsistency') {
            idea = {
              title: 'Pattern-Based Code Generator',
              description: 'Build a code generation system that ensures consistency by analyzing existing code patterns and enforcing them in new features',
              motivation: insight.message,
              priority: 'medium',
              estimatedImpact: 'Improves code maintainability and reduces bugs from inconsistent implementations',
              relatedMetrics: ['helos.coherenceMetrics.featureConsistency', 'helos.coherenceMetrics.apiStability', 'application.refactoringActivity']
            };
          }
          break;
          
        case 'quality':
          if (insight.metric === 'application.testCoverage') {
            idea = {
              title: 'Autonomous Test Generation System',
              description: 'Develop a system that automatically generates comprehensive tests based on code analysis and usage patterns',
              motivation: insight.message,
              priority: 'medium',
              estimatedImpact: 'Maintains high test coverage with minimal manual effort',
              relatedMetrics: ['application.testCoverage', 'application.refactoringActivity', 'application.featureDevelopmentRate']
            };
          }
          break;
          
        case 'documentation':
          if (insight.metric === 'application.documentationCompleteness') {
            idea = {
              title: 'Live Documentation Synchronizer',
              description: 'Create a system that automatically updates documentation in sync with code changes and usage examples',
              motivation: insight.message,
              priority: 'low',
              estimatedImpact: 'Ensures documentation accuracy and reduces documentation debt',
              relatedMetrics: ['application.documentationCompleteness', 'application.featureDevelopmentRate', 'application.refactoringActivity']
            };
          }
          break;
      }
      
      if (idea) {
        // Add timestamp and metadata
        idea.timestamp = new Date().toISOString();
        idea.sourceInsight = insight;
        ideas.push(idea);
      }
    });
    
    // Also generate some proactive ideas based on metric combinations
    const proactiveIdeas = this.generateProactiveIdeas();
    ideas.push(...proactiveIdeas);
    
    return ideas;
  }
  
  // Generate proactive project ideas based on metric trends and combinations
  generateProactiveIdeas() {
    const ideas = [];
    
    // Idea: Predictive Maintenance System
    const cpuTrend = this.getMetricHistory('system.cpuUsage', 20).slice(-5);
    if (cpuTrend.length >= 3) {
      const recent = cpuTrend.slice(-3).map(p => p.value);
      const isIncreasing = recent[0] < recent[1] && recent[1] < recent[2];
      if (isIncreasing) {
        ideas.push({
          title: 'Predictive Resource Scaling',
          description: 'Develop a machine learning model that predicts resource needs based on historical usage patterns and triggers scaling before performance degradation occurs',
          motivation: 'CPU usage showing upward trend over recent measurements',
          priority: 'medium',
          estimatedImpact: 'Prevents performance issues before they affect users',
          relatedMetrics: ['system.cpuUsage', 'system.memoryUsage', 'application.taskQueueDepth'],
          timestamp: new Date().toISOString(),
          type: 'proactive'
        });
      }
    }
    
    // Idea: Adaptive Learning System
    const featureDevRate = this.getMetricHistory('application.featureDevelopmentRate', 20).slice(-5);
    const testCoverage = this.getMetricHistory('application.testCoverage', 20).slice(-5);
    if (featureDevRate.length >= 3 && testCoverage.length >= 3) {
      const avgFeatureDev = featureDevRate.slice(-3).reduce((a, b) => a + b.value, 0) / 3;
      const avgTestCoverage = testCoverage.slice(-3).reduce((a, b) => a + b.value, 0) / 3;
      
      if (avgFeatureDev > 3 && avgTestCoverage < 0.75) {
        ideas.push({
          title: 'Test-Driven Development Assistant',
          description: 'Build an AI-powered assistant that helps developers write tests first by analyzing feature requirements and suggesting test cases',
          motivation: 'High feature development rate coupled with moderate test coverage suggests opportunity for TDD adoption',
          priority: 'medium',
          estimatedImpact: 'Improves code quality and reduces bugs in new features',
          relatedMetrics: ['application.featureDevelopmentRate', 'application.testCoverage', 'application.refactoringActivity'],
          timestamp: new Date().toISOString(),
          type: 'proactive'
        });
      }
    }
    
    // Idea: Intelligent Task Prioritization
    const taskQueueDepth = this.getMetricHistory('application.taskQueueDepth', 20).slice(-5);
    const taskFailureRate = this.getMetricHistory('application.taskFailureRate', 20).slice(-5);
    if (taskQueueDepth.length >= 3 && taskFailureRate.length >= 3) {
      const avgQueueDepth = taskQueueDepth.slice(-3).reduce((a, b) => a + b.value, 0) / 3;
      const avgFailureRate = taskFailureRate.slice(-3).reduce((a, b) => a + b.value, 0) / 3;
      
      if (avgQueueDepth > 10 && avgFailureRate > 0.03) {
        ideas.push({
          title: 'AI-Powered Task Prioritization Engine',
          description: 'Develop a system that uses machine learning to prioritize tasks based on impact, dependencies, and resource requirements',
          motivation: 'High task queue depth combined with elevated failure rates suggests need for better prioritization',
          priority: 'high',
          estimatedImpact: 'Increases throughput of important tasks and reduces wasted effort',
          relatedMetrics: ['application.taskQueueDepth', 'application.taskFailureRate', 'application.tasksCompletedPerMinute'],
          timestamp: new Date().toISOString(),
          type: 'proactive'
        });
      }
    }
    
    return ideas;
  }
  
  // Export metrics data for external analysis
  exportMetrics(format = 'json') {
    if (format === 'json') {
      return JSON.stringify({
        timestamp: new Date().toISOString(),
        historyLength: this.metricsHistory.length,
        history: this.metricsHistory
      }, null, 2);
    }
    
    // Could add CSV, etc. in future
    return this.metricsHistory;
  }
}

module.exports = { MetricsCollector };