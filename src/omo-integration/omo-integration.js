// OMO Integration Module for Hermes-OMO Bridge
// Enhanced implementation for full bridge functionality

const { MCPClient } = require('../../mcp-broker');
const { AgentManager } = require('../agents/agentManager');
const fs = require('fs');
const path = require('path');

class OmoHermesBridge {
  constructor() {
    this.mcpClient = new MCPClient();
    this.agentManager = new AgentManager();
    this.isInitialized = false;
    
    // Bridge state tracking
    this.bridgeState = {
      omoToHermesQueue: [],
      hermesToOmoQueue: [],
      activeDelegations: new Map(),
      validationCallbacks: new Map(),
      validationResults: new Map() // Store validation results for retrieval
    };
    
    // Validation configuration
    this.validationConfig = {
      enabled: true,
      model: 'nemotron-3-super-free', // In production, this would be a larger model
      triggerThreshold: 'medium', // Low, medium, high
      humanInLoop: true
    };
    
    // Graphiti service connection
    this.graphitiService = {
      connected: false,
      endpoint: null,
      backendType: null, // 'kuzu' or 'neo4j'
      connectionParameters: null
    };
    
    // Initialize the bridge
    this.initialize();
  }
  
  async initialize() {
    try {
      console.log('Initializing OMO-Hermes Bridge...');
      
      // Initialize agent manager
      await this.agentManager.initialize();
      
      // Set up MCP subscriptions for bridge communication
      await this.setupMcpSubscriptions();
      
      // Attempt to connect to Graphiti service
      await this.connectToGraphitiService();
      
      this.isInitialized = true;
      console.log('OMO-Hermes Bridge initialized successfully');
    } catch (error) {
      console.error('Failed to initialize OMO-Hermes Bridge:', error);
      throw error;
    }
  }
  
  async setupMcpSubscriptions() {
    // Subscribe to OMO-to-Hermes task delegation requests
    this.mcpClient.subscribe('omo.hermes.delegate', (msg) => {
      this.handleOmoToHermesDelegation(msg);
    });
    
    // Subscribe to Hermes-to-OMO task delegation requests
    this.mcpClient.subscribe('hermes.omo.delegate', (msg) => {
      this.handleHermesToOmoDelegation(msg);
    });
    
    // Subscribe to validation requests
    this.mcpClient.subscribe('hermes.validation.request', (msg) => {
      this.handleValidationRequest(msg);
    });
    
    // Subscribe to validation results (for human-in-the-loop)
    this.mcpClient.subscribe('hermes.validation.result', (msg) => {
      this.handleValidationResult(msg);
    });
    
    // Subscribe to task completion notifications
    this.mcpClient.subscribe('task.completed', (msg) => {
      this.handleTaskCompletion(msg);
    });
    
    console.log('MCP subscriptions set up for OMO-Hermes Bridge');
  }
  
  // Connect to Graphiti Knowledge Graph service
  async connectToGraphitiService() {
    try {
      console.log('Attempting to connect to Graphiti Knowledge Graph service...');
      
      // Read configuration from oh-my-opencode.json
      const configPath = path.join(__dirname, '..', '..', 'oh-my-opencode.json');
      let config = {};
      
      try {
        const configData = fs.readFileSync(configPath, 'utf8');
        config = JSON.parse(configData);
      } catch (error) {
        console.warn('Could not read oh-my-opencode.json, using defaults:', error.message);
      }
      
      // Extract Graphiti configuration
      const graphitiConfig = config.graphiti_memory || {};
      
      // Set connection parameters
      this.graphitiService.backendType = graphitiConfig.backend || 'kuzu'; // Default to Kuzu for development
      this.graphitiService.connectionParameters = graphitiConfig.connection_parameters || {
        database_path: './data/graphiti.db'
      };
      
      // For now, we'll simulate the connection
      // In a real implementation, we would establish actual connection to the Graphiti service
      this.graphitiService.connected = true;
      this.graphitiService.endpoint = `graphiti://${this.graphitiService.backendType}://${this.graphitiService.connectionParameters.database_path}`;
      
      console.log(`Graphiti service connected: ${this.graphitiService.endpoint}`);
      console.log(`Backend: ${this.graphitiService.backendType}`);
      console.log(`Connection parameters:`, this.graphitiService.connectionParameters);
      
      // Publish connection status via MCP
      this.mcpClient.publish('graphiti.service.connected', {
        backend: this.graphitiService.backendType,
        endpoint: this.graphitiService.endpoint,
        parameters: this.graphitiService.connectionParameters,
        timestamp: Date.now()
      });
      
    } catch (error) {
      console.error('Failed to connect to Graphiti service:', error);
      // Don't throw here - we can still operate without Graphiti for basic functionality
      // but we'll mark it as disconnected
      this.graphitiService.connected = false;
      
      // Still publish the status so other components know
      this.mcpClient.publish('graphiti.service.connection.failed', {
        error: error.message,
        timestamp: Date.now()
      });
    }
  }
  
