// Base Agent Class for Ilium/Helos System Administrator Suite
// This provides common functionality that all agent types can inherit from
// Modules that require agents should extend this base class

const { EventEmitter } = require('events');

class BaseAgent extends EventEmitter {
  /**
   * @param {Object} options - Configuration options
   * @param {string} options.agentType - Type of agent (e.g., 'monitoring', 'analysis', 'execution')
   * @param {string} options.mode - Operation mode: 'hermes' (primary) or 'opencode' (dev)
   * @param {Object} options.dependencies - Injected dependencies
   * @param {string} options.agentId - Optional custom agent ID
   */
  constructor({ agentType = 'base', mode = 'hermes', dependencies = {}, agentId = null } = {}) {
    super();
    
    this.agentId = agentId || `${agentType}-${mode}-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    this.agentType = agentType;
    this.mode = mode; // 'hermes' or 'opencode'
    this.dependencies = dependencies;
    this.isInitialized = false;
    this.isRunning = false;
    this.taskQueue = [];
    this.completedTasks = [];
    this.failedTasks = [];
    this.metrics = {
      tasksProcessed: 0,
      tasksSuccessful: 0,
      tasksFailed: 0,
      averageProcessingTime: 0,
      lastActivity: null
    };
    
    // Validate mode
    const validModes = ['hermes', 'opencode'];
    if (!validModes.includes(this.mode)) {
      throw new Error(`Invalid mode: ${this.mode}. Must be one of ${validModes.join(', ')}`);
    }
    
    console.log(`[${this.constructor.name}:${this.agentId}] Base agent created (type: ${this.agentType}, mode: ${this.mode})`);
  }
  
  /**
   * Initialize the agent
   * @returns {Promise<void>}
   */
  async initialize() {
    if (this.isInitialized) {
      console.log(`[${this.constructor.name}:${this.agentId}] Agent already initialized`);
      return;
    }
    
    console.log(`[${this.constructor.name}:${this.agentId}] Initializing agent...`);
    
    // Perform agent-specific initialization
    await this._initializeAgent();
    
    this.isInitialized = true;
    this.emit('initialized', { agentId: this.agentId, agentType: this.agentType });
    
    console.log(`[${this.constructor.name}:${this.agentId}] Agent initialized successfully`);
  }
  
  /**
   * Agent-specific initialization (to be implemented by subclasses)
   * @returns {Promise<void>}
   * @protected
   */
  async _initializeAgent() {
    // Override in subclasses for specific initialization logic
  }
  
  /**
   * Start the agent
   * @returns {Promise<void>}
   */
  async start() {
    if (!this.isInitialized) {
      throw new Error(`Agent ${this.agentId} must be initialized before starting`);
    }
    
    if (this.isRunning) {
      console.log(`[${this.constructor.name}:${this.agentId}] Agent already running`);
      return;
    }
    
    console.log(`[${this.constructor.name}:${this.agentId}] Starting agent...`);
    
    this.isRunning = true;
    this.metrics.lastActivity = new Date();
    
    // Start the agent's main processing loop
    this._startProcessingLoop();
    
    this.emit('started', { agentId: this.agentId, agentType: this.agentType });
    
    console.log(`[${this.constructor.name}:${this.agentId}] Agent started`);
  }
  
  /**
   * Stop the agent
   * @returns {Promise<void>}
   */
  async stop() {
    if (!this.isRunning) {
      console.log(`[${this.constructor.name}:${this.agentId}] Agent already stopped`);
      return;
    }
    
    console.log(`[${this.constructor.name}:${this.agentId}] Stopping agent...`);
    
    this.isRunning = false;
    
    // Stop the processing loop (implementation-specific)
    this._stopProcessingLoop();
    
    this.emit('stopped', { agentId: this.agentId, agentType: this.agentType });
    
    console.log(`[${this.constructor.name}:${this.agentId}] Agent stopped`);
  }
  
  /**
   * Start the agent's processing loop (to be implemented by subclasses)
   * @protected
   */
  _startProcessingLoop() {
    // Override in subclasses for specific processing logic
    // This should set up intervals, event listeners, etc.
  }
  
  /**
   * Stop the agent's processing loop (to be implemented by subclasses)
   * @protected
   */
  _stopProcessingLoop() {
    // Override in subclasses to clean up processing logic
  }
  
  /**
   * Add a task to the agent's queue
   * @param {Object} task - Task object with description, type, priority, etc.
   * @returns {string} Task ID
   */
  addTask(task) {
    if (!this.isRunning) {
      console.warn(`[${this.constructor.name}:${this.agentId}] Adding task to stopped agent`);
    }
    
    const taskId = task.id || `${this.agentType}-task-${Date.now()}-${this.taskQueue.length}`;
    const taskToAdd = {
      ...task,
      id: taskId,
      addedAt: new Date(),
      status: 'queued'
    };
    
    // Insert task based on priority (higher priority first)
    const priorityIndex = this.taskQueue.findIndex(t => 
      this._getPriorityValue(t.priority) < this._getPriorityValue(task.priority)
    );
    
    if (priorityIndex === -1) {
      this.taskQueue.push(taskToAdd);
    } else {
      this.taskQueue.splice(priorityIndex, 0, taskToAdd);
    }
    
    console.log(`[${this.constructor.name}:${this.agentId}] Task queued: ${taskId} (${task.priority} priority)`);
    this.emit('taskQueued', { taskId, task: taskToAdd });
    
    return taskId;
  }
  
  /**
   * Get numeric value for priority comparison
   * @private
   */
  _getPriorityValue(priority) {
    switch (priority) {
      case 'critical': return 4;
      case 'high': return 3;
      case 'medium': return 2;
      case 'low': return 1;
      default: return 2;
    }
  }
  
  /**
   * Process the next task in the queue
   * @returns {Promise<Object>} Result of task processing
   * @protected
   */
  async _processNextTask() {
    if (!this.isRunning || this.taskQueue.length === 0) {
      return null;
    }
    
    const task = this.taskQueue.shift();
    task.status = 'processing';
    task.startedAt = new Date();
    
    console.log(`[${this.constructor.name}:${this.agentId}] Processing task: ${task.id}`);
    
    try {
      // Process the task (implementation-specific)
      const result = await this._executeTask(task);
      
      task.status = 'completed';
      task.completedAt = new Date();
      task.result = result;
      
      this.completedTasks.push(task);
      this._updateMetrics(true, task.startedAt, task.completedAt);
      
      this.emit('taskCompleted', { taskId: task.id, task, result });
      console.log(`[${this.constructor.name}:${this.agentId}] Task completed: ${task.id}`);
      
      return { success: true, taskId: task.id, result };
    } catch (error) {
      task.status = 'failed';
      task.completedAt = new Date();
      task.error = error.message;
      
      this.failedTasks.push(task);
      this._updateMetrics(false, task.startedAt, task.completedAt);
      
      this.emit('taskFailed', { taskId: task.id, task, error: error.message });
      console.error(`[${this.constructor.name}:${this.agentId}] Task failed: ${task.id} - ${error.message}`);
      
      return { success: false, taskId: task.id, error: error.message };
    }
  }
  
  /**
   * Execute a specific task (to be implemented by subclasses)
   * @param {Object} task - Task to execute
   * @returns {Promise<any>} Result of task execution
   * @protected
   */
  async _executeTask(task) {
    // Override in subclasses for specific task execution logic
    throw new Error(`_executeTask not implemented for ${this.constructor.name}`);
  }
  
  /**
   * Update agent metrics after task completion
   * @private
   */
  _updateMetrics(success, startTime, endTime) {
    this.metrics.tasksProcessed++;
    if (success) {
      this.metrics.tasksSuccessful++;
    } else {
      this.metrics.tasksFailed++;
    }
    
    const processingTime = endTime - startTime;
    // Update rolling average
    if (this.metrics.tasksProcessed === 1) {
      this.metrics.averageProcessingTime = processingTime;
    } else {
      this.metrics.averageProcessingTime = 
        ((this.metrics.averageProcessingTime * (this.metrics.tasksProcessed - 1)) + processingTime) / 
        this.metrics.tasksProcessed;
    }
    
    this.metrics.lastActivity = new Date();
  }
  
  /**
   * Get agent status and metrics
   * @returns {Object} Agent status information
   */
  getStatus() {
    return {
      agentId: this.agentId,
      agentType: this.agentType,
      mode: this.mode,
      isInitialized: this.isInitialized,
      isRunning: this.isRunning,
      queueLength: this.taskQueue.length,
      completedTasks: this.completedTasks.length,
      failedTasks: this.failedTasks.length,
      metrics: { ...this.metrics },
      uptime: this.isRunning ? (Date.now() - (this.metrics.startTime || Date.now())) / 1000 : 0
    };
  }
  
  /**
   * Get pending tasks
   * @returns {Array} Array of pending tasks
   */
  getPendingTasks() {
    return [...this.taskQueue];
  }
  
  /**
   * Get completed tasks
   * @returns {Array} Array of completed tasks
   */
  getCompletedTasks() {
    return [...this.completedTasks];
  }
  
  /**
   * Get failed tasks
   * @returns {Array} Array of failed tasks
   */
  getFailedTasks() {
    return [...this.failedTasks];
  }
  
  /**
   * Clear completed and failed task history
   * @param {Object} options - Options for what to clear
   */
  clearHistory({ completed = false, failed = false } = {}) {
    if (completed) {
      const clearedCount = this.completedTasks.length;
      this.completedTasks = [];
      this.emit('historyCleared', { type: 'completed', count: clearedCount });
    }
    
    if (failed) {
      const clearedCount = this.failedTasks.length;
      this.failedTasks = [];
      this.emit('historyCleared', { type: 'failed', count: clearedCount });
    }
  }
  
  /**
   * Shutdown the agent and clean up resources
   * @returns {Promise<void>}
   */
  async shutdown() {
    console.log(`[${this.constructor.name}:${this.agentId}] Shutting down agent...`);
    
    if (this.isRunning) {
      await this.stop();
    }
    
    // Clear queues and history
    this.taskQueue = [];
    this.completedTasks = [];
    this.failedTasks = [];
    
    // Remove all listeners
    this.removeAllListeners();
    
    this.isInitialized = false;
    
    console.log(`[${this.constructor.name}:${this.agentId}] Agent shut down`);
  }
}

module.exports = { BaseAgent };