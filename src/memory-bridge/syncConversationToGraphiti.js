/**
 * Memory Bridge Function: syncConversationToGraphiti
 * Syncs full conversation history at session end
 */

const fs = require('fs');
const path = require('path');
const axios = require('axios');

/**
 * Sync conversation history to Graphiti as episodes
 * @param {Object} options - Configuration options
 * @param {string} options.graphitiEndpoint - Graphiti service endpoint
 * @param {string} options.conversationLogPath - Path to conversation log file
 * @param {string} options.sessionId - Current session ID
 * @param {string} options.groupId - Group ID for the episodes (default: 'ilium-conversations')
 * @returns {Promise<Object>} Result of the sync operation
 */
async function syncConversationToGraphiti(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    conversationLogPath = path.join(process.cwd(), '.omo', 'conversation.log'),
    sessionId = generateSessionId(),
    groupId = 'ilium-conversations'
  } = options;

  console.log(`Starting conversation to Graphiti sync...`);
  console.log(`Conversation log path: ${conversationLogPath}`);
  console.log(`Graphiti endpoint: ${graphitiEndpoint}`);
  console.log(`Session ID: ${sessionId}`);
  console.log(`Group ID: ${groupId}`);

  try {
    // Check if conversation log exists
    if (!fs.existsSync(conversationLogPath)) {
      console.log(`Conversation log does not exist: ${conversationLogPath}`);
      return {
        success: true,
        message: 'No conversation log found to sync',
        processed: 0,
        failed: 0
      };
    }

    // Read conversation log
    const conversationContent = fs.readFileSync(conversationLogPath, 'utf8');
    
    if (!conversationContent.trim()) {
      return {
        success: true,
        message: 'Conversation log is empty',
        processed: 0,
        failed: 0
      };
    }

    // Split conversation into meaningful chunks
    const conversationChunks = splitConversationIntoChunks(conversationContent);
    
    console.log(`Split conversation into ${conversationChunks.length} chunks`);

    if (conversationChunks.length === 0) {
      return {
        success: true,
        message: 'No conversation chunks to process',
        processed: 0,
        failed: 0
      };
    }

    // Process each conversation chunk
    let processedCount = 0;
    let failedCount = 0;
    const results = [];

    for (let i = 0; i < conversationChunks.length; i++) {
      const chunk = conversationChunks[i];
      try {
        console.log(`Processing conversation chunk ${i + 1}/${conversationChunks.length}`);

        // Create episode content for this chunk
        const episodeContent = createConversationEpisodeContent(
          chunk, 
          sessionId, 
          i, 
          conversationChunks.length
        );

        // Prepare episode data for Graphiti
        const episodeData = {
          name: `Conversation Session ${sessionId} - Chunk ${i + 1}`,
          content: episodeContent,
          source: `conversation:${sessionId}`,
          source_description: `Conversation history for session ${sessionId}`,
          group_id: groupId,
          timestamp: Date.now() / 1000 // Current timestamp
        };

        // Send episode to Graphiti
        const response = await axios.post(`${graphitiEndpoint}/episodes`, episodeData, {
          headers: {
            'Content-Type': 'application/json'
          }
        });

        console.log(`Successfully synced conversation chunk ${i + 1} to Graphiti`);
        results.push({
          chunkIndex: i,
          success: true,
          episodeId: response.data?.episode?.id || response.data?.id
        });
        processedCount++;

      } catch (error) {
        console.error(`Failed to process conversation chunk ${i + 1}:`, error.message);
        results.push({
          chunkIndex: i,
          success: false,
          error: error.message
        });
        failedCount++;
      }
    }

    return {
      success: failedCount === 0,
      message: `Processed ${processedCount} conversation chunks, ${failedCount} failed`,
      processed: processedCount,
      failed: failedCount,
      results: results
    };

  } catch (error) {
    console.error('Error in syncConversationToGraphiti:', error);
    return {
      success: false,
      message: `Sync failed: ${error.message}`,
      processed: 0,
      failed: 0,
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
 * Split conversation into meaningful chunks
 * @param {string} content - Conversation content
 * @returns {Array} Array of conversation chunks
 */
function splitConversationIntoChunks(content) {
  // Split by double newlines (paragraph breaks) first
  const paragraphs = content.split(/\n\s*\n/).filter(p => p.trim().length > 0);
  
  // If we have very few paragraphs, try splitting by single newlines
  if (paragraphs.length < 3) {
    const lines = content.split('\n').filter(l => l.trim().length > 0);
    // Group lines into chunks of ~5 lines each
    const chunks = [];
    for (let i = 0; i < lines.length; i += 5) {
      chunks.push(lines.slice(i, i + 5).join('\n'));
    }
    return chunks.filter(c => c.trim().length > 0);
  }
  
  // Group paragraphs into chunks of reasonable size
  const chunks = [];
  let currentChunk = '';
  
  for (const paragraph of paragraphs) {
    // If adding this paragraph would make the chunk too large, start a new one
    if ((currentChunk + paragraph).length > 1000 && currentChunk.length > 0) {
      chunks.push(currentChunk);
      currentChunk = paragraph;
    } else {
      currentChunk += (currentChunk ? '\n\n' : '') + paragraph;
    }
  }
  
  // Add the last chunk if it exists
  if (currentChunk.length > 0) {
    chunks.push(currentChunk);
  }
  
  return chunks;
}

/**
 * Create episode content from conversation chunk
 * @param {string} chunk - Conversation chunk content
 * @param {string} sessionId - Session ID
 * @param {number} chunkIndex - Index of this chunk
 * @param {number} totalChunks - Total number of chunks
 * @returns {string} Formatted episode content
 */
function createConversationEpisodeContent(chunk, sessionId, chunkIndex, totalChunks) {
  return `
CONVERSATION HISTORY EPISODE
============================

Session ID: ${sessionId}
Chunk: ${chunkIndex + 1} of ${totalChunks}
Timestamp: ${new Date().toISOString()}
Content Type: conversation-log

CONVERSATION CONTENT:
${chunk}

---
This episode was automatically generated from the conversation history
as part of the Ilium PKA system's memory bridge functionality at session end.
`.trim();
}

module.exports = { syncConversationToGraphiti };
