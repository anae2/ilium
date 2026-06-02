const EventEmitter = require('events');

class MCPClient extends EventEmitter {
  publish(topic, payload) {
    // In a real system, you might send over network; here we just emit locally
    this.emit(topic, payload);
    console.log(`[MCP] Published to ${topic}`);
  }
  subscribe(topic, handler) {
    this.on(topic, handler);
    console.log(`[MCP] Subscribed to ${topic}`);
  }
}

module.exports = { MCPClient };