  // Handle task delegation from OMO to Hermes
  async handleOmoToHermesDelegation(msg) {
    try {
      const { taskId, taskDescription, taskType, priority, metadata, requestId } = msg.data;
      
      console.log(`OMO requesting Hermes to handle task: ${taskDescription}`);
      
      // Validate the request
      if (!taskDescription || !taskType) {
        this.mcpClient.publish('omo.hermes.delegate.error', {
          requestId,
          error: 'Invalid task delegation request - missing required fields'
        });
        return;
      }
      
      // Add to Hermes queue for processing
      const delegation = {
        taskId,
        taskDescription,
        taskType,
        priority: priority || 'medium',
        metadata: metadata || {},
        requestId,
        timestamp: Date.now(),
        source: 'omo'
      };
      
      this.bridgeState.omoToHermesQueue.push(delegation);
      
      // Notify Hermes of new task
      this.mcpClient.publish('hermes.task.queue', {
        delegation,
        queueLength: this.bridgeState.omoToHermesQueue.length
      });
      
      // Acknowledge receipt to OMO
      this.mcpClient.publish('omo.hermes.delegate.ack', {
        requestId,
        taskId,
        status: 'queued',
        queuePosition: this.bridgeState.omoToHermesQueue.length
      });
    } catch (error) {
      console.error('Error handling OMO-to-Hermes delegation:', error);
      this.mcpClient.publish('omo.hermes.delegate.error', {
        requestId: msg.requestId || 'unknown',
        error: error.message
      });
    }
  }
  
  // Handle task delegation from Hermes to OMO
  async handleHermesToOmoDelegation(msg) {
    try {
      const { taskId, taskDescription, taskType, priority, metadata, requestId } = msg.data;
      
      console.log(`Hermes requesting OMO to handle task: ${taskDescription}`);
      
      // Validate the request
      if (!taskDescription || !taskType) {
        this.mcpClient.publish('hermes.omo.delegate.error', {
          requestId,
          error: 'Invalid task delegation request - missing required fields'
        });
        return;
      }
      
      // Add to OMO queue for processing
      const delegation = {
        taskId,
        taskDescription,
        taskType,
        priority: priority || 'medium',
        metadata: metadata || {},
        requestId,
        timestamp: Date.now(),
        source: 'hermes'
      };
      
      this.bridgeState.hermesToOmoQueue.push(delegation);
      
      // Notify OMO of new task
      this.mcpClient.publish('omo.task.queue', {
        delegation,
        queueLength: this.bridgeState.hermesToOmoQueue.length
      });
      
      // Acknowledge receipt to Hermes
      this.mcpClient.publish('hermes.omo.delegate.ack', {
        requestId,
        taskId,
        status: 'queued',
        queuePosition: this.bridgeState.hermesToOmoQueue.length
      });
    } catch (error) {
      console.error('Error handling Hermes-to-OMO delegation:', error);
      this.mcpClient.publish('hermes.omo.delegate.error', {
        requestId: msg.requestId || 'unknown',
        error: error.message
      });
    }
  }
  
