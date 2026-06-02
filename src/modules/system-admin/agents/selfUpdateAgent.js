// Self Update Agent - Extends BaseAgent for self-update capabilities
// Enables Ilium to update its code without requiring a full restart
// Continual operation with hot-reloading of updated modules

const { BaseAgent } = require('../baseAgent');
const fs = require('fs');
const path = require('path');
const crypto = require('crypto');

class SelfUpdateAgent extends BaseAgent {
  /**
   * @param {Object} options - Configuration options
   * @param {string} options.mode - Operation mode: 'hermes' (primary) or 'opencode' (dev)
   * @param {Object} options.dependencies - Injected dependencies
   * @param {Object} options.updateConfig - Update-specific configuration
   */
  constructor({ mode = 'hermes', dependencies = {}, updateConfig = {} } = {}) {
    super({ 
      agentType: 'self-update', 
      mode, 
      dependencies,
      agentId: `self-update-${mode}-${Date.now()}`
    });
    
    this.updateConfig = {
      // Default update configuration
      checkInterval: 30000, // 30 seconds
      updateSource: './.staging', // Simulated update source (in real scenario, this could be a git repo)
      trackedPaths: [
        'src/**/*.js',
        'modules/**/*.js',
        'agents.json'
      ],
      ignorePaths: [
        'node_modules/**',
        '.git/**',
        '.staging/**',
        '__tests__/**',
        '*.test.js'
      ],
      ...updateConfig
    };
    
    this.isChecking = false;
    this.checkInterval = null;
    this.fileHashes = new Map(); // Stores hash of tracked files
    this.updateInProgress = false;
    
    // Initialize hashes for tracked files
    this._initializeFileHashes();
  }
  
  /**
   * Agent-specific initialization for self-update
   * @returns {Promise<void>}
   * @protected
   */
  async _initializeAgent() {
    console.log(`[SelfUpdateAgent:${this.agentId}] Initializing self-update agent...`);
    
    // In a real implementation, this would:
    // - Set up connection to update repository
    // - Load update configuration and keys
    // - Initialize secure update mechanisms
    
    // For now, we'll simulate initialization
    await new Promise(resolve => setTimeout(resolve, 100));
    
    console.log(`[SelfUpdateAgent:${this.agentId}] Self-update agent initialized`);
  }
  
  /**
   * Start the self-update agent's processing loop
   * @protected
   */
  _startProcessingLoop() {
    console.log(`[SelfUpdateAgent:${this.agentId}] Starting self-update processing loop...`);
    
    // Start the update check interval
    this.isChecking = true;
    this.checkInterval = setInterval(() => {
      this._checkForUpdates();
    }, this.updateConfig.checkInterval);
    
    // Also process any queued update tasks
    this._startTaskProcessing();
  }
  
