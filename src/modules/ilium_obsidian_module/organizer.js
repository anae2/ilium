// Vault Organizer for Ilium Obsidian Module
// Provides functions to maintain vault organization based on user-directed rules

const fs = require('fs');
const path = require('path');

/**
 * Organize a single note based on content and metadata
 * @param {string} notePath - Absolute path to the note file
 * @param {string} content - Content of the note
 * @param {Object} metadata - Existing metadata of the note
 * @returns {Object} Organization suggestions
 */
function organizeNote(notePath, content, metadata) {
  // Validate inputs
  if (!notePath || typeof notePath !== 'string') {
    throw new Error('notePath is required and must be a string');
  }
  
  if (typeof content !== 'string') {
    throw new Error('content must be a string');
  }
  
  if (metadata && typeof metadata !== 'object') {
    throw new Error('metadata must be an object');
  }
  
  // Implementation would use rules from obsidian_management_for_ilium.md
  // to determine proper placement, tagging, and metadata for notes
  // This is a placeholder for the actual organization logic
  
  // In a real implementation, we would:
  // 1. Analyze content for topics, entities, and relationships
  // 2. Apply folder placement rules based on content analysis
  // 3. Suggest tags based on content and existing taxonomy
  // 4. Recommend metadata updates based on organizational rules
  
  return {
    success: true,
    suggestedPath: notePath, // Would be updated based on rules
    suggestedTags: [],       // Would be updated based on content analysis
    suggestedMetadata: {}    // Would be updated based on rules
  };
}

/**
 * Apply organization rules to the entire vault
 * @param {string} vaultPath - Absolute path to the vault directory
 * @returns {Object} Organization statistics
 */
function applyOrganizationRules(vaultPath) {
  // Validate input
  if (!vaultPath || typeof vaultPath !== 'string') {
    throw new Error('vaultPath is required and must be a string');
  }
  
  // Check if vault path exists
  if (!fs.existsSync(vaultPath)) {
    throw new Error(`Vault path does not exist: ${vaultPath}`);
  }
  
  // Helper to recursively collect markdown files
  function collectMarkdownFiles(dir) {
    let results = [];
    const entries = fs.readdirSync(dir, { withFileTypes: true });
    for (const entry of entries) {
      const fullPath = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        results = results.concat(collectMarkdownFiles(fullPath));
      } else if (entry.isFile() && entry.name.endsWith('.md')) {
        results.push(fullPath);
      }
    }
    return results;
  }

  const markdownFiles = collectMarkdownFiles(vaultPath);
  let processed = 0;
  let organized = 0;
  const errors = [];

  for (const filePath of markdownFiles) {
    try {
      const content = fs.readFileSync(filePath, 'utf8');
      // Placeholder metadata extraction (could parse frontmatter later)
      const metadata = {};
      const result = organizeNote(filePath, content, metadata);
      if (result && result.success) {
        organized++;
        // In a real implementation we would move/rename files based on result.suggestedPath
      }
      processed++;
    } catch (err) {
      errors.push({ file: filePath, error: err.message });
    }
  }

  return {
    processed,
    organized,
    errors
  };
}

module.exports = {
  organizeNote,
  applyOrganizationRules
};