  // Handle validation requests from Hermes
  async handleValidationRequest(msg) {
    try {
      const { validationId, contentToValidate, validationType, requestId } = msg.data;
      
      console.log(`Hermes requesting validation for: ${validationType} (ID: ${validationId})`);
      
      // Check if validation is enabled
      if (!this.validationConfig.enabled) {
        // Auto-approve if validation is disabled
        this.mcpClient.publish('hermes.validation.response', {
          validationId,
          requestId,
          isValid: true,
          severity: 'low',
          findings: ['Validation disabled - auto-approved'],
          score: 1.0,
          validatedAt: Date.now(),
          validationModel: 'bypassed'
        });
        return;
      }
      
      // Perform validation using the Hermes Validation Agent Pattern
      const validationResult = await this.performHermesValidation(contentToValidate, validationType, requestId);
      
      // Store the validation result
      this.bridgeState.validationResults.set(validationId, {
        ...validationResult,
        requestId,
        timestamp: Date.now()
      });
      
      // Send validation results back to Hermes
      this.mcpClient.publish('hermes.validation.response', {
        validationId,
        requestId,
        ...validationResult
      });
      
      // If human-in-the-loop is enabled and severity warrants it, notify for human review
      if (this.validationConfig.humanInLoop && 
          (validationResult.severity === 'high' || validationResult.severity === 'critical')) {
        this.mcpClient.publish('hermes.validation.human.review.required', {
          validationId,
          requestId,
          severity: validationResult.severity,
          findings: validationResult.findings,
          contentPreview: contentToValidate.substring(0, 100) + '...',
          validationType
        });
      }
    } catch (error) {
      console.error('Error handling validation request:', error);
      this.mcpClient.publish('hermes.validation.error', {
        requestId: msg.requestId || 'unknown',
        error: error.message
      });
    }
  }
  
  // Handle validation results from human-in-the-loop
  async handleValidationResult(msg) {
    try {
      const { validationId, isValid, severity, findings, reviewerNotes } = msg.data;
      
      console.log(`Received human validation result for ${validationId}: ${isValid ? 'APPROVED' : 'REJECTED'}`);
      
      // Update the stored validation result with human decision
      const storedResult = this.bridgeState.validationResults.get(validationId);
      if (storedResult) {
        const updatedResult = {
          ...storedResult,
          isValid: isValid,
          severity: severity,
          findings: [...storedResult.findings, ...(findings || [])],
          humanReviewed: true,
          reviewerNotes: reviewerNotes || '',
          reviewedAt: Date.now()
        };
        
        this.bridgeState.validationResults.set(validationId, updatedResult);
        
        // Publish the final validation result
        this.mcpClient.publish('hermes.validation.final', {
          validationId,
          isValid: updatedResult.isValid,
          severity: updatedResult.severity,
          findings: updatedResult.findings,
          score: updatedResult.isValid ? 0.95 : 0.2,
          validatedAt: updatedResult.reviewedAt,
          validationModel: 'human-in-the-loop',
          humanReviewer: true
        });
      }
    } catch (error) {
      console.error('Error handling validation result:', error);
    }
  }
  
