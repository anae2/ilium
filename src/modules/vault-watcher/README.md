# Ilium Vault Watcher Agent

A file system watcher agent for monitoring the Ilium Obsidian vault and historical vaults for changes, built as part of the Ilium System Administrator suite.

## Overview

The VaultWatcherAgent monitors the Ilium Obsidian vault for file changes (additions, modifications, deletions) and emits events that can be consumed by other agents, particularly the Monitoring Agent, to trigger indexing and other processing.

Features:
- Watches for markdown (.md) and excalidraw (.excalidraw) files
- Debounces rapid file changes to prevent excessive processing
- Performs initial scan of both main vault and configured historical vaults
- Integrates with Ilium's event-driven architecture via BaseAgent
- Provides detailed metrics and error handling
- Configurable file patterns and ignored paths

## Installation

This module is part of the Ilium system and requires no additional installation beyond the core dependencies.

## Usage

```javascript
const { VaultWatcherAgent } = require('./src/modules/vault-watcher/VaultWatcherAgent');

// Create and start the watcher agent
const watcher = new VaultWatcherAgent({
    vaultPath: 'C:/Ilium/Ilium Vault',
    historicalPaths: [
        'C:/Ilium/Archives/Vault-Backup-2023',
        'C:/Ilium/Archives/Legacy-Vault'
    ],
    debounceMs: 2000
});

await watcher.initialize();
await watcher.start();

// Listen for processed files
watcher.on('fileProcessed', (fileData) => {
    console.log(`Processed file: ${fileData.relativePath}`);
    // Trigger indexing or other processing here
});

// Handle errors
watcher.on('error', (errorData) => {
    console.error(`Watcher error:`, errorData);
});

// Stop when needed
// await watcher.stop();
// await watcher.shutdown();
```

## Configuration

The agent accepts the following options:

- `vaultPath` (string): Path to the main Ilium Obsidian vault (default: 'C:/Ilium/Ilium Vault')
- `historicalPaths` (array): Array of paths to historical vaults for import (default: [])
- `filePatterns` (array): Glob patterns for files to watch (default: ['**/*.md', '**/*.excalidraw'])
- `ignorePatterns` (array): Glob patterns for files to ignore (default: ['**/.*', '**/_*'])
- `debounceMs` (number): Debounce delay in milliseconds (default: 2000)

## Events

The agent emits the following events:

- `fileProcessed`: Emitted when a file is processed (added, changed, or deleted)
  - `filePath`: Absolute path to the file
  - `relativePath`: Path relative to the vault root
  - `content`: File content as UTF-8 string
  - `source`: Source of the processing ('watcher-added', 'watcher-changed', 'watcher-deleted', 'initial-scan', 'historical-import')
  - `timestamp`: ISO timestamp of processing
  - `size`: File size in bytes

- `error`: Emitted when an error occurs
  - `error`: Error message
  - `context`: Context where the error occurred

- Standard BaseAgent events: `initialized`, `started`, `stopped`, `taskQueued`, `taskCompleted`, `taskFailed`, `historyCleared`

## Integration with Monitoring Agent

The Monitoring Agent can instantiate and manage the VaultWatcherAgent, listening for 'fileProcessed' events to trigger knowledge base updates and other indexing operations.

Example integration in MonitoringAgent:
```javascript
// In MonitoringAgent._initializeAgent()
this.vaultWatcher = new VaultWatcherAgent({
    vaultPath: 'C:/Ilium/Ilium Vault',
    historicalPaths: this.config.historicalVaultPaths || []
});

// Forward events from vault watcher
this.vaultWatcher.on('fileProcessed', (data) => {
    this.emit('vaultFileProcessed', data);
    // Trigger indexing process
    this._triggerIndexing(data);
});

this.vaultWatcher.on('error', (data) => {
    this.emit('vaultWatcherError', data);
});

await this.vaultWatcher.initialize();
```

## Testing

Unit tests should cover:
- File change detection and debouncing
- Initial and historical scanning
- Event emission correctness
- Error handling
- Metrics tracking
- Graceful shutdown

## Dependencies

- Node.js >= 14
- chokidar (file watching)
- glob (pattern matching)
- BaseAgent (Ilium agent foundation)

## License

See the main Ilium repository for licensing information.