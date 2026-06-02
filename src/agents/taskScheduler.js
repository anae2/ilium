// Task Scheduler for Agent Coding Suite
// Manages coordination and execution of development tasks by specialized agents

class TaskScheduler {
  constructor(agentManager) {
    this.agentManager = agentManager;
    this.taskQueue = [];
    this.activeTasks = new Map();
    this.completedTasks = [];
    this.taskCounter = 0;
  }
  
  // Add a task to the queue
  addTask(taskDescription, taskType, priority = 'medium', metadata = {}) {
    const taskId = `task-${Date.now()}-${this.taskCounter++}`;
    
    const task = {
      id: taskId,
      description: taskDescription,
      type: taskType,
      priority: priority, // high, medium, low
      status: 'pending', // pending, assigned, in_progress, completed, failed
      createdAt: new Date(),
      metadata: metadata,
      assignedAgent: null,
      result: null
    };
    
    // Insert task based on priority
    const priorityIndex = this.taskQueue.findIndex(t => 
      this.getPriorityValue(t.priority) < this.getPriorityValue(priority)
    );
    
    if (priorityIndex === -1) {
      this.taskQueue.push(task);
    } else {
      this.taskQueue.splice(priorityIndex, 0, task);
    }
    
    console.log(`Added task ${taskId}: ${taskDescription} (${priority} priority)`);
    return taskId;
  }
  
  // Get numeric value for priority comparison
  getPriorityValue(priority) {
    switch (priority) {
      case 'high': return 3;
      case 'medium': return 2;
      case 'low': return 1;
      default: return 2;
    }
  }
  
  // Assign pending tasks to appropriate agents
  async assignTasks() {
      // Sort by priority and age
      this.taskQueue.sort((a, b) => {
        const priorityDiff = this.getPriorityValue(b.priority) - this.getPriorityValue(a.priority);
        if (priorityDiff !== 0) return priorityDiff;
        return a.createdAt - b.createdAt;
      });
      
      // Process tasks that can be assigned
      for (let i = this.taskQueue.length - 1; i >= 0; i--) {
        const task = this.taskQueue[i];
        
        // Skip if already assigned or in progress
        if (task.status !== 'pending') continue;
        
        // Find appropriate agent for task type
        const agent = this.findAgentForTaskType(task.type);
        
        if (agent) {
          // Assign task to agent
          task.assignedAgent = agent.name;
          task.status = 'assigned';
          task.assignedAt = new Date();
          
          // Move from queue to active tasks
          this.taskQueue.splice(i, 1);
          this.activeTasks.set(task.id, task);
          
          console.log(`Assigned task ${task.id} to ${agent.name}`);
          
          // Execute the task asynchronously
          this.executeTask(task, agent);
        }
        // If no agent found, task remains pending
      }
    }
  
  // Find appropriate agent for a task type
  findAgentForTaskType(taskType) {
    const agentMapping = {
      'feature': 'feature-developer',
      'refactor': 'refactorer',
      'test': 'test-writer',
      'bug': 'debugger',
      'optimization': 'optimizer',
      'documentation': 'documentation-specialist',
      'dependency': 'dependency-manager',
      'architecture': 'architecture-designer'
    };
    
    const agentTypeName = agentMapping[taskType] || 'feature-developer';
    
    // Find an agent of the specified type (matching by type property)
    for (const [agentId, agent] of this.agentManager.agents) {
      if (agent.type === agentTypeName) {
        return agent;
      }
    }
    
    // If no agent found by type, return null
    return null;
  }
  
  // Execute a task using the assigned agent
  async executeTask(task, agent) {
    console.log(`Executing task ${task.id}: ${task.description}`);
    
    try {
      task.status = 'in_progress';
      task.startedAt = new Date();
      
      // In a real implementation, this would:
      // 1. Use the agent's capabilities (via OpenCode) to perform the task
      // 2. Monitor progress and handle interruptions
      // 3. Collect results and handle errors
      
      // For now, we'll simulate the work with a timeout
      await new Promise((resolve, reject) => {
        // Simulate work time based on task complexity
        const workTime = Math.random() * 3000 + 2000; // 2-5 seconds
        
        setTimeout(() => {
          // Simulate occasional failures
          if (Math.random() < 0.1) { // 10% failure rate
            reject(new Error(`Simulated failure in task ${task.id}`));
          } else {
            resolve({
              success: true,
              message: `Task ${task.id} completed successfully`,
              data: {
                filesModified: Math.floor(Math.random() * 5) + 1,
                linesChanged: Math.floor(Math.random() * 100) + 10
              }
            });
          }
        }, workTime);
      });
      
      // Task completed successfully
      task.status = 'completed';
      task.completedAt = new Date();
      task.result = {
        success: true,
        message: `Task ${task.id} completed successfully`
      };
      
      console.log(`Completed task ${task.id}: ${task.description}`);
      
    } catch (error) {
      // Task failed
      task.status = 'failed';
      task.completedAt = new Date();
      task.result = {
        success: false,
        error: error.message
      };
      
      console.error(`Failed task ${task.id}: ${error.message}`);
    }
    
    // Move from active to completed
    this.activeTasks.delete(task.id);
    this.completedTasks.push(task);
    
    // Limit completed tasks history
    if (this.completedTasks.length > 100) {
      this.completedTasks = this.completedTasks.slice(-100);
    }
  }
  
  // Get task status
  getTaskStatus(taskId) {
    // Check active tasks
    if (this.activeTasks.has(taskId)) {
      return this.activeTasks.get(taskId);
    }
    
    // Check completed tasks
    const completedTask = this.completedTasks.find(t => t.id === taskId);
    if (completedTask) {
      return completedTask;
    }
    
    // Check pending tasks
    const pendingTask = this.taskQueue.find(t => t.id === taskId);
    if (pendingTask) {
      return pendingTask;
    }
    
    return null;
  }
  
  // Get queue statistics
  getQueueStats() {
    return {
      pending: this.taskQueue.length,
      active: this.activeTasks.size,
      completed: this.completedTasks.length,
      byPriority: {
        high: this.taskQueue.filter(t => t.priority === 'high').length +
              Array.from(this.activeTasks.values()).filter(t => t.priority === 'high').length,
        medium: this.taskQueue.filter(t => t.priority === 'medium').length +
                Array.from(this.activeTasks.values()).filter(t => t.priority === 'medium').length,
        low: this.taskQueue.filter(t => t.priority === 'low').length +
            Array.from(this.activeTasks.values()).filter(t => t.priority === 'low').length
      }
    };
  }
  
  // Start the task processing loop
  startProcessing() {
    console.log('Starting task scheduler...');
    
    // Process assignments every second
    setInterval(() => this.assignTasks(), 1000);
    
    // Log stats every 10 seconds
    setInterval(() => {
      const stats = this.getQueueStats();
      console.log(`Task Queue Stats - Pending: ${stats.pending}, Active: ${stats.active}, Completed: ${stats.completed}`);
    }, 10000);
  }
  
  // Stop the scheduler
  stop() {
    console.log('Stopping task scheduler...');
    // In a real implementation, we would clear intervals and wait for active tasks
  }
}

module.exports = { TaskScheduler };