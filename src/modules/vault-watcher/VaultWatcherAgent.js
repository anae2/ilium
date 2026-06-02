const { BaseAgent } = require('../system-admin/baseAgent');
const chokidar = require('chokidar');
const fs = require('fs');
const path = require('path');

class VaultWatcherAgent extends BaseAgent {
    constructor(options = {}) {
        super({
            agentType: 'vault-watcher',
            ...options
        });

        this.vaultPath = options.vaultPath || 'C:/Ilium/Ilium Vault';
        this.historicalPaths = options.historicalPaths || [];
        this.filePatterns = options.filePatterns || ['**/*.md', '**/*.excalidraw'];
        this.ignorePatterns = options.ignorePatterns || ['**/.*', '**/_*'];
        this.debounceMs = options.debounceMs || 2000;
        
        this.watcher = null;
        this.pendingChanges = new Map();
        this.debounceTimers = new Map();
        
        // Initialize metrics
        this.metrics.filesProcessed = 0;
        this.metrics.errors = 0;
    }

    async _initializeAgent() {
        console.log(`[VaultWatcherAgent:${this.agentId}] Initializing vault watcher...`);
        
        // Validate vault path exists
        if (!fs.existsSync(this.vaultPath)) {
            throw new Error(`Vault path does not exist: ${this.vaultPath}`);
        }
        
        // Perform initial scan of vault and historical data
        await this._performInitialScan();
        
        // Set up file watcher
        this._setupFileWatcher();
        
        console.log(`[VaultWatcherAgent:${this.agentId}] Vault watcher initialized`);
    }

    async _performInitialScan() {
        console.log(`[VaultWatcherAgent:${this.agentId}] Performing initial vault scan...`);
        
        // Scan main vault
        await this._scanDirectory(this.vaultPath, false);
        
        // Scan historical vaults
        for (const historicalPath of this.historicalPaths) {
            if (fs.existsSync(historicalPath)) {
                console.log(`[VaultWatcherAgent:${this.agentId}] Scanning historical vault: ${historicalPath}`);
                await this._scanDirectory(historicalPath, true);
            } else {
                console.log(`[VaultWatcherAgent:${this.agentId}] Historical vault path does not exist: ${historicalPath}`);
            }
        }
        
        console.log(`[VaultWatcherAgent:${this.agentId}] Initial scan complete`);
    }

    async _scanDirectory(directoryPath, isHistorical = false) {
        try {
            const files = await this._getMatchingFiles(directoryPath);
            for (const filePath of files) {
                await this._processFile(filePath, isHistorical ? 'historical-import' : 'initial-scan');
            }
        } catch (error) {
            console.error(`[VaultWatcherAgent:${this.agentId}] Error scanning directory ${directoryPath}:`, error);
            this.emit('error', { 
                error: error.message, 
                context: `scanning directory ${directoryPath}` 
            });
            this.metrics.errors = (this.metrics.errors || 0) + 1;
        }
    }

    async _getMatchingFiles(directoryPath) {
        // Dynamic import of glob to avoid dependency if not used
        const glob = require('glob');
        const patterns = this.filePatterns.map(pattern => 
            path.join(directoryPath, pattern)
        );
        
        let files = [];
        for (const pattern of patterns) {
            try {
                const matched = glob.sync(pattern, { 
                    ignore: this.ignorePatterns,
                    nodir: true
                });
                files = [...files, ...matched];
            } catch (error) {
                console.warn(`[VaultWatcherAgent:${this.agentId}] Error with glob pattern ${pattern}:`, error.message);
            }
        }
        
        // Remove duplicates while preserving order
        const seen = new Set();
        return files.filter(file => {
            const normalized = path.normalize(file);
            if (seen.has(normalized)) {
                return false;
            }
            seen.add(normalized);
            return true;
        });
    }

    async _processFile(filePath, source = 'watcher', basePath = this.vaultPath) {
        try {
            // Validate file exists (might have been deleted during processing)
            if (!fs.existsSync(filePath)) {
                return;
            }
            
            // If basePath wasn't provided, determine it from the file path
            if (basePath === this.vaultPath) {
                if (!filePath.startsWith(this.vaultPath)) {
                    const historicalPath = this.historicalPaths.find(hp => filePath.startsWith(hp));
                    if (historicalPath) {
                        basePath = historicalPath;
                    }
                    // If not in historical paths either, still use vault path as base
                    // (this might happen with symlinks or edge cases, but we'll handle it)
                }
            }
            
            const relativePath = path.relative(basePath, filePath);
            
            const content = fs.readFileSync(filePath, 'utf8');
            
            // Emit file processed event for Monitoring Agent to handle indexing
            this.emit('fileProcessed', {
                filePath,
                relativePath,
                content,
                source,
                timestamp: new Date().toISOString(),
                size: fs.statSync(filePath).size
            });
            
            // Update metrics
            this.metrics.filesProcessed = (this.metrics.filesProcessed || 0) + 1;
            this.metrics.lastProcessed = new Date().toISOString();
            
        } catch (error) {
            console.error(`[VaultWatcherAgent:${this.agentId}] Error processing file ${filePath}:`, error);
            this.emit('error', { 
                error: error.message, 
                context: `processing file ${filePath}` 
            });
            this.metrics.errors = (this.metrics.errors || 0) + 1;
        }
    }