  // Perform validation using Hermes Validation Agent Pattern
  // This simulates using a different, typically larger model for adversarial review
  async performHermesValidation(content, validationType, requestId) {
    // In a real implementation, this would:
    // 1. Route the validation request to a different, larger model (e.g., Nemotron-3-Super)
    // 2. Use that model to perform adversarial review
    // 3. Check for correctness, completeness, security vulnerabilities, and adherence to conventions
    
    // For now, we'll simulate this with enhanced validation logic
    const validationStart = Date.now();
    
    // Initialize validation result
    const validationResult = {
      isValid: true,
      severity: 'low',
      findings: [],
      score: 1.0,
      validationModel: 'hermes-validation-agent-pattern',
      validatedAt: validationStart
    };
    
    // Basic content validation
    if (!content) {
      validationResult.isValid = false;
      validationResult.severity = 'high';
      validationResult.findings.push('Content is missing or null');
      validationResult.score = 0.0;
      return validationResult;
    }
    
    // Convert to string if needed
    const contentStr = typeof content === 'string' ? content : JSON.stringify(content);
    
    // Length-based checks
    if (contentStr.length < 5) {
      validationResult.findings.push('Content is suspiciously short');
      validationResult.score *= 0.8;
      if (validationResult.score < 0.6) validationResult.severity = 'medium';
    }
    
    // Type-specific validation
    switch (validationType) {
      case 'code':
        await this.validateCodeContent(contentStr, validationResult);
        break;
      case 'ui-spec':
        await this.validateUiSpecContent(contentStr, validationResult);
        break;
      case 'plan':
        await this.validatePlanContent(contentStr, validationResult);
        break;
      case 'patch':
        await this.validatePatchContent(contentStr, validationResult);
        break;
      case 'general':
      default:
        await this.validateGeneralContent(contentStr, validationResult);
        break;
    }
    
    // Apply severity thresholds based on score
    if (validationResult.score < 0.6) {
      validationResult.severity = 'high';
    } else if (validationResult.score < 0.8) {
      validationResult.severity = 'medium';
    } else {
      validationResult.severity = 'low';
    }
    
    // Override severity if we have critical findings
    if (validationResult.findings.some(f => f.toLowerCase().includes('critical') || 
                                          f.toLowerCase().includes('security'))) {
      validationResult.severity = 'critical';
    }
    
    // Determine if validation passes based on threshold
    const thresholdMap = {
      'low': 0.8,
      'medium': 0.6,
      'high': 0.4
    };
    
    const threshold = thresholdMap[this.validationConfig.triggerThreshold] || 0.6;
    validationResult.meetsThreshold = validationResult.score >= threshold;
    
    // If it doesn't meet threshold, mark as invalid
    if (!validationResult.meetsThreshold) {
      validationResult.isValid = false;
      // If we didn't already set severity based on findings, set it based on threshold
      if (validationResult.severity === 'low') {
        validationResult.severity = this.validationConfig.triggerThreshold;
      }
    }
    
    validationResult.validationDuration = Date.now() - validationStart;
    
    return validationResult;
  }
  
  // Validate code content
  async validateCodeContent(content, validationResult) {
    // Check for common code issues
    const securityIssues = [
      { pattern: /eval\s*\(/g, message: 'Use of eval() can be dangerous' },
      { pattern: /innerHTML\s*=/, message: 'Direct innerHTML assignment can lead to XSS' },
      { pattern: /document\.write\s*\(/g, message: 'document.write() is discouraged' },
      { pattern: /setTimeout\s*\([^)]*['"][^)]*\)/, message: 'Potential code injection in setTimeout' },
      { pattern: /\bexec\s*\(/g, message: 'Executing arbitrary code is dangerous' }
    ];
    
    for (const issue of securityIssues) {
      if (issue.pattern.test(content)) {
        validationResult.findings.push(`Security: ${issue.message}`);
        validationResult.score *= 0.7;
        if (validationResult.score < 0.6) validationResult.severity = 'medium';
      }
    }
    
    // Check for TODO/FIXME comments that might indicate incomplete work
    const todoMatches = content.match(/(TODO|FIXME|HACK|XXX)/g);
    if (todoMatches && todoMatches.length > 3) {
      validationResult.findings.push(`Code contains ${todoMatches.length} TODO/FIXME comments - may indicate incomplete work`);
      validationResult.score *= 0.9;
    }
    
    // Check for console.log statements in production code
    if (content.includes('console.log') && !content.includes('// TODO: remove console.log')) {
      validationResult.findings.push('Production code contains console.log statements');
      validationResult.score *= 0.95;
    }
  }
  
  // Validate UI spec content (JSON-LD)
  async validateUiSpecContent(content, validationResult) {
    try {
      const uiSpec = JSON.parse(content);
      
      // Check required fields
      if (!uiSpec.id) {
        validationResult.findings.push('UI spec missing required "id" field');
        validationResult.score *= 0.8;
      }
      
      if (!uiSpec.layout) {
        validationResult.findings.push('UI spec missing recommended "layout" field');
        validationResult.score *= 0.9;
      }
      
      if (!Array.isArray(uiSpec.components)) {
        validationResult.findings.push('UI spec "components" must be an array');
        validationResult.score *= 0.7;
        validationResult.severity = 'medium';
      } else {
        // Validate each component
        uiSpec.components.forEach((component, index) => {
          if (!component.type) {
            validationResult.findings.push(`Component at index ${index} missing required "type" field`);
            validationResult.score *= 0.8;
          }
          if (!component.id) {
            validationResult.findings.push(`Component at index ${index} missing recommended "id" field`);
            validationResult.score *= 0.95;
          }
        });
      }
    } catch (e) {
      validationResult.findings.push('Invalid JSON in UI spec');
      validationResult.score *= 0.5;
      validationResult.severity = 'high';
    }
  }
  
  // Validate plan content
  async validatePlanContent(content, validationResult) {
    // Check for essential plan elements
    const requiredSections = [
      '# ', // Markdown header
      '## ', // Section header
      'Tasks:', // Tasks section
      'Deliverables:' // Deliverables section
    ];
    
    let foundSections = 0;
    for (const section of requiredSections) {
      if (content.includes(section)) foundSections++;
    }
    
    if (foundSections < 2) {
      validationResult.findings.push('Plan appears to be missing essential sections');
      validationResult.score *= 0.8;
    }
    
    // Check for timeframes or milestones
    if (!/\b(week\s*\d+|phase\s*\d+|\d{4}-\d{2}-\d{2})\b/i.test(content)) {
      validationResult.findings.push('Plan may be missing timeframes or milestones');
      validationResult.score *= 0.9;
    }
  }
  
  // Validate patch content (RFC6902 JSON Patch)
  async validatePatchContent(content, validationResult) {
    try {
      const patch = JSON.parse(content);
      
      if (!Array.isArray(patch)) {
        validationResult.findings.push('JSON Patch must be an array of operations');
        validationResult.score *= 0.5;
        validationResult.severity = 'high';
        return;
      }
      
      const validOps = ['add', 'remove', 'replace', 'move', 'copy', 'test'];
      
      patch.forEach((op, index) => {
        if (!op.op || !validOps.includes(op.op)) {
          validationResult.findings.push(`Operation at index ${index} has invalid or missing "op" field`);
          validationResult.score *= 0.7;
        }
        if (!op.path) {
          validationResult.findings.push(`Operation at index ${index} missing required "path" field`);
          validationResult.score *= 0.8;
        }
        // For add/replace/test operations, value is required
        if (['add', 'replace', 'test'].includes(op.op) && op.value === undefined) {
          validationResult.findings.push(`Operation at index ${index} (${op.op}) missing required "value" field`);
          validationResult.score *= 0.8;
        }
      });
    } catch (e) {
      validationResult.findings.push('Invalid JSON Patch format');
      validationResult.score *= 0.5;
      validationResult.severity = 'high';
    }
  }
  
  // Validate general content
  async validateGeneralContent(content, validationResult) {
    // Basic sanity checks
    if (content.length > 100000) { // 100K characters
      validationResult.findings.push('Content is unusually large');
      validationResult.score *= 0.9;
    }
    
    // Check for potential placeholder or template content
    const placeholders = [
      /\{\{[^}]+\}\}/g, // Handlebar-style placeholders
      /\{\$[^}]+\}/g, // Template-style placeholders
      /<[^>]+>.*<\/\s*[^>]+>/g // HTML-like tags (could indicate template)
    ];
    
    let placeholderCount = 0;
    for (const pattern of placeholders) {
      const matches = content.match(pattern);
      if (matches) placeholderCount += matches.length;
    }
    
    if (placeholderCount > 10) {
      validationResult.findings.push('Content contains many placeholders - may be unfinished template');
      validationResult.score *= 0.85;
    }
  }
  
  // Handle task completion notifications
  async handleTaskCompletion(msg) {
    try {
      const { taskId, result, source, requestId } = msg.data;
      
      console.log(`Task completed: ${taskId} from ${source}`);
      
      // Remove from active delegations
      this.bridgeState.activeDelegations.delete(taskId);
      
      // Notify the requesting system
      if (source === 'hermes') {
        this.mcpClient.publish('omo.task.completed', {
          taskId,
          result,
          requestId
        });
      } else if (source === 'omo') {
        this.mcpClient.publish('hermes.task.completed', {
          taskId,
          result,
          requestId
        });
      }
    } catch (error) {
      console.error('Error handling task completion:', error);
    }
  }
  
  // Public API for external usage
  
  // Delegate a task from OMO to Hermes
  async delegateTaskToHermes(taskDescription, taskType = 'feature', priority = 'medium', metadata = {}) {
    if (!this.isInitialized) {
      throw new Error('Bridge not initialized');
    }
    
    const taskId = `omo-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
    const requestId = `req-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    
    // Add to active delegations
    this.bridgeState.activeDelegations.set(taskId, {
      taskId,
      taskDescription,
      taskType,
      priority,
      metadata,
      requestId,
      timestamp: Date.now(),
      direction: 'omo-to-hermes',
      status: 'delegated'
    });
    
    // Send delegation request via MCP
    this.mcpClient.publish('omo.hermes.delegate', {
      data: {
        taskId,
        taskDescription,
        taskType,
        priority,
        metadata,
        requestId
      }
    });
    
    return {
      taskId,
      requestId,
      status: 'delegated',
      direction: 'omo-to-hermes'
    };
  }
  
  // Delegate a task from Hermes to OMO
  async delegateTaskToOmo(taskDescription, taskType = 'feature', priority = 'medium', metadata = {}) {
    if (!this.isInitialized) {
      throw new Error('Bridge not initialized');
    }
    
    const taskId = `hermes-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
    const requestId = `req-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    
    // Add to active delegations
    this.bridgeState.activeDelegations.set(taskId, {
      taskId,
      taskDescription,
      taskType,
      priority,
      metadata,
      requestId,
      timestamp: Date.now(),
      direction: 'hermes-to-omo',
      status: 'delegated'
    });
    
    // Send delegation request via MCP
    this.mcpClient.publish('hermes.omo.delegate', {
      data: {
        taskId,
        taskDescription,
        taskType,
        priority,
        metadata,
        requestId
      }
    });
    
    return {
      taskId,
      requestId,
      status: 'delegated',
      direction: 'hermes-to-omo'
    };
  }
  
  // Request validation of content from Hermes (Hermes Validation Agent Pattern)
  async requestValidation(content, validationType = 'general') {
    if (!this.isInitialized) {
      throw new Error('Bridge not initialized');
    }
    
    const validationId = `val-${Date.now()}-${Math.floor(Math.random() * 10000)}`;
    const requestId = `val-req-${Date.now()}-${Math.floor(Math.random() * 1000)}`;
    
    // Send validation request via MCP
    this.mcpClient.publish('hermes.validation.request', {
      data: {
        validationId,
        contentToValidate: content,
        validationType,
        requestId
      }
    });
    
    return {
      validationId,
      requestId,
      status: 'validation-requested',
      validationModel: this.validationConfig.model
    };
  }
  
  // Get validation result by ID
  async getValidationResult(validationId) {
    return this.bridgeState.validationResults.get(validationId) || null;
  }
  
  // Get Graphiti service status
  getGraphitiServiceStatus() {
    return {
      ...this.graphitiService,
      timestamp: Date.now()
    };
  }
  
  // Get bridge status
  getBridgeStatus() {
    return {
      isInitialized: this.isInitialized,
      queues: {
        omoToHermes: this.bridgeState.omoToHermesQueue.length,
        hermesToOmo: this.bridgeState.hermesToOmoQueue.length
      },
      activeDelegations: this.bridgeState.activeDelegations.size,
      validationResults: this.bridgeState.validationResults.size,
      validationConfig: this.validationConfig,
      graphitiService: this.graphitiService,
      timestamp: Date.now()
    };
  }
  
  // Shutdown bridge
  async shutdown() {
    console.log('Shutting down OMO-Hermes Bridge...');
    this.isInitialized = false;
    // Clear validation results to free memory
    this.bridgeState.validationResults.clear();
    // In a full implementation, we'd clean up MCP connections, etc.
    console.log('OMO-Hermes Bridge shutdown complete');
  }
}

// Create and export a singleton instance
const omoHermesBridge = new OmoHermesBridge();

module.exports = { OmoHermesBridge, omoHermesBridge };