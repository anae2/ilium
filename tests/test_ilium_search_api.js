// Unit tests for Ilium Search API Module
const { IliumSearchApi } = require('../src/modules/ilium_search_api/iliumSearchApi');

// Mock axios for testing
jest.mock('axios');

describe('IliumSearchApi', () => {
  let searchApi;
  
  beforeEach(() => {
    searchApi = new IliumSearchApi({
      config: {
        helosEndpoint: 'http://test-helos.example.com',
        port: 3002,
        timeout: 2000
      },
      mode: 'opencode'
    });
  });
  
  afterEach(() => {
    jest.clearAllMocks();
  });
  
  test('should initialize with correct configuration', () => {
    expect(searchApi.moduleId).toContain('ilium_search_api');
    expect(searchApi.mode).toBe('opencode');
    expect(searchApi.config.helosEndpoint).toBe('http://test-helos.example.com');
    expect(searchApi.config.port).toBe(3002);
    expect(searchApi.config.timeout).toBe(2000);
  });
  
  test('should setup routes correctly', () => {
    // Mock the app methods
    searchApi.app.get = jest.fn();
    searchApi.app.use = jest.fn();
    
    searchApi._setupRoutes();
    
    // Should have registered health and search routes
    expect(searchApi.app.get).toHaveBeenCalledWith('/health', expect.any(Function));
    expect(searchApi.app.get).toHaveBeenCalledWith('/search', expect.any(Function));
    expect(searchApi.app.use).toHaveBeenCalledTimes(2); // 404 and error handlers
  });
  
  test('should handle valid search request', async () => {
    // Mock axios response
    const mockResponse = {
      data: {
        results: [
          { id: '1', title: 'Test Result 1', score: 0.95 },
          { id: '2', title: 'Test Result 2', score: 0.87 }
        ]
      }
    };
    
    const axiosMock = require('axios');
    axiosMock.create.mockReturnValue({
      post: jest.fn().mockResolvedValue(mockResponse)
    });
    
    // Re-initialize with mocked axios
    searchApi.helosClient = axiosMock.create({
      baseURL: searchApi.config.helosEndpoint,
      timeout: searchApi.config.timeout
    });
    
    // Mock res object
    const res = {
      json: jest.fn(),
      status: jest.fn().mockReturnThis()
    };
    
    // Mock req object
    const req = {
      query: {
        query: 'test search',
        limit: '5'
      }
    };
    
    await searchApi._handleSearch(req, res);
    
    // Should have called Helos client
    expect(searchApi.helosClient.post).toHaveBeenCalledWith('/search', {
      query: 'test search',
      limit: 5
    });
    
    // Should have returned JSON response
    expect(res.json).toHaveBeenCalledWith({
      query: 'test search',
      limit: 5,
      results: [
        { id: '1', title: 'Test Result 1', score: 0.95 },
        { id: '2', title: 'Test Result 2', score: 0.87 }
      ],
      timestamp: expect.any(String)
    });
  });
  
  test('should handle missing query parameter', async () => {
    const res = {
      json: jest.fn(),
      status: jest.fn().mockReturnThis()
    };
    
    const req = {
      query: {
        limit: '10'
      }
    };
    
    await searchApi._handleSearch(req, res);
    
    expect(res.status).toHaveBeenCalledWith(400);
    expect(res.json).toHaveBeenCalledWith({ error: 'Query parameter is required and must be a string' });
  });
  
  test('should handle invalid limit parameter', async () => {
    const res = {
      json: jest.fn(),
      status: jest.fn().mockReturnThis()
    };
    
    const req = {
      query: {
        query: 'test',
        limit: 'invalid'
      }
    };
    
    await searchApi._handleSearch(req, res);
    
    expect(res.status).toHaveBeenCalledWith(400);
    expect(res.json).toHaveBeenCalledWith({ error: 'Limit must be a positive integer' });
  });
  
  test('should handle Helos timeout error', async () => {
    const axiosMock = require('axios');
    axiosMock.create.mockReturnValue({
      post: jest.fn().mockRejectedValue({ code: 'ECONNABORTED' })
    });
    
    searchApi.helosClient = axiosMock.create({
      baseURL: searchApi.config.helosEndpoint,
      timeout: searchApi.config.timeout
    });
    
    const res = {
      json: jest.fn(),
      status: jest.fn().mockReturnThis()
    };
    
    const req = {
      query: {
        query: 'test',
        limit: '10'
      }
    };
    
    await searchApi._handleSearch(req, res);
    
    expect(res.status).toHaveBeenCalledWith(504);
    expect(res.json).toHaveBeenCalledWith({ error: 'Request to Helos timed out' });
  });
});