    _setupFileWatcher() {
        console.log(`[VaultWatcherAgent:${this.agentId}] Setting up file watchers`);
        
        try {
            // Create an array of paths to watch: main vault + historical paths
            const pathsToWatch = [this.vaultPath, ...this.historicalPaths];
            
            // Filter out paths that don't exist
            const validPaths = pathsToWatch.filter(path => fs.existsSync(path));
            
            if (validPaths.length === 0) {
                throw new Error('No valid paths to watch');
            }
            
            // Set up watchers for each valid path
            this.watchers = validPaths.map(watchPath => {
                console.log(`[VaultWatcherAgent:${this.agentId}] Setting up file watcher for ${watchPath}`);
                
                const watcher = chokidar.watch(watchPath, {
                    ignored: this.ignorePatterns,
                    persistent: true,
                    ignoreInitial: true, // Already handled by initial scan
                    depth: 999,
                    awaitWriteFinish: {
                        stabilityThreshold: this.debounceMs / 2,
                        pollInterval: 100
                    }
                });

                // Add file patterns
                const watcherPatterns = this.filePatterns.map(p => path.join(watchPath, p));
                watcher.add(watcherPatterns);

                // Set up event handlers
                watcher
                    .on('add', (filePath) => this._handleFileChange(filePath, 'added', watchPath))
                    .on('change', (filePath) => this._handleFileChange(filePath, 'changed', watchPath))
                    .on('unlink', (filePath) => this._handleFileChange(filePath, 'deleted', watchPath))
                    .on('error', (error) => this.emit('error', { 
                        error: error.message, 
                        context: `file watcher for ${watchPath}` 
                    }));

                return watcher;
            });

            console.log(`[VaultWatcherAgent:${this.agentId}] File watchers started for ${validPaths.length} paths`);
        } catch (error) {
            console.error(`[VaultWatcherAgent:${this.agentId}] Failed to setup file watchers:`, error);
            this.emit('error', { 
                error: error.message, 
                context: 'setting up file watchers' 
            });
            throw error;
        }
    }

    _handleFileChange(filePath, action, basePath) {
        // Validate file still exists (for add/change events)
        if (action !== 'deleted' && !fs.existsSync(filePath)) {
            return;
        }
        
        // Debounce rapid file changes
        const now = Date.now();
        const lastChange = this.pendingChanges.get(filePath) || 0;
        
        if (now - lastChange < this.debounceMs) {
            // Update timestamp but don't process yet
            this.pendingChanges.set(filePath, now);
            return;
        }

        // Clear any existing timer
        if (this.debounceTimers.has(filePath)) {
            clearTimeout(this.debounceTimers.get(filePath));
        }

        // Set new timer
        const timer = setTimeout(() => {
            this.pendingChanges.delete(filePath);
            this.debounceTimers.delete(filePath);
            this._processFile(filePath, `watcher-${action}`, basePath);
        }, this.debounceMs);

        this.pendingChanges.set(filePath, now);
        this.debounceTimers.set(filePath, timer);
    }

    _stopProcessingLoop() {
        // Close all watchers
        if (this.watchers && Array.isArray(this.watchers)) {
            this.watchers.forEach((watcher, index) => {
                try {
                    watcher.close();
                } catch (error) {
                    console.error(`[VaultWatcherAgent:${this.agentId}] Error closing watcher ${index}:`, error);
                }
            });
        } else if (this.watcher) {
            // Backward compatibility for single watcher
            try {
                this.watcher.close();
            } catch (error) {
                console.error(`[VaultWatcherAgent:${this.agentId}] Error closing watcher:`, error);
            }
        }
        this.watchers = null;
        this.watcher = null;
        
        // Clear any pending debounce timers
        for (const [filePath, timer] of this.debounceTimers) {
            clearTimeout(timer);
        }
        this.debounceTimers.clear();
        this.pendingChanges.clear();
    }

    // Override BaseAgent methods for specific functionality
    getStatus() {
        const baseStatus = super.getStatus();
        const isWatching = this.watchers 
            ? this.watchers.some(watcher => watcher !== null) 
            : !!this.watcher;
        return {
            ...baseStatus,
            vaultPath: this.vaultPath,
            historicalPaths: this.historicalPaths,
            isWatching: isWatching,
            pendingChanges: this.pendingChanges.size,
            metrics: {
                ...this.metrics,
                filesProcessed: this.metrics.filesProcessed || 0,
                errors: this.metrics.errors || 0
            }
        };
    }
}

module.exports = { VaultWatcherAgent };