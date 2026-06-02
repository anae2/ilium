/**
 * Graphiti Memory Hook: event hook for session stop
 * Full conversation synchronization at session end
 */

const fs = require('fs');
const path = require('path');
const axios = require('axios');

/**
 * Perform full conversation synchronization at session end
 * @param {Object} options - Configuration options
 * @param {string} options.graphitiEndpoint - Graphiti service endpoint
 * @param {string} options.sessionId - Current session ID
 * @param {string} options.conversationLogPath - Path to conversation log file
 * @param {string} options.notepadsDir - Directory containing agent notepads
 * @param {string} options.groupId - Group ID for the episodes (default: 'ilium-session-synced')
 * @returns {Promise<Object>} Result of the synchronization operation
 */
async function eventHookSessionStop(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    sessionId = generateSessionId(),
    conversationLogPath = path.join(process.cwd(), '.omo', 'conversation.log'),
    notepadsDir = path.join(process.cwd(), '.omo', 'notepads'),
    groupId = 'ilium-session-synced'
  } = options;

  console.log(`Starting session stop synchronization...`);
  console.log(`Session ID: ${sessionId}`);
  console.log(`Graphiti endpoint: ${graphitiEndpoint}`);
  console.log(`Group ID: ${groupId}`);

  try {
    const results = {
      conversationSync: null,
      notepadsSync: null,
      success: false
    };

    // 1. Sync conversation history
    console.log('Step 1: Syncing conversation history...');
    results.conversationSync = await syncConversationToGraphiti({
      graphitiEndpoint,
      conversationLogPath,
      sessionId,
      groupId: `${groupId}-conversation`
    });

    // 2. Sync agent notepads
    console.log('Step 2: Syncing agent notepads...');
    results.notepadsSync = await syncNotepadsToGraphiti({
      graphitiEndpoint,
      notepadsDir,
      groupId: `${groupId}-notepads`
    });

    // 3. Create session summary episode
    console.log('Step 3: Creating session summary episode...');
    const sessionSummary = await createSessionSummaryEpisode({
      graphitiEndpoint,
      sessionId,
      conversationLogPath,
      notepadsDir,
      groupId: `${groupId}-summary`
    });

    // Determine overall success
    const conversationSuccess = results.conversationSync?.success || false;
    const notepadsSuccess = results.notepadsSync?.success || false;
    const summarySuccess = sessionSummary?.success || false;
    
    results.success = conversationSuccess && notepadsSuccess && summarySuccess;

    console.log(`Session stop synchronization completed. Success: ${results.success}`);
    return results;

  } catch (error) {
    console.error('Error in eventHookSessionStop:', error);
    return {
      success: false,
      message: `Session stop synchronization failed: ${error.message}`,
      error: error.message
    };
  }
}

/**
 * Generate a session ID based on timestamp
 * @returns {string} Session ID
 */
function generateSessionId() {
  const timestamp = Date.now();
  const randomComponent = Math.floor(Math.random() * 10000).toString().padStart(4, '0');
  return `sess_${timestamp}_${randomComponent}`;
}

/**
 * Create session summary episode
 * @param {Object} options - Configuration options
 * @returns {Promise<Object>} Result of the session summary creation
 */
async function createSessionSummaryEpisode(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    sessionId,
    conversationLogPath,
    notepadsDir,
    groupId
  } = options;

  try {
    // Gather session statistics
    const stats = await gatherSessionStatistics(conversationLogPath, notepadsDir);
    
    // Create episode content
    const episodeContent = createSessionSummaryContent(sessionId, stats);
    
    // Prepare episode data for Graphiti
    const episodeData = {
      name: `Session Summary: ${sessionId}`,
      content: episodeContent,
      source: `session-summary:${sessionId}`,
      source_description: `Summary of session ${sessionId}`,
      group_id: groupId,
      timestamp: Date.now() / 1000 // Current timestamp
    };

    // Send episode to Graphiti
    const response = await axios.post(`${graphitiEndpoint}/episodes`, episodeData, {
      headers: {
        'Content-Type': 'application/json'
      }
    });

    return {
      success: true,
      message: 'Session summary episode created successfully',
      episodeId: response.data?.episode?.id || response.data?.id
    };

  } catch (error) {
    console.error('Error creating session summary episode:', error);
    return {
      success: false,
      message: `Failed to create session summary: ${error.message}`,
      error: error.message
    };
  }
}

/**
 * Gather session statistics from conversation log and notepads
 * @param {string} conversationLogPath - Path to conversation log file
 * @param {string} notepadsDir - Directory containing agent notepads
 * @returns {Object} Session statistics
 */
async function gatherSessionStatistics(conversationLogPath, notepadsDir) {
  const stats = {
    sessionStart: null,
    sessionEnd: new Date().toISOString(),
    messageCount: 0,
    notepadFiles: 0,
    totalNotepadSize: 0,
    agentActivity: {}
  };

  try {
    // Process conversation log if it exists
    if (fs.existsSync(conversationLogPath)) {
      const content = fs.readFileSync(conversationLogPath, 'utf8');
      const lines = content.split('\n').filter(line => line.trim().length > 0);
      stats.messageCount = lines.length;
      
      // Try to extract start time from first line if it contains a timestamp
      if (lines.length > 0) {
        const firstLine = lines[0];
        const timestampMatch = firstLine.match(/\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}/);
        if (timestampMatch) {
          stats.sessionStart = new Date(timestampMatch[0]).toISOString();
        }
      }
    }

    // Process notepad directory if it exists
    if (fs.existsSync(notepadsDir)) {
      const files = fs.readdirSync(notepadsDir);
      stats.notepadFiles = files.length;
      
      let totalSize = 0;
      for (const file of files) {
        try {
          const filePath = path.join(notepadsDir, file);
          const stat = fs.statSync(filePath);
          totalSize += stat.size;
          
          // Track agent activity from notepad filenames
          const agentId = file.split('_')[0] || 'unknown';
          if (!stats.agentActivity[agentId]) {
            stats.agentActivity[agentId] = 0;
          }
          stats.agentActivity[agentId]++;
        } catch (e) {
          // Skip files we can't read
        }
      }
      stats.totalNotepadSize = totalSize;
    }
  } catch (e) {
    console.warn(`Error gathering session statistics: ${e.message}`);
  }

  return stats;
}

/**
 * Create session summary content
 * @param {string} sessionId - Session ID
 * @param {Object} stats - Session statistics
 * @returns {string} Formatted session summary content
 */
function createSessionSummaryContent(sessionId, stats) {
  const agentActivityEntries = Object.entries(stats.agentActivity || {})
    .map(([agent, count]) => `  - ${agent}: ${count} notepad${count !== 1 ? 's' : ''}`)
    .join('\n');

  return `
SESSION SUMMARY EPISODE
======================

Session ID: ${sessionId}
Session Start: ${stats.sessionStart || 'unknown'}
Session End: ${stats.sessionEnd}

SESSION STATISTICS:
- Messages in conversation log: ${stats.messageCount}
- Notepad files updated: ${stats.notepadFiles}
- Total notepad size: ${stats.totalNotepadSize} bytes

AGENT ACTIVITY:
${agentActivityEntries || '  No agent activity recorded'}

---
This episode was automatically generated as a session summary
as part of the Ilium PKA system's memory hook functionality at session end.
`.trim();
}

module.exports = { eventHookSessionStop };
