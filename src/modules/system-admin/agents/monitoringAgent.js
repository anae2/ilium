// Monitoring Agent - Extends BaseAgent for system monitoring responsibilities
// To be used by modules that require monitoring capabilities
// Integrates with VaultWatcherAgent for real-time vault monitoring

const { BaseAgent } = require('../baseAgent');
const { VaultWatcherAgent } = require('../../vault-watcher/VaultWatcherAgent');

class MonitoringAgent extends BaseAgent {
  /**
   * @param {Object} options - Configuration options
   * @param {string} options.mode - Operation mode: 'hermes' (primary) or 'opencode' (dev)
   * @param {Object} options.dependencies - Injected dependencies
   * @param {Object} options.monitoringConfig - Monitoring-specific configuration
   * @param {Object} options.vaultWatcherConfig - Configuration for the vault watcher
   */
  constructor({ mode = 'hermes', dependencies = {}, monitoringConfig = {}, vaultWatcherConfig = {} } = {}) {
    super({ 
      agentType: 'monitoring', 
      mode, 
      dependencies,
      agentId: `monitoring-${mode}-${Date.now()}`
    });
    
    this.monitoringConfig = {
      interval: 5000, // 5 seconds default
      metricsToCollect: ['cpu', 'memory', 'disk', 'network'],
      alertThresholds: {
        cpuUsage: 80,
        memoryUsage: 85,
        diskUsage: 90
      },
      ...monitoringConfig
    };
    
    // Vault watcher configuration
    this.vaultWatcherConfig = {
      vaultPath: 'C:/Ilium/Ilium Vault',
      historicalPaths: [],
      filePatterns: ['**/*.md', '**/*.excalidraw'],
      ignorePatterns: ['**/.*', '**/_*'],
      debounceMs: 2000,
      ...vaultWatcherConfig
    };
    
    this.isMonitoring = false;
    this.monitoringInterval = null;
    this.latestMetrics = null;
    this.metricsHistory = [];
    this.maxHistoryLength = 1000;
    
    // Vault watcher instance
    this.vaultWatcher = null;
  }
  
  /**
   * Agent-specific initialization for monitoring
   * @returns {Promise<void>}
   * @protected
   */
  async _initializeAgent() {
    console.log(`[MonitoringAgent:${this.agentId}] Initializing monitoring agent...`);
    
    // Initialize vault watcher
    this.vaultWatcher = new VaultWatcherAgent(this.vaultWatcherConfig);
    
    // Forward events from vault watcher
    this.vaultWatcher.on('fileProcessed', (data) => {
      this.emit('vaultFileProcessed', data);
      // Trigger indexing process (placeholder for actual implementation)
      this._triggerVaultIndexing(data);
    });
    
    this.vaultWatcher.on('error', (data) => {
      this.emit('vaultWatcherError', data);
    });
    
    // Initialize the vault watcher
    await this.vaultWatcher.initialize();
    
    // In a real implementation, this would:
    // - Set up monitoring tools and collectors
    // - Initialize connections to monitoring backends
    // - Load monitoring configurations
    // - Set up alerting mechanisms
    
    // For now, we'll simulate initialization
    await new Promise(resolve => setTimeout(resolve, 100));
    
    console.log(`[MonitoringAgent:${this.agentId}] Monitoring agent initialized`);
  }
  
  /**
   * Start the monitoring agent's processing loop
   * @protected
   */
  _startProcessingLoop() {
    console.log(`[MonitoringAgent:${this.agentId}] Starting monitoring processing loop...`);
    
    // Start the monitoring interval
    this.isMonitoring = true;
    this.monitoringInterval = setInterval(() => {
      this._collectMetrics();
    }, this.monitoringConfig.interval);
    
    // Also process any queued monitoring tasks
    this._startTaskProcessing();
  }
  
