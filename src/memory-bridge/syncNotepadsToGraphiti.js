/**
 * Memory Bridge Function: syncNotepadsToGraphiti
 * Converts agent notepads to Graphiti episodes
 */

const fs = require('fs');
const path = require('path');
const axios = require('axios');

/**
 * Sync agent notepads to Graphiti as episodes
 * @param {Object} options - Configuration options
 * @param {string} options.graphitiEndpoint - Graphiti service endpoint
 * @param {string} options.notepadsDir - Directory containing agent notepads
 * @param {string} options.groupId - Group ID for the episodes (default: 'ilium-agents')
 * @returns {Promise<Object>} Result of the sync operation
 */
async function syncNotepadsToGraphiti(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    notepadsDir = path.join(process.cwd(), '.omo', 'notepads'),
    groupId = 'ilium-agents'
  } = options;

  console.log(`Starting notepad to Graphiti sync...`);
  console.log(`Notepads directory: ${notepadsDir}`);
  console.log(`Graphiti endpoint: ${graphitiEndpoint}`);
  console.log(`Group ID: ${groupId}`);

  try {
    // Check if notepads directory exists
    if (!fs.existsSync(notepadsDir)) {
      console.log(`Notepads directory does not exist: ${notepadsDir}`);
      console.log('Creating directory and returning early...');
      fs.mkdirSync(notepadsDir, { recursive: true });
      return {
        success: true,
        message: 'Notepads directory created, no notepads to sync',
        processed: 0,
        failed: 0
      };
    }

    // Read notepad files
    const notepadFiles = fs.readdirSync(notepadsDir)
      .filter(file => file.endsWith('.txt') || file.endsWith('.md') || file.endsWith('.json'))
      .map(file => ({
        filename: file,
        filepath: path.join(notepadsDir, file)
      }));

    console.log(`Found ${notepadFiles.length} notepad files to process`);

    if (notepadFiles.length === 0) {
      return {
        success: true,
        message: 'No notepad files found to process',
        processed: 0,
        failed: 0
      };
    }

    // Process each notepad file
    let processedCount = 0;
    let failedCount = 0;
    const results = [];

    for (const notepadFile of notepadFiles) {
      try {
        console.log(`Processing notepad: ${notepadFile.filename}`);

        // Read notepad content
        const content = fs.readFileSync(notepadFile.filepath, 'utf8');
        
        // Extract metadata from filename or content
        const agentId = extractAgentId(notepadFile.filename, content);
        const timestamp = extractTimestamp(notepadFile.filename, content);
        const source = `notepad:${notepadFile.filename}`;

        // Create episode content
        const episodeContent = createEpisodeContent(notepadFile.filename, content, agentId);

        // Prepare episode data for Graphiti
        const episodeData = {
          name: `Agent Notepad: ${agentId} - ${notepadFile.filename}`,
          content: episodeContent,
          source: source,
          source_description: `Agent notepad for ${agentId}`,
          group_id: groupId,
          timestamp: timestamp
        };

        // Send episode to Graphiti
        const response = await axios.post(`${graphitiEndpoint}/episodes`, episodeData, {
          headers: {
            'Content-Type': 'application/json'
          }
        });

        console.log(`Successfully synced notepad ${notepadFile.filename} to Graphiti`);
        results.push({
          filename: notepadFile.filename,
          success: true,
          episodeId: response.data?.episode?.id || response.data?.id
        });
        processedCount++;

      } catch (error) {
        console.error(`Failed to process notepad ${notepadFile.filename}:`, error.message);
        results.push({
          filename: notepadFile.filename,
          success: false,
          error: error.message
        });
        failedCount++;
      }
    }

    return {
      success: failedCount === 0,
      message: `Processed ${processedCount} notepads, ${failedCount} failed`,
      processed: processedCount,
      failed: failedCount,
      results: results
    };

  } catch (error) {
    console.error('Error in syncNotepadsToGraphiti:', error);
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
 * Extract agent ID from filename or content
 * @param {string} filename - Notepad filename
 * @param {string} content - Notepad content
 * @returns {string} Agent ID
 */
function extractAgentId(filename, content) {
  // Try to extract from filename first (e.g., "feature_developer_notes.txt")
  const filenameMatch = filename.match(/^([^_.]+)/);
  if (filenameMatch && filenameMatch[1]) {
    return filenameMatch[1];
  }

  // Try to extract from content (look for agent identifiers)
  const agentIdPatterns = [
    /Agent ID:\s*(\w+)/i,
    /agent:\s*(\w+)/i,
    /^(\w+):/m
  ];

  for (const pattern of agentIdPatterns) {
    const match = content.match(pattern);
    if (match && match[1]) {
      return match[1];
    }
  }

  // Default fallback
  return 'unknown_agent';
}

/**
 * Extract timestamp from filename or content
 * @param {string} filename - Notepad filename
 * @param {string} content - Notepad content
 * @returns {number} Unix timestamp
 */
function extractTimestamp(filename, content) {
  // Try to extract from filename (e.g., "notes_20260531_1200.txt")
  const filenameTimestampMatch = filename.match(/(\d{8})[_-](\d{4})/);
  if (filenameTimestampMatch) {
    const datePart = filenameTimestampMatch[1]; // YYYYMMDD
    const timePart = filenameTimestampMatch[2]; // HHMM
    try {
      const date = new Date(`${datePart.substring(0,4)}-${datePart.substring(4,6)}-${datePart.substring(6,8)}T${timePart.substring(0,2)}:${timePart.substring(2,4)}:00`);
      if (!isNaN(date.getTime())) {
        return Math.floor(date.getTime() / 1000);
      }
    } catch (e) {
      // Ignore and try next method
    }
  }

  // Try to extract from content
  const timestampMatch = content.match(/Timestamp:\s*(\d+)/i);
  if (timestampMatch && timestampMatch[1]) {
    const timestamp = parseInt(timestampMatch[1], 10);
    if (!isNaN(timestamp)) {
      return timestamp;
    }
  }

  // Default to current time
  return Math.floor(Date.now() / 1000);
}

/**
 * Create episode content from notepad file
 * @param {string} filename - Notepad filename
 * @param {string} content - Notepad content
 * @param {string} agentId - Agent ID
 * @returns {string} Formatted episode content
 */
function createEpisodeContent(filename, content, agentId) {
  return `
AGENT NOTEPAD EPISODE
====================

Filename: ${filename}
Agent ID: ${agentId}
Content Type: ${getContentType(filename)}
Sync Timestamp: ${new Date().toISOString()}

NOTEPAD CONTENT:
${content}

---
This episode was automatically generated from the agent's notepad
as part of the Ilium PKA system's memory bridge functionality.
`.trim();
}

/**
 * Get content type based on file extension
 * @param {string} filename - Notepad filename
 * @returns {string} Content type
 */
function getContentType(filename) {
  const ext = path.extname(filename).toLowerCase();
  switch (ext) {
    case '.md':
      return 'markdown';
    case '.json':
      return 'JSON';
    case '.txt':
      return 'text';
    default:
      return 'unknown';
  }
}

module.exports = { syncNotepadsToGraphiti };
