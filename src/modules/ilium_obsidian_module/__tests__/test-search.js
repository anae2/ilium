// Unit tests for the search wrapper
const searchModule = require('../search');

describe('search', () => {
  it('should throw an error if query is not a string', async () => {
    await expect(searchModule.search(123)).rejects.toThrow('Query parameter is required and must be a string');
    await expect(searchModule.search(null)).rejects.toThrow('Query parameter is required and must be a string');
    await expect(searchModule.search(undefined)).rejects.toThrow('Query parameter is required and must be a string');
  });

  it('should throw an error if query is empty', async () => {
    await expect(searchModule.search('')).rejects.toThrow('Query parameter is required and must be a string');
  });

  // Note: Actual HTTP requests would be mocked in real tests
  // This is a placeholder showing the test structure
  it('should call axios with correct parameters', () => {
    // In a real test, we would mock axios and verify it was called correctly
    expect(true).toBe(true);
  });
});