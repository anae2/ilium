/**
 * Interaction Handler for SDL Compiler
 * 
 * Generates stubs for interaction handlers (events).
 */

/**
 * Generate interaction handlers for the SDL surface
 * @param {Array} interactions - Array of interaction definitions from SDL
 * @returns {string} JS code for interaction handlers
 */
function generateInteractions(interactions) {
  if (!interactions || interactions.length === 0) {
    return '';
  }
  
  let handlersCode = '';
  
  interactions.forEach(interaction => {
    const { event, target, handler } = interaction;
    
    // Generate handler function based on handler type
    let handlerFunction = '';
    if (typeof handler === 'string') {
      // Reference to a predefined function
      handlerFunction = `${handler};`;
    } else if (handler && typeof handler === 'object' && handler.type) {
      // Inline action definition
      switch (handler.type) {
        case 'setData':
          handlerFunction = `// Set data: ${JSON.stringify(handler.payload)}`;
          break;
        case 'callFunction':
          handlerFunction = `${handler.payload.functionName || 'noop'}();`;
          break;
        case 'navigate':
          handlerFunction = `// Navigate to: ${handler.payload.path || '/'}`;
          break;
        case 'showNotification':
          handlerFunction = `// Show notification: ${handler.payload.message || ''}`;
          break;
        default:
          handlerFunction = `// Unknown handler type: ${handler.type}`;
      }
    } else {
      handlerFunction = `// Handler: ${JSON.stringify(handler)}`;
    }
    
    // Generate the handler attachment
    if (target) {
      handlersCode += `
      // Event: ${event} on target ${target}
      // ${handlerFunction}
    `;
    } else {
      handlersCode += `
      // Global event: ${event}
      // ${handlerFunction}
    `;
    }
  });
  
  return handlersCode;
}

module.exports = { generateInteractions };
