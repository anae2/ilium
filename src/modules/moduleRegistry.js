// Module Registry for Ilium
// Manages loading, registering, and managing system modules

class ModuleRegistry {
  constructor() {
    this.modules = new Map();
    this.modulePaths = [];
  }
  
  // Register a module path to scan for modules
  registerModulePath(path) {
    this.modulePaths.push(path);
    console.log(`Registered module path: ${path}`);
  }
  
  // Load modules from registered paths
  async loadModules() {
    console.log('Loading modules...');
    
     // In a real implementation, this would:
     // 1. Scan registered paths for module definitions
     // 2. Dynamically import modules
     // 3. Initialize and register them
     // 4. Handle dependencies between modules
     
      // For now, we'll simulate loading some core modules
      setTimeout(() => {
        this.registerModule({
          id: 'helos-communication',
          name: 'Helos Communication Module',
          version: '1.0.0',
          description: 'Handles communication with Helos systems',
          initialize: () => console.log('Helos Communication Module initialized')
        });
        
        this.registerModule({
          id: 'task-scheduler',
          name: 'Task Scheduler Module',
          version: '1.0.0',
          description: 'Manages and schedules automated tasks',
          initialize: () => console.log('Task Scheduler Module initialized')
        });
        
        // Register the Ilium Search API module
        const { IliumSearchApi } = require('./ilium_search_api/iliumSearchApi');
        this.registerModule({
          id: 'ilium-search-api',
          name: 'Ilium Search API Module',
          version: '1.0.0',
          description: 'Provides RESTful search functionality via Helos vector store',
          initialize: async () => {
            const searchApi = new IliumSearchApi({
              mode: 'hermes' // In reality, this would come from system config
            });
            await searchApi.initialize();
            await searchApi.start();
            // Store instance for potential later use
            this.searchApiInstance = searchApi;
          }
        });
        
        // Register the Ilium Obsidian Module
        const { search, compress, startWatcher, stopWatcher, organizeNote, applyOrganizationRules } = require('./ilium_obsidian_module');
        this.registerModule({
          id: 'ilium-obsidian-module',
          name: 'Ilium Obsidian Module',
          version: '1.0.0',
          description: 'Consolidated module for Obsidian vault operations',
          initialize: async () => {
            // Module is a library - no initialization needed beyond making functions available
            console.log('Ilium Obsidian Module loaded');
          }
        });
        
        console.log('Modules loaded successfully');
      }, 1000);
  }
  
  // Register a module instance
  registerModule(moduleDefinition) {
    this.modules.set(moduleDefinition.id, {
      ...moduleDefinition,
      initialized: false
    });
    
    // Initialize the module
    if (moduleDefinition.initialize) {
      try {
        moduleDefinition.initialize();
        this.modules.get(moduleDefinition.id).initialized = true;
      } catch (error) {
        console.error(`Failed to initialize module ${moduleDefinition.id}:`, error);
      }
    }
    
    console.log(`Registered module: ${moduleDefinition.name}`);
  }
  
  // Get a module by ID
  getModule(id) {
    return this.modules.get(id);
  }
  
  // List all loaded modules
  listModules() {
    return Array.from(this.modules.values());
  }
  
  // Unload a module
  unloadModule(id) {
    const module = this.modules.get(id);
    if (module) {
      // Call cleanup if available
      if (module.cleanup) {
        try {
          module.cleanup();
        } catch (error) {
          console.error(`Error during cleanup of module ${id}:`, error);
        }
      }
      
      this.modules.delete(id);
      console.log(`Unloaded module: ${id}`);
      return true;
    }
    return false;
  }
}

module.exports = { ModuleRegistry };