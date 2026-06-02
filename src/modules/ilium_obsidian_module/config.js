// Configuration for Ilium Obsidian Module
// Provides configuration values from environment variables with sensible defaults

module.exports = {
  searchUrl: process.env.ILIUM_SEARCH_URL || 'http://localhost:3001',
  authToken: process.env.ILIUM_OBSIDIAN_TOKEN || '',
  vaultPath: process.env.ILIUM_VAULT_PATH || 'C:/Ilium/Ilium Vault'
};