  /**
   * Stop the monitoring agent's processing loop
   * @protected
   */
  _stopProcessingLoop() {
    console.log(`[MonitoringAgent:${this.agentId}] Stopping monitoring processing loop...`);
    
    // Stop the monitoring interval
    this.isMonitoring = false;
    if (this.monitoringInterval) {
      clearInterval(this.monitoringInterval);
      this.monitoringInterval = null;
    }
    
    // Stop the vault watcher
    if (this.vaultWatcher) {
      this.vaultWatcher.stop();
    }
    
    // Stop task processing
    this._stopTaskProcessing();
  }
  
  /**
   * Start task processing loop for queued tasks
   * @private
   */
  _startTaskProcessing() {
    this._taskProcessingInterval = setInterval(() => {
      this._processNextTask();
    }, 1000); // Check for tasks every second
  }
  
  /**
   * Stop task processing loop
   * @private
   */
  _stopTaskProcessing() {
    if (this._taskProcessingInterval) {
      clearInterval(this._taskProcessingInterval);
      this._taskProcessingInterval = null;
    }
  }
  
  /**
   * Collect system metrics (implementation-specific)
   * @private
   */
  async _collectMetrics() {
    if (!this.isMonitoring) return;
    
    try {
      // In a real implementation, this would collect actual system metrics
      // For now, we'll simulate metric collection
      const metrics = {
        timestamp: new Date().toISOString(),
        cpuUsage: Math.random() * 100,
        memoryUsage: Math.random() * 100,
        diskUsage: Math.random() * 100,
        networkIn: Math.random() * 1000,
        networkOut: Math.random() * 1000,
        processCount: Math.floor(Math.random() * 200),
        uptime: Math.random() * 86400 // up to 24 hours in seconds
      };
      
      this.latestMetrics = metrics;
      
      // Add to history
      this.metricsHistory.push(metrics);
      if (this.metricsHistory.length > this.maxHistoryLength) {
        this.metricsHistory = this.metricsHistory.slice(-this.maxHistoryLength);
      }
      
      // Check for alerts
      this._checkAlerts(metrics);
      
      // Emit metrics collected event
      this.emit('metricsCollected', { metrics });
      
    } catch (error) {
      console.error(`[MonitoringAgent:${this.agentId}] Error collecting metrics:`, error);
      this.emit('metricsError', { error: error.message });
    }
  }
  
  /**
   * Check metrics against alert thresholds
   * @private
   */
  _checkAlerts(metrics) {
    const alerts = [];
    
    if (metrics.cpuUsage > this.monitoringConfig.alertThresholds.cpuUsage) {
      alerts.push({
        type: 'cpu',
        level: 'warning',
        message: `High CPU usage: ${metrics.cpuUsage.toFixed(1)}%`,
        value: metrics.cpuUsage,
        threshold: this.monitoringConfig.alertThresholds.cpuUsage
      });
    }
    
    if (metrics.memoryUsage > this.monitoringConfig.alertThresholds.memoryUsage) {
      alerts.push({
        type: 'memory',
        level: 'warning',
        message: `High memory usage: ${metrics.memoryUsage.toFixed(1)}%`,
        value: metrics.memoryUsage,
        threshold: this.monitoringConfig.alertThresholds.memoryUsage
      });
    }
    
    if (metrics.diskUsage > this.monitoringConfig.alertThresholds.diskUsage) {
      alerts.push({
        type: 'disk',
        level: 'warning',
        message: `High disk usage: ${metrics.diskUsage.toFixed(1)}%`,
        value: metrics.diskUsage,
        threshold: this.monitoringConfig.alertThresholds.diskUsage
      });
    }
    
    if (alerts.length > 0) {
      this.emit('alertsTriggered', { alerts, timestamp: new Date().toISOString() });
      alerts.forEach(alert => {
        console.log(`[MonitoringAgent:${this.agentId}] ALERT: ${alert.message}`);
      });
    }
  }
  
  /**
   * Execute a specific monitoring task
   * @protected
   */
  async _executeTask(task) {
    switch (task.type) {
      case 'getMetrics':
        return this.getLatestMetrics();
        
      case 'getMetricsHistory':
        return this.getMetricsHistory(task.options || {});
        
      case 'setMonitoringInterval':
        return this.setMonitoringInterval(task.options.interval);
        
      case 'getAlertThresholds':
        return this.getAlertThresholds();
        
      case 'setAlertThresholds':
        return this.setAlertThresholds(task.options.thresholds);
        
      default:
        throw new Error(`Unknown monitoring task type: ${task.type}`);
    }
  }
  
