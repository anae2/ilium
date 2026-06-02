// Search Wrapper for Ilium Search API
// Provides a thin wrapper around the ilium_search_api module

const axios = require('axios');

// Default configuration - in practice, this would come from system config or env vars
const CONFIG = {
  searchUrl: process.env.ILIUM_SEARCH_URL || 'http://localhost:3001',
  authToken: process.env.ILIUM_OBSIDIAN_TOKEN || ''
};

/**
 * Search the Ilium vector store
 * @param {string} query - Search query
 * @param {number} limit - Maximum number of results to return
 * @returns {Promise<Object>} Search results
 */
async function search(query, limit = 10) {
  if (!query || typeof query !== 'string') {
    throw new Error('Query parameter is required and must be a string');
  }

  try {
    const response = await axios.get(`${CONFIG.searchUrl}/ilium/search`, {
      params: { query, limit },
      headers: { Authorization: `Bearer ${CONFIG.authToken}` }
    });
    return response.data;
  } catch (error) {
    throw new Error(`Search failed: ${error.message}`);
  }
}

module.exports = { search };