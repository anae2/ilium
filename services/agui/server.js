/**
 * AG-UI Event Bus Service for Ilium PKA System
 * Provides Server-Sent Events (SSE) for real-time agent-dashboard communication
 */

const express = require('express');
const http = require('http');
const WebSocket = require('ws');
const cors = require('cors');

const app = express();
const server = http.createServer(app);
const wss = new WebSocket.Server({ server });

// Enable CORS
app.use(cors());
app.use(express.json());

// Store active connections
const clients = new Map();
let clientIdCounter = 0;

// AG-UI Event Types (28 total as per specification)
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

/**
 * Generate a unique client ID
 */
function generateClientId() {
  return `client_${++clientIdCounter}`;
}

/**
 * Send event to all connected clients
 * @param {Object} event - The AG-UI event to broadcast
 */
function broadcastEvent(event) {
  const message = JSON.stringify(event);
  wss.clients.forEach((client) => {
    if (client.readyState === WebSocket.OPEN) {
      client.send(message);
    }
  });
}

/**
 * Handle new WebSocket connections
 */
wss.on('connection', (ws, req) => {
  const clientId = generateClientId();
  clients.set(clientId, { ws, req });
  
  console.log(`New AG-UI client connected: ${clientId}`);
  
  // Send welcome message
  ws.send(JSON.stringify({
    type: 'connection_established',
    clientId,
    timestamp: new Date().toISOString()
  }));
  
  ws.on('message', (message) => {
    try {
      const data = JSON.parse(message);
      console.log(`Received message from ${clientId}:`, data);
      
      // Handle client messages if needed
      // For now, we just log them
    } catch (error) {
      console.error(`Error parsing message from ${clientId}:`, error);
    }
  });
  
  ws.on('close', () => {
    console.log(`AG-UI client disconnected: ${clientId}`);
    clients.delete(clientId);
  });
  
  ws.on('error', (error) => {
    console.error(`WebSocket error for ${clientId}:`, error);
  });
});

/**
 * REST endpoint for publishing events (used by agents)
 */
app.post('/events/publish', (req, res) => {
  try {
    const event = req.body;
    
    // Validate event structure
    if (!event.type || !EVENT_TYPES[event.type.toUpperCase()] && !Object.values(EVENT_TYPES).includes(event.type)) {
      return res.status(400).json({ 
        error: 'Invalid event type. Must be one of the 28 AG-UI event types.' 
      });
    }
    
    // Add timestamp if not present
    if (!event.timestamp) {
      event.timestamp = new Date().toISOString();
    }
    
    // Generate correlationId if not present
    if (!event.correlationId) {
      event.correlationId = Math.random().toString(36).substr(2, 9);
    }
    
    // Broadcast event to all connected clients
    broadcastEvent(event);
    
    res.json({ 
      status: 'success', 
      message: 'Event published successfully',
      eventId: event.correlationId
    });
  } catch (error) {
    console.error('Error publishing event:', error);
    res.status(500).json({ error: 'Internal server error' });
  }
});

/**
 * Health check endpoint
 */
app.get('/health', (req, res) => {
  res.json({
    status: 'healthy',
    service: 'agui-event-bus',
    connectedClients: clients.size,
    timestamp: new Date().toISOString()
  });
});

/**
 * Get server info
 */
app.get('/info', (req, res) => {
  res.json({
    service: 'AG-UI Event Bus',
    version: '1.0.0',
    supportedEventTypes: Object.values(EVENT_TYPES),
    maxEventTypes: Object.values(EVENT_TYPES).length,
    connectedClients: clients.size
  });
});

const PORT = process.env.PORT || 3001;
server.listen(PORT, () => {
  console.log(`AG-UI Event Bus server running on port ${PORT}`);
  console.log(`WebSocket endpoint: ws://localhost:${PORT}`);
  console.log(`REST endpoint: http://localhost:${PORT}/events/publish`);
});

// Graceful shutdown
process.on('SIGINT', () => {
  console.log('Shutting down AG-UI Event Bus server...');
  wss.close(() => {
    console.log('WebSocket server closed');
    process.exit(0);
  });
});