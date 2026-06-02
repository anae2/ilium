# Ilium Obsidian Module

A consolidated module for Ilium that provides search, compression, vault watching, and organization capabilities for Obsidian vaults.

## Overview

This module combines four key functionalities:
1. **Search** - Query the Ilium vector store via the Ilium Search API
2. **Compression** - Compress large note payloads using the Ilium Context Compression Engine
3. **Live Sync** - Automatically re-index vault changes using the Real-time Vault Watcher
4. **Vault Organization** - Maintain vault organization by applying user-directed rules

## Installation

This module is designed to be used as part of the Ilium system and is loaded automatically by the ModuleRegistry.

## Usage

```javascript
const obsidianModule = require('./src/modules/ilium_obsidian_module');

// Search the vault
const results = await obsidianModule.search("quantum physics", 5);

// Compress content
const compressed = obsidianModule.compress("# Large Markdown Content\n\n...");

// Start the vault watcher
const watcherProcess = obsidianModule.startWatcher();

// Organize a note
const organization = obsidianModule.organizeNote(
  "C:/Ilium/Ilium Vault/Notes/quantum.md",
  "# Quantum Physics\n\n...",
  { tags: ["physics", "science"] }
);

// Apply organization rules to the entire vault
const stats = obsidianModule.applyOrganizationRules("C:/Ilium/Ilium Vault");
```

## API

### search(query, limit = 10)
Search the Ilium vector store.

- `query` (string): Search query
- `limit` (number, optional): Maximum results to return (default: 10)
- Returns: Promise resolving to search results

### compress(content)
Compress content using the context compression engine.

- `content` (string): Content to compress
- Returns: Compressed string

### startWatcher()
Start the real-time vault watcher service.

- Returns: ChildProcess object

### stopWatcher()
Stop the real-time vault watcher service.

### organizeNote(notePath, content, metadata)
Get organization suggestions for a note.

- `notePath` (string): Absolute path to the note
- `content` (string): Note content
- `metadata` (object): Existing note metadata
- Returns: Organization suggestions object

### applyOrganizationRules(vaultPath)
Apply organization rules to the entire vault.

- `vaultPath` (string): Absolute path to the vault directory
- Returns: Organization statistics object

## Configuration

The module uses the following environment variables:

- `ILIUM_SEARCH_URL`: URL of the Ilium Search API (default: http://localhost:3001)
- `ILIUM_OBSIDIAN_TOKEN`: Authentication token for the search API
- `ILIUM_VAULT_PATH`: Path to the Obsidian vault (default: C:/Ilium/Ilium Vault)

## Testing

Run unit tests with:

```bash
npm test
```

## Dependencies

- axios: HTTP client for communicating with Ilium Search API
- ilium_search_api: Provides `/ilium/search` endpoint
- ilium_vault_watcher: Watches vault and triggers `helos.cortex vault sync`
- ilium_context_compression: Provides `compress(content)` utility
- ilium_vault_organizer: Maintains vault organization through rule-based note placement and tagging

## License

ISC