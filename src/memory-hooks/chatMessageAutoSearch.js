/**
 * Graphiti Memory Hook: chat.message auto-search
 * Injects relevant context before LLM calls
 */

const axios = require('axios');

/**
 * Search Graphiti for relevant context before LLM calls
 * @param {Object} options - Configuration options
 * @param {string} options.graphitiEndpoint - Graphiti service endpoint
 * @param {string} options.query - The user query or message content
 * @param {string} options.groupId - Group ID to search within (default: 'ilium-knowledge')
 * @param {number} options.maxResults - Maximum number of results to return (default: 5)
 * @param {number} options.reranker - Whether to use reranker (default: true)
 * @returns {Promise<Object>} Search results with relevant context
 */
async function chatMessageAutoSearch(options = {}) {
  const {
    graphitiEndpoint = 'http://localhost:3000',
    query,
    groupId = 'ilium-knowledge',
    maxResults = 5,
    reranker = true
  } = options;

  if (!query || query.trim() === '') {
    return {
      success: false,
      message: 'Empty query provided',
      context: []
    };
  }

  console.log(`Performing chat.message auto-search for query: "${query.substring(0, 50)}..."`);
  console.log(`Graphiti endpoint: ${graphitiEndpoint}`);
  console.log(`Group ID: ${groupId}`);
  console.log(`Max results: ${maxResults}`);

  try {
    // Prepare search request
    const searchRequest = {
      query: query,
      group_ids: [groupId],
      max_results: maxResults,
      use_reranker: reranker
    };

    // Search Graphiti for relevant context
    const response = await axios.post(`${graphitiEndpoint}/search`, searchRequest, {
      headers: {
        'Content-Type': 'application/json'
      }
    });

    const searchResults = response.data || {};
    const entities = searchResults?.entities || [];
    const episodes = searchResults?.episodes || [];

    // Format results for LLM context injection
    const formattedContext = formatSearchResultsForContext(entities, episodes);

    console.log(`Found ${entities.length} entities and ${episodes.length} episodes for context injection`);

    return {
      success: true,
      message: `Retrieved ${entities.length} entities and ${episodes.length} episodes as context`,
      context: formattedContext,
      rawResults: {
        entities: entities,
        episodes: episodes
      }
    };

  } catch (error) {
    console.error('Error in chatMessageAutoSearch:', error);
    return {
      success: false,
      message: `Search failed: ${error.message}`,
      context: [],
      error: error.message
    };
  }
}

/**
 * Format search results for LLM context injection
 * @param {Array} entities - Entities from Graphiti search
 * @param {Array} episodes - Episodes from Graphiti search
 * @returns {Array} Formatted context items
 */
function formatSearchResultsForContext(entities, episodes) {
  const contextItems = [];

  // Add entity context
  entities.forEach(entity => {
    contextItems.push({
      type: 'entity',
      id: entity.id || 'unknown',
      name: entity.name || 'Unnamed Entity',
      summary: entity.summary || 'No summary available',
      facts: entity.facts || [],
      created_at: entity.created_at ? new Date(entity.created_at * 1000).toISOString() : null
    });
  });

  // Add episode context
  episodes.forEach(episode => {
    contextItems.push({
      type: 'episode',
      id: episode.id || 'unknown',
      source: episode.source || 'unknown',
      content: episode.content || '',
      created_at: episode.created_at ? new Date(episode.created_at * 1000).toISOString() : null
    });
  });

  return contextItems;
}

module.exports = { chatMessageAutoSearch };
