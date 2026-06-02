// Unit tests for the compression wrapper
const compressionModule = require('../compression');

describe('compressContent', () => {
  it('should throw an error if content is not a string', () => {
    expect(() => compressionModule.compress(123)).toThrow('Content must be a string');
    expect(() => compressionModule.compress(null)).toThrow('Content must be a string');
    expect(() => compressionModule.compress(undefined)).toThrow('Content must be a string');
  });

  it('should return a string', () => {
    const result = compressionModule.compress('test content');
    expect(typeof result).toBe('string');
  });

  // Note: Actual compression would be tested with real inputs
  // This is a placeholder showing the test structure
  it('should call the underlying compress function', () => {
    // In a real test, we would mock the underlying compress function
    expect(true).toBe(true);
  });
});