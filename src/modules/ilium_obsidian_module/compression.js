// Compression Wrapper for Ilium Context Compression
// Provides a thin wrapper around the ilium_context_compression module

const { compress } = require('../../modules/ilium-context-compression');

/**
 * Compress content using the Ilium context compression engine
 * @param {string} content - Content to compress
 * @returns {string} Compressed content
 */
function compressContent(content) {
  if (typeof content !== 'string') {
    throw new Error('Content must be a string');
  }
  
  return compress(content);
}

module.exports = { compress: compressContent };