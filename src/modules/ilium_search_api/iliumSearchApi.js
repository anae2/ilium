// Ilium Search API Module
// Provides RESTful search functionality by querying the Helos vector store

const express = require('express');
const axios = require('axios');

class IliumSearchApi {
  /**
   * @param {Object} options - Configuration options
   * @param {Object} options.config - Configuration object
   * @param {string} options.config.helosEndpoint - Helos vector store API endpoint
   * @param {number} options.config.port - Port to run the search API server on
   * @param {number} options.config.timeout - Request timeout in milliseconds
   * @param {string} options.mode - Operation mode: 'hermes' (primary) or 'opencode' (dev)
   */
  constructor({ config = {}, mode = 'hermes' } = {}) {
    this.mode = mode;
    this.moduleId = `ilium_search_api-${mode}-${Date.now()}`;
    
    // Default configuration
    this.config = {
      helosEndpoint: config.helosEndpoint || process.env.HELIOS_ENDPOINT || 'http://localhost:8000',
      port: config.port || process.env.SEARCH_API_PORT || 3001,
      timeout: config.timeout || 5000,
      ...config
    };
    
    // Initialize Express app
    this.app = express();
    this.app.use(express.json());
    
    // Initialize HTTP client for Helos communication
    this.helosClient = axios.create({
      baseURL: this.config.helosEndpoint,
      timeout: this.config.timeout
    });
    
    // Bind methods
    this._setupRoutes = this._setupRoutes.bind(this);
    this._handleSearch = this._handleSearch.bind(this);
    
    console.log(`[IliumSearchApi:${this.moduleId}] Initialized in ${this.mode} mode`);
  }
  
  /**
   * Set up API routes
   * @private
   */
  _setupRoutes() {
    // Health check endpoint
    this.app.get('/health', (req, res) => {
      res.json({ status: 'ok', module: 'ilium_search_api' });
    });
    
    // Search endpoint
    this.app.get('/search', this._handleSearch);
    
    // 404 handler
    this.app.use((req, res) => {
      res.status(404).json({ error: 'Not found' });
    });
    
    // Error handler
    this.app.use((err, req, res, next) => {
      console.error(`[IliumSearchApi:${this.moduleId}] Error:`, err);
      res.status(500).json({ error: 'Internal server error' });
    });
  }
  
  /**
   * Handle search requests
   * @private
   */
  async _handleSearch(req, res) {
    try {
      const { query, limit = 10 } = req.query;
      
      if (!query || typeof query !== 'string') {
        return res.status(400).json({ error: 'Query parameter is required and must be a string' });
      }
      
      const limitNum = parseInt(limit, 10);
      if (isNaN(limitNum) || limitNum <= 0) {
        return res.status(400).json({ error: 'Limit must be a positive integer' });
      }
      
      // Call Helos vector store
      const response = await this.helosClient.post('/search', {
        query: query.trim(),
        limit: limitNum
      });
      
      // Return results
      res.json({
        query: query,
        limit: limitNum,
        results: response.data.results || [],
        timestamp: new Date().toISOString()
      });
    } catch (error) {
      console.error(`[IliumSearchApi:${this.moduleId}] Search error:`, error.message);
      
      if (error.code === 'ECONNABORTED') {
        return res.status(504).json({ error: 'Request to Helos timed out' });
      }
      
      if (error.response) {
        // Helos returned an error
        return res.status(error.response.status).json({
          error: 'Helos service error',
          details: error.response.data
        });
      }
      
      res.status(500).json({ error: 'Internal server error' });
    }
  }
  
  /**
   * Initialize the search API module and start the HTTP server
   * @returns {Promise<void>}
   */
  async initialize() {
    console.log(`[IliumSearchApi:${this.moduleId}] Initializing search API module...`);
    
    // Set up routes
    this._setupRoutes();
    
    console.log(`[IliumSearchApi:${this.moduleId}] Search API module initialized`);
  }
  
  /**
   * Start the HTTP server
   * @returns {Promise<void>}
   */
  async start() {
    return new Promise((resolve, reject) => {
      this.server = this.app.listen(this.config.port, () => {
        console.log(`[IliumSearchApi:${this.moduleId}] Search API server listening on port ${this.config.port}`);
        resolve();
      });
      
      this.server.on('error', (err) => {
        console.error(`[IliumSearchApi:${this.moduleId}] Server error:`, err);
        reject(err);
      });
    });
  }
  
  /**
   * Get the status of the search API module
   * @returns {Object} Status information
   */
  getStatus() {
    return {
      moduleId: this.moduleId,
      mode: this.mode,
      config: {
        helosEndpoint: this.config.helosEndpoint,
        port: this.config.port,
        timeout: this.config.timeout
      },
      server: this.server ? {
        listening: this.server.listening,
        address: this.server.address()
      } : null
    };
  }
  
  /**
   * Shutdown the search API module and HTTP server
   * @returns {Promise<void>}
   */
  async shutdown() {
    console.log(`[IliumSearchApi:${this.moduleId}] Shutting down search API module...`);
    
    if (this.server) {
      return new Promise((resolve, reject) => {
        this.server.close((err) => {
          if (err) {
            console.error(`[IliumSearchApi:${this.moduleId}] Error shutting down server:`, err);
            reject(err);
          } else {
            console.log(`[IliumSearchApi:${this.moduleId}] Search API server shut down`);
            resolve();
          }
        });
      });
    }
    
    console.log(`[IliumSearchApi:${this.moduleId}] Search API module shut down`);
  }
}

module.exports = { IliumSearchApi };