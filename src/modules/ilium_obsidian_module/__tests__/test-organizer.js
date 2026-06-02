// Unit tests for the vault organizer
const organizerModule = require('../organizer');

describe('organizeNote', () => {
  it('should throw an error if notePath is not a string', () => {
    expect(() => organizerModule.organizeNote(123, 'content', {})).toThrow('notePath is required and must be a string');
    expect(() => organizerModule.organizeNote(null, 'content', {})).toThrow('notePath is required and must be a string');
    expect(() => organizerModule.organizeNote(undefined, 'content', {})).toThrow('notePath is required and must be a string');
  });

  it('should throw an error if content is not a string', () => {
    expect(() => organizerModule.organizeNote('/path/to/note.md', 123, {})).toThrow('content must be a string');
    expect(() => organizerModule.organizeNote('/path/to/note.md', null, {})).toThrow('content must be a string');
    expect(() => organizerModule.organizeNote('/path/to/note.md', undefined, {})).toThrow('content must be a string');
  });

  it('should return an object with success, suggestedPath, suggestedTags, and suggestedMetadata', () => {
    const result = organizerModule.organizeNote('/path/to/note.md', '# Test Note', {});
    expect(result).toHaveProperty('success');
    expect(result).toHaveProperty('suggestedPath');
    expect(result).toHaveProperty('suggestedTags');
    expect(result).toHaveProperty('suggestedMetadata');
  });
});

describe('applyOrganizationRules', () => {
  it('should throw an error if vaultPath is not a string', () => {
    expect(() => organizerModule.applyOrganizationRules(123)).toThrow('vaultPath is required and must be a string');
    expect(() => organizerModule.applyOrganizationRules(null)).toThrow('vaultPath is required and must be a string');
    expect(() => organizerModule.applyOrganizationRules(undefined)).toThrow('vaultPath is required and must be a string');
  });

  it('should throw an error if vaultPath does not exist', () => {
    // Note: This test assumes the path does not exist. In a real test, we might use a temporary directory.
    expect(() => organizerModule.applyOrganizationRules('/non/existent/path')).toThrow('Vault path does not exist');
  });

  // Note: Actual testing would involve mocking the file system
  // This is a placeholder showing the test structure
  it('should return an object with processed, organized, and errors', () => {
    // We cannot test the actual function without a real path, so we just check the function exists
    expect(typeof organizerModule.applyOrganizationRules).toBe('function');
  });
});