  /**
   * Trigger vault indexing process (placeholder implementation)
   * @param {Object} fileData - Data about the processed file
   * @private
   */
  _triggerVaultIndexing(fileData) {
    // In a full implementation, this would:
    // 1. Determine if the file needs to be indexed/de-indexed
    // 2. Call the appropriate indexing service or method
    // 3. Update the knowledge base/vector store
    // 4. Handle different file types (markdown, excalidraw) appropriately
    // 5. Update metrics on indexing success/failure
    
    console.log(`[MonitoringAgent:${this.agentId}] Triggering indexing for ${fileData.relativePath} (source: ${fileData.source})`);
    
    // Placeholder - in reality this would integrate with Ilium's knowledge indexing system
    // For example:
    // if (fileData.source.includes('deleted')) {
    //   this.knowledgeIndex.remove(fileData.relativePath);
    // } else {
    //   this.knowledgeIndex.index(fileData.relativePath, fileData.content);
    // }
  }
  
  /**
   * Get the latest collected metrics
   * @returns {Object} Latest metrics or null if none collected
   */
  getLatestMetrics() {
    return this.latestMetrics ? { ...this.latestMetrics } : null;
  }
  
  /**
   * Get metrics history
   * @param {Object} options - Options for history retrieval
   * @returns {Array} Array of historical metrics
   */
  getMetricsHistory(options = {}) {
    const { limit = 100, offset = 0 } = options;
    const start = Math.max(0, this.metricsHistory.length - limit - offset);
    const end = this.metricsHistory.length - offset;
    return this.metricsHistory.slice(start, end).map(m => ({ ...m }));
  }
  
  /**
   * Set the monitoring interval
   * @param {number} intervalMs - Interval in milliseconds
   * @returns {Object} Result of the operation
   */
  setMonitoringInterval(intervalMs) {
    if (intervalMs < 100) {
      throw new Error('Monitoring interval must be at least 100ms');
    }
    
    const oldInterval = this.monitoringConfig.interval;
    this.monitoringConfig.interval = intervalMs;
    
    // Restart the monitoring interval with new value
    if (this.isMonitoring && this.monitoringInterval) {
      clearInterval(this.monitoringInterval);
      this.monitoringInterval = setInterval(() => {
        this._collectMetrics();
      }, intervalMs);
    }
    
    return {
      success: true,
      message: `Monitoring interval set to ${intervalMs}ms`,
      oldInterval,
      newInterval: intervalMs
    };
  }
  
  /**
   * Get current alert thresholds
   * @returns {Object} Current alert thresholds
   */
  getAlertThresholds() {
    return { ...this.monitoringConfig.alertThresholds };
  }
  
  /**
   * Set alert thresholds
   * @param {Object} thresholds - New threshold values
   * @returns {Object} Result of the operation
   */
  setAlertThresholds(thresholds) {
    const oldThresholds = { ...this.monitoringConfig.alertThresholds };
    this.monitoringConfig.alertThresholds = {
      ...this.monitoringConfig.alertThresholds,
      ...thresholds
    };
    
    return {
      success: true,
      message: 'Alert thresholds updated',
      oldThresholds,
      newThresholds: { ...this.monitoringConfig.alertThresholds }
    };
  }
  
  /**
   * Get monitoring-specific status
   * @returns {Object} Monitoring agent status
   */
  getMonitoringStatus() {
    return {
      ...this.getStatus(),
      isMonitoring: this.isMonitoring,
      monitoringInterval: this.monitoringConfig.interval,
      latestMetrics: this.latestMetrics ? { ...this.latestMetrics } : null,
      historyLength: this.metricsHistory.length,
      monitoringConfig: { ...this.monitoringConfig }
    };
  }
}

module.exports = { MonitoringAgent };