  /**
   * Stop the self-update agent's processing loop
   * @protected
   */
  _stopProcessingLoop() {
    console.log(`[SelfUpdateAgent:${this.agentId}] Stopping self-update processing loop...`);
    
    // Stop the update check interval
    this.isChecking = false;
    if (this.checkInterval) {
      clearInterval(this.checkInterval);
      this.checkInterval = null;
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
   * Initialize file hashes for tracked files
   * @private
   */
  _initializeFileHashes() {
    console.log(`[SelfUpdateAgent:${this.agentId}] Initializing file hashes for tracked files...`);
    
    const trackedFiles = this._getTrackedFiles();
    
    trackedFiles.forEach(file => {
      try {
        if (fs.existsSync(file)) {
          const hash = this._getFileHash(file);
          this.fileHashes.set(file, hash);
        }
      } catch (error) {
        console.warn(`[SelfUpdateAgent:${this.agentId}] Could not hash file ${file}:`, error.message);
      }
    });
    
    console.log(`[SelfUpdateAgent:${this.agentId}] Initialized hashes for ${this.fileHashes.size} files`);
  }
  
  /**
   * Get list of tracked files based on patterns
   * @returns {Array} Array of file paths
   * @private
   */
  _getTrackedFiles() {
    const glob = require('glob');
    const { promisify } = require('util');
    const globPromise = promisify(glob);
    
    let files = [];
    
    // Add tracked paths
    for (const pattern of this.updateConfig.trackedPaths) {
      const patternFiles = globPromise.sync(pattern, { nodir: true, dot: true });
      files = [...files, ...patternFiles];
    }
    
    // Filter out ignored paths
    files = files.filter(file => {
      return !this.updateConfig.ignorePaths.some(ignorePattern => {
        const ignoreGlob = require('glob').sync;
        return ignoreGlob(ignorePattern, { nodir: true }).some(ignored => file === ignored || file.startsWith(ignored + '/'));
      });
    });
    
    return [...new Set(files)]; // Remove duplicates
  }
  
  /**
   * Get hash of a file
   * @param {string} filePath - Path to the file
   * @returns {string} File hash
   * @private
   */
  _getFileHash(filePath) {
    try {
      const fileBuffer = fs.readFileSync(filePath);
      return crypto.createHash('sha256').update(fileBuffer).digest('hex');
    } catch (error) {
      throw new Error(`Could not hash file ${filePath}: ${error.message}`);
    }
  }
  
  /**
   * Check for updates by comparing file hashes
   * @private
   */
  async _checkForUpdates() {
    if (this.updateInProgress) {
      // Skip check if update already in progress
      return;
    }
    
    try {
      const changedFiles = await this._detectChanges();
      
      if (changedFiles.length > 0) {
        console.log(`[SelfUpdateAgent:${this.agentId}] Detected ${changedFiles.length} changed files`);
        
        // Emit event about detected changes
        this.emit('updateDetected', {
          files: changedFiles,
          timestamp: new Date().toISOString()
        });
        
        // Automatically apply updates (in production, might require approval)
        await this._applyUpdates(changedFiles);
      }
    } catch (error) {
      console.error(`[SelfUpdateAgent:${this.agentId}] Error checking for updates:`, error);
      this.emit('updateError', { error: error.message });
    }
  }
  
  /**
   * Detect changes in tracked files
   * @returns {Promise<Array>} Array of changed file paths
   * @private
   */
  async _detectChanges() {
    const changedFiles = [];
    const currentFiles = this._getTrackedFiles();
    
    // Check for new or modified files
    for (const file of currentFiles) {
      try {
        if (!fs.existsSync(file)) {
          continue; // File was deleted, handle below
        }
        
        const currentHash = this._getFileHash(file);
        const storedHash = this.fileHashes.get(file);
        
        if (!storedHash || currentHash !== storedHash) {
          changedFiles.push(file);
          // Update stored hash
          this.fileHashes.set(file, currentHash);
        }
      } catch (error) {
        console.warn(`[SelfUpdateAgent:${this.agentId}] Error checking file ${file}:`, error.message);
      }
    }
    
    // Check for deleted files
    for (const [filePath] of this.fileHashes.entries()) {
      if (!currentFiles.includes(filePath) && fs.existsSync(filePath)) {
        // File still exists but not in tracked list (shouldn't happen with our logic)
        continue;
      }
      if (!fs.existsSync(filePath)) {
        changedFiles.push(filePath);
        this.fileHashes.delete(filePath);
      }
    }
    
    return changedFiles;
  }
  
  /**
   * Apply updates by fetching changes and hot-reloading modules
   * @param {Array} changedFiles - List of files that have changed
   * @returns {Promise<Object>} Result of the update operation
   * @private
   */
  async _applyUpdates(changedFiles) {
    if (this.updateInProgress) {
      return { success: false, message: 'Update already in progress' };
    }
    
    this.updateInProgress = true;
    console.log(`[SelfUpdateAgent:${this.agentId}] Starting update process for ${changedFiles.length} files...`);
    
    try {
      // In a real implementation, this would:
      // - Fetch changes from remote repository
      // - Verify integrity and signatures
      // - Apply patches or replace files
      
      // For simulation, we'll assume changes are already present in the tracked paths
      // (e.g., developer edited files directly, or we copied from .staging)
      
      // Clear require cache for changed files
      const clearedModules = this._clearRequireCache(changedFiles);
      
      // Emit event that updates have been applied
      this.emit('updateApplied', {
        files: changedFiles,
        clearedModules,
        timestamp: new Date().toISOString()
      });
      
      // Notify interested parties (e.g., SystemAdministratorAgent) to hot-reload agents
      this.emit('modulesUpdated', {
        files: changedFiles,
        timestamp: new Date().toISOString()
      });
      
      console.log(`[SelfUpdateAgent:${this.agentId}] Update applied successfully`);
      
      return {
        success: true,
        message: `Applied update to ${changedFiles.length} files`,
        files: changedFiles,
        clearedModules,
        timestamp: new Date().toISOString()
      };
    } catch (error) {
      console.error(`[SelfUpdateAgent:${this.agentId}] Error applying updates:`, error);
      this.emit('updateError', { error: error.message });
      
      return {
        success: false,
        message: `Failed to apply update: ${error.message}`,
        error: error.message,
        timestamp: new Date().toISOString()
      };
    } finally {
      this.updateInProgress = false;
    }
  }
  
  /**
   * Clear require cache for specified files and return list of cleared modules
   * @param {Array} filePaths - Array of file paths to clear
   * @returns {Array} List of cleared module IDs
   * @private
   */
  _clearRequireCache(filePaths) {
    const cleared = [];
    
    for (const filePath of filePaths) {
      try {
        // Resolve the absolute path
        const absPath = path.isAbsolute(filePath) ? filePath : path.resolve(process.cwd(), filePath);
        
        // Check if module is in cache
        if (require.cache[absPath]) {
          // Remove from cache
          delete require.cache[absPath];
          cleared.push(absPath);
          
          // Also try to clear any parent modules that might have cached this?
          // Not necessary for simple case
        }
      } catch (error) {
        console.warn(`[SelfUpdateAgent:${this.agentId}] Could not clear cache for ${filePath}:`, error.message);
      }
    }
    
    return cleared;
  }
  
  /**
   * Execute a specific self-update task
   * @protected
   */
  async _executeTask(task) {
    console.log(`[SelfUpdateAgent:${this.agentId}] Executing self-update task: ${task.description}`);
    
    switch (task.type) {
      case 'check-for-updates':
        return await this._handleCheckForUpdates(task);
        
      case 'apply-updates':
        return await this._handleApplyUpdates(task);
        
      case 'get-update-status':
        return await this._handleGetUpdateStatus(task);
        
      case 'set-update-interval':
        return await this._handleSetUpdateInterval(task);
        
      case 'simulate-update':
        return await this._handleSimulateUpdate(task);
        
      default:
        throw new Error(`Unknown self-update task type: ${task.type}`);
    }
  }
  
  /**
   * Handle check-for-updates task
   * @private
   */
  async _handleCheckForUpdates(task) {
    const changedFiles = await this._detectChanges();
    
    return {
      success: true,
      checkPerformed: true,
      changesDetected: changedFiles.length > 0,
      changedFiles: changedFiles,
      count: changedFiles.length,
      taskResult: `Update check completed: ${changedFiles.length} changed files detected`
    };
  }
  
  /**
   * Handle apply-updates task
   * @private
   */
  async _handleApplyUpdates(task) {
    const { files } = task.options || {};
    const changedFiles = files || await this._detectChanges();
    
    if (changedFiles.length === 0) {
      return {
        success: true,
        message: 'No changes detected',
        taskResult: 'No updates to apply'
      };
    }
    
    const result = await this._applyUpdates(changedFiles);
    return result;
  }
  
  /**
   * Handle get-update-status task
   * @private
   */
  async _handleGetUpdateStatus(task) {
    const trackedFiles = this._getTrackedFiles();
    
    return {
      success: true,
      updateInProgress: this.updateInProgress,
      isChecking: this.isChecking,
      checkIntervalMs: this.updateConfig.checkInterval,
      trackedFilesCount: trackedFiles.length,
      cachedFilesCount: this.fileHashes.size,
      lastCheck: this.metrics.lastActivity || null,
      taskResult: 'Self-update status retrieved'
    };
  }
  
  /**
   * Handle set-update-interval task
   * @private
   */
  async _handleSetUpdateInterval(task) {
    const { intervalMs } = task.options || {};
    
    if (!intervalMs || intervalMs < 1000) {
      throw new Error('Update interval must be at least 1000ms');
    }
    
    const oldInterval = this.updateConfig.checkInterval;
    this.updateConfig.checkInterval = intervalMs;
    
    // Restart the interval if currently running
    if (this.isChecking && this.checkInterval) {
      clearInterval(this.checkInterval);
      this.checkInterval = setInterval(() => {
        this._checkForUpdates();
      }, intervalMs);
    }
    
    return {
      success: true,
      oldInterval,
      newInterval: intervalMs,
      taskResult: `Update check interval set to ${intervalMs}ms`
    };
  }
  
  /**
   * Handle simulate-update task (for testing)
   * @private
   */
  async _handleSimulateUpdate(task) {
    const { fileToChange, newContent } = task.options || {};
    
    if (!fileToChange) {
      throw new Error('fileToChange is required for simulate-update task');
    }
    
    const filePath = path.isAbsolute(fileToChange) ? fileToChange : path.resolve(process.cwd(), fileToChange);
    
    try {
      // Ensure directory exists
      const dir = path.dirname(filePath);
      if (!fs.existsSync(dir)) {
        fs.mkdirSync(dir, { recursive: true });
      }
      
      // Write new content
      fs.writeFileSync(filePath, newContent || `// Updated at ${new Date().toISOString()}\n`);
      
      // Update our hash tracking
      const newHash = this._getFileHash(filePath);
      this.fileHashes.set(filePath, newHash);
      
      return {
        success: true,
        filePath,
        message: `File simulated as updated`,
        taskResult: `Simulated update to ${filePath}`
      };
    } catch (error) {
      console.error(`[SelfUpdateAgent:${this.agentId}] Error simulating update:`, error);
      
      return {
        success: false,
        filePath: fileToChange,
        error: error.message,
        taskResult: `Failed to simulate update: ${error.message}`
      };
    }
  }
  
  /**
   * Get self-update-specific status
   * @returns {Object} Self-update agent status
   */
  getUpdateStatus() {
    return {
      ...this.getStatus(),
      isChecking: this.isChecking,
      updateInProgress: this.updateInProgress,
      checkInterval: this.updateConfig.checkInterval,
      trackedFiles: this._getTrackedFiles().length,
      cachedHashes: this.fileHashes.size,
      updateConfig: { ...this.updateConfig }
    };
  }
  
  /**
   * Override shutdown to clean up resources
   * @returns {Promise<void>}
   */
  async shutdown() {
    console.log(`[SelfUpdateAgent:${this.agentId}] Shutting down self-update agent...`);
    
    // Stop processing loops
    this._stopProcessingLoop();
    
    // Call parent shutdown
    await super.shutdown();
    
    console.log(`[SelfUpdateAgent:${this.agentId}] Self-update agent shut down`);
  }
}

module.exports = { SelfUpdateAgent };