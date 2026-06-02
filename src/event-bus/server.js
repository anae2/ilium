// AG-UI Event Bus Server for Ilium PKA System
// Provides real-time event transport between agent runtime and dashboard

const http = require('http');
const { WebSocketServer } = require('ws');
const url = require('url');

// Event types as defined in the AG-UI protocol
const EVENT_TYPES = {
  // Lifecycle events
  RUN_STARTED: 'run_started',
  RUN_FINISHED: 'run_finished',
  RUN_ERROR: 'run_error',
  
  // Text events
  TEXT_MESSAGE_START: 'text_message_start',
  TEXT_MESSAGE_CONTENT: 'text_message_content',
  TEXT_MESSAGE_END: 'text_message_end',
  
  // Tool events
  TOOL_CALL_START: 'tool_call_start',
  TOOL_CALL_ARGS: 'tool_call_args',
  TOOL_CALL_END: 'tool_call_end',
  
  // State events
  STATE_SNAPSHOT: 'state_snapshot',
  STATE_DELTA: 'state_delta',
  
  // Custom events
  STEP_STARTED: 'step_started',
  STEP_FINISHED: 'step_finished',
  CUSTOM: 'custom'
};

class AGUIEventBus {
  constructor(port = 3001) {
    this.port = port;
    this.server = null;
    this.wss = null;
    
    // Client connections grouped by agent ID for multiplexing
    this.agentConnections = new Map(); // agentId => Set of WebSocket connections
    
    // Event history for each agent (sliding window)
    this.eventHistory = new Map(); // agentId => Array of recent events
    this.HISTORY_LIMIT = 100; // Keep last 100 events per agent
    
    // Event aggregation settings
    this.aggregationWindow = 50; // ms to aggregate rapid events
    this.pendingAggregates = new Map(); // agentId => {eventType, events, timeout}
  }
  
  async start() {
    return new Promise((resolve, reject) => {
      // Create HTTP server for health checks and potential REST endpoints
      this.server = http.createServer((req, res) => {
        const parsedUrl = url.parse(req.url, true);
        
        if (parsedUrl.pathname === '/health' && req.method === 'GET') {
          res.writeHead(200, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({
            status: 'healthy',
            service: 'agui-event-bus',
            port: this.port,
            timestamp: new Date().toISOString()
          }));
        } else {
          res.writeHead(404);
          res.end('Not Found');
        }
      });
      
      this.server.listen(this.port, () => {
        console.log(`AG-UI Event Bus HTTP server listening on port ${this.port}`);
        
        // Create WebSocket server
        this.wss = new WebSocketServer({ server: this.server });
        
        this.wss.on('connection', (ws, req) => {
          // Extract agent ID from query parameters or headers
          const queryParams = url.parse(req.url, true).query;
          const agentId = queryParams.agentId || `unknown-${Date.now()}`;
          
          console.log(`New WebSocket connection for agent: ${agentId}`);
          
          // Initialize agent connection tracking
          if (!this.agentConnections.has(agentId)) {
            this.agentConnections.set(agentId, new Set());
            this.eventHistory.set(agentId, []);
          }
          
          const agentConnections = this.agentConnections.get(agentId);
          agentConnections.add(ws);
          
          // Send connection acknowledgment
          ws.send(JSON.stringify({
            type: 'connection.ack',
            agentId,
            timestamp: new Date().toISOString(),
            message: 'Connected to AG-UI Event Bus'
          }));
          
          // Send recent event history
          const history = this.eventHistory.get(agentId) || [];
          if (history.length > 0) {
            ws.send(JSON.stringify({
              type: 'history',
              agentId,
              events: history,
              timestamp: new Date().toISOString()
            }));
          }
          
          ws.on('message', (message) => {
            try {
              const data = JSON.parse(message);
              this.handleClientMessage(agentId, ws, data);
            } catch (error) {
              console.error(`Error parsing message from ${agentId}:`, error);
              ws.send(JSON.stringify({
                type: 'error',
                message: 'Invalid JSON format',
                timestamp: new Date().toISOString()
              }));
            }
          });
          
          ws.on('close', () => {
            console.log(`WebSocket connection closed for agent: ${agentId}`);
            if (this.agentConnections.has(agentId)) {
              const agentConnections = this.agentConnections.get(agentId);
              agentConnections.delete(ws);
              if (agentConnections.size === 0) {
                this.agentConnections.delete(agentId);
                this.eventHistory.delete(agentId);
              }
            }
          });
          
          ws.on('error', (error) => {
            console.error(`WebSocket error for agent ${agentId}:`, error);
          });
        });
        
        console.log(`AG-UI Event Bus WebSocket server initialized`);
        resolve();
      });
      
      this.server.on('error', (error) => {
        console.error('AG-UI Event Bus server error:', error);
        reject(error);
      });
    });
  }
  
