/**
 * Graphiti Memory Hook: tool.execute.after auto-store
 * Persists significant tool results
 */

const axios = require('axios');

/**
 * Persist significant tool results to Graphiti as episodes
 * @param {Object} options - Configuration options
 * @param {string} options.graphitiEndpoint - Graphiti service endpoint
 * @param {string} options.toolName - Name of the tool that was executed
 * @param {any} options.toolInput - Input parameters to the tool
 * @param {any} options.toolOutput - Output/result from the tool
 * @param {string} options.agentId - ID of the agent that executed the tool
 * @param {string} options.groupId - Group ID for the episodes (default: 'ilium-tool-results')
 * @returns {Promise<Object>} Result of the persistence operation
 */
async function toolExecuteAfterAutoStore(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    toolName,
    toolInput,
    toolOutput,
    agentId = 'unknown_agent',
    groupId = 'ilium-tool-results'
  } = options;

  // Skip if we don't have meaningful tool output
  if (!shouldPersistToolResult(toolName, toolInput, toolOutput)) {
    return {
      success: true,
      message: 'Tool result not significant enough to persist',
      persisted: false
    };
  }

  console.log(`Persisting tool result for ${toolName} executed by ${agentId}`);
  console.log(`Graphiti endpoint: ${graphitiEndpoint}`);
  console.log(`Group ID: ${groupId}`);

  try {
    // Create episode content from tool execution
    const episodeContent = createToolExecutionEpisodeContent(
      toolName,
      toolInput,
      toolOutput,
      agentId
    );

    // Prepare episode data for Graphiti
    const episodeData = {
      name: `Tool Execution: ${toolName} by ${agentId}`,
      content: episodeContent,
      source: `tool:${toolName}`,
      source_description: `Execution of ${toolName} tool by ${agentId}`,
      group_id: groupId,
      timestamp: Date.now() / 1000 // Current timestamp
    };

    // Send episode to Graphiti
    const response = await axios.post(`${graphitiEndpoint}/episodes`, episodeData, {
      headers: {
        'Content-Type': 'application/json'
      }
    });

    console.log(`Successfully persisted tool result for ${toolName} to Graphiti`);

    return {
      success: true,
      message: `Tool result persisted successfully`,
      persisted: true,
      episodeId: response.data?.episode?.id || response.data?.id
    };

  } catch (error) {
    console.error(`Error in toolExecuteAfterAutoStore for ${toolName}:`, error);
    return {
      success: false,
      message: `Persistence failed: ${error.message}`,
      persisted: false,
      error: error.message
    };
  }
}

/**
 * Determine if a tool result is significant enough to persist
 * @param {string} toolName - Name of the tool
 * @param {any} toolInput - Tool input parameters
 * @param {any} toolOutput - Tool output/result
 * @returns {boolean} True if result should be persisted
 */
function shouldPersistToolResult(toolName, toolInput, toolOutput) {
  // Always persist these important tools
  const alwaysPersistTools = [
    'write',           // File creation/modification
    'edit',            // File edits
    'lsp_diagnostics', // Code quality checks
    'bash',            // Command execution
    'webfetch',        // Web content retrieval
    'websearch',       // Web searches
    'grep',            // Content searching
    'glob'             // File searching
  ];

  if (alwaysPersistTools.includes(toolName)) {
    return true;
  }

  // Persist if tool output contains errors or warnings
  if (toolOutput && typeof toolOutput === 'object') {
    if (toolOutput.error || toolOutput.stderr || 
        (Array.isArray(toolOutput) && toolOutput.some(item => 
          item && (item.error || item.stderr)))) {
      return true;
    }
  }

  // Persist if tool output is substantial (indicating meaningful work)
  if (toolOutput && typeof toolOutput === 'string' && toolOutput.length > 100) {
    return true;
  }

  // Persist if tool output is an array with multiple items
  if (toolOutput && Array.isArray(toolOutput) && toolOutput.length > 5) {
    return true;
  }

  // Don't persist trivial tool results
  return false;
}

/**
 * Create episode content from tool execution
 * @param {string} toolName - Name of the tool
 * @param {any} toolInput - Tool input parameters
 * @param {any} toolOutput - Tool output/result
 * @param {string} agentId - ID of the agent that executed the tool
 * @returns {string} Formatted episode content
 */
function createToolExecutionEpisodeContent(toolName, toolInput, toolOutput, agentId) {
  const inputSummary = summarizeToolInput(toolInput);
  const outputSummary = summarizeToolOutput(toolOutput);
  
  return `
TOOL EXECUTION EPISODE
=====================

Tool: ${toolName}
Agent: ${agentId}
Timestamp: ${new Date().toISOString()}

TOOL INPUT:
${inputSummary}

TOOL OUTPUT:
${outputSummary}

---
This episode was automatically generated from tool execution
as part of the Ilium PKA system's memory hook functionality.
`.trim();
}

/**
 * Summarize tool input for episode content
 * @param {any} toolInput - Tool input parameters
 * @returns {string} Summarized input
 */
function summarizeToolInput(toolInput) {
  if (!toolInput) {
    return 'No input provided';
  }

  if (typeof toolInput === 'string') {
    if (toolInput.length > 200) {
      return toolInput.substring(0, 200) + '...';
    }
    return toolInput;
  }

  if (typeof toolInput === 'object') {
    try {
      const json = JSON.stringify(toolInput, null, 2);
      if (json.length > 300) {
        return json.substring(0, 300) + '...';
      }
      return json;
    } catch (e) {
      return '[Object cannot be serialized]';
    }
  }

  return String(toolInput);
}

/**
 * Summarize tool output for episode content
 * @param {any} toolOutput - Tool output/result
 * @returns {string} Summarized output
 */
function summarizeToolOutput(toolOutput) {
  if (!toolOutput) {
    return 'No output produced';
  }

  if (typeof toolOutput === 'string') {
    if (toolOutput.length > 300) {
      return toolOutput.substring(0, 300) + '...';
    }
    return toolOutput;
  }

  if (typeof toolOutput === 'object') {
    try {
      const json = JSON.stringify(toolOutput, null, 2);
      if (json.length > 500) {
        return json.substring(0, 500) + '...';
      }
      return json;
    } catch (e) {
      return '[Object cannot be serialized]';
    }
  }

  if (Array.isArray(toolOutput)) {
    if (toolOutput.length === 0) {
      return 'Empty array';
    }
    
    // Show first few items and count
    const displayedItems = toolOutput.slice(0, 3);
    const remaining = toolOutput.length - 3;
    
    let summary = displayedItems
      .map(item => {
        if (typeof item === 'string') {
          return `"${item.substring(0, 50)}${item.length > 50 ? '...' : ''}"`;
        } else if (typeof item === 'object') {
          try {
            return JSON.stringify(item);
          } catch (e) {
            return '[Object]';
          }
        } else {
          return String(item);
        }
      })
      .join(', ');
    
    if (remaining > 0) {
      summary += `, and ${remaining} more ${remaining === 1 ? 'item' : 'items'}`;
    }
    
    return summary;
  }

  return String(toolOutput);
}

module.exports = { toolExecuteAfterAutoStore };