  handleClientMessage(agentId, ws, message) {
    switch (message.type) {
      case 'subscribe':
        // Handle subscription to specific event types
        const eventTypes = message.eventTypes || Object.values(EVENT_TYPES);
        console.log(`Agent ${agentId} subscribed to event types: ${eventTypes.join(', ')}`);
        // In a full implementation, we'd store these preferences
        break;
        
      case 'unsubscribe':
        // Handle unsubscription
        console.log(`Agent ${agentId} unsubscribed`);
        break;
        
      case 'ping':
        // Respond to ping with pong
        ws.send(JSON.stringify({
          type: 'pong',
          timestamp: new Date().toISOString()
        }));
        break;
        
      default:
        console.log(`Received unknown message type from ${agentId}: ${message.type}`);
    }
  }
  
  // Publish an event to all subscribed clients
  publishEvent(event) {
    // Validate event structure
    if (!event.type || !event.timestamp || !event.agentId) {
      console.error('Invalid event structure:', event);
      return false;
    }
    
    // Add to agent's event history
    const agentId = event.agentId;
    const history = this.eventHistory.get(agentId) || [];
    history.push(event);
    
    // Maintain sliding window limit
    if (history.length > this.HISTORY_LIMIT) {
      history.splice(0, history.length - this.HISTORY_LIMIT);
    }
    this.eventHistory.set(agentId, history);
    
    // Prepare event for broadcasting
    const eventData = {
      type: event.type,
      timestamp: event.timestamp,
      agentId: event.agentId,
      correlationId: event.correlationId || `corr-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
      data: event.data || {},
      metadata: event.metadata || {}
    };
    
    const eventJson = JSON.stringify(eventData);
    
    // Broadcast to all connections for this agent
    if (this.agentConnections.has(agentId)) {
      const connections = this.agentConnections.get(agentId);
      connections.forEach(ws => {
        if (ws.readyState === ws.OPEN) {
          ws.send(eventJson);
        }
      });
      
      console.log(`Published event ${event.type} for agent ${agentId} to ${connections.size} connection(s)`);
      return true;
    }
    
    // If no specific connections, broadcast to all (fallback)
    this.wss.clients.forEach(client => {
      if (client.readyState === client.OPEN) {
        client.send(eventJson);
      }
    });
    
    console.log(`Published event ${event.type} for agent ${agentId} to all clients (fallback)`);
    return true;
  }
  
  // Publish multiple events with aggregation (for rapid sequences)
  publishEventsAggregated(events) {
    if (!Array.isArray(events) || events.length === 0) {
      return false;
    }
    
    // Group events by agentId for proper aggregation
    const eventsByAgent = {};
    events.forEach(event => {
      const agentId = event.agentId || 'unknown';
      if (!eventsByAgent[agentId]) {
        eventsByAgent[agentId] = [];
      }
      eventsByAgent[agentId].push(event);
    });
    
    // Publish each agent's events
    let publishedCount = 0;
    for (const [agentId, agentEvents] of Object.entries(eventsByAgent)) {
      if (this.publishEventBatchWithAggregation(agentId, agentEvents)) {
        publishedCount += agentEvents.length;
      }
    }
    
    return publishedCount > 0;
  }
  
  publishEventBatchWithAggregation(agentId, events) {
    // For now, we'll publish each event individually
    // In a more sophisticated implementation, we'd aggregate similar event types
    // that occur rapidly to reduce overhead
    
    let published = false;
    events.forEach(event => {
      if (this.publishEvent(event)) {
        published = true;
      }
    });
    
    return published;
  }
  
  // Get status information
  getStatus() {
    let totalConnections = 0;
    this.agentConnections.forEach(connections => {
      totalConnections += connections.size;
    });
    
    return {
      port: this.port,
      serverListening: this.server ? this.server.listening : false,
      wssListening: this.wss ? this.wss.clients.size : 0,
      totalConnections: totalConnections,
      trackedAgents: this.agentConnections.size,
      timestamp: new Date().toISOString()
    };
  }
  
  async stop() {
    return new Promise((resolve, reject) => {
      if (this.wss) {
        this.wss.close();
      }
      
      if (this.server) {
        this.server.close((error) => {
          if (error) {
            reject(error);
          } else {
            console.log('AG-UI Event Bus stopped');
            resolve();
          }
        });
      } else {
        resolve();
      }
    });
  }
}

// Export for use in other modules
module.exports = { AGUIEventBus, EVENT_TYPES };

// If this file is run directly, start the server
if (require.main === module) {
  const eventBus = new AGUIEventBus();
  eventBus.start().then(() => {
    console.log('AG-UI Event Bus is ready to accept connections');
    
    // Handle graceful shutdown
    process.on('SIGINT', () => {
      console.log('Shutting down AG-UI Event Bus...');
      eventBus.stop().then(() => process.exit(0));
    });
    
    process.on('SIGTERM', () => {
      console.log('Shutting down AG-UI Event Bus...');
      eventBus.stop().then(() => process.exit(0));
    });
  }).catch(error => {
    console.error('Failed to start AG-UI Event Bus:', error);
    process.exit(1);
  });
}