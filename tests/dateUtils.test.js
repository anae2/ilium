// Tests for date utility functions
const { formatTimestamp, formatTimestampISO, getTimestamp } = require('../src/utils/dateUtils');

describe('Date Utility Functions', () => {
  test('formatTimestamp should return a string', () => {
    const result = formatTimestamp(new Date());
    expect(typeof result).toBe('string');
  });

  test('formatTimestampISO should return ISO string format', () => {
    const date = new Date('2023-01-01T12:00:00Z');
    const result = formatTimestampISO(date);
    expect(result).toBe('2023-01-01T12:00:00.000Z');
  });

  test('getTimestamp should return a number', () => {
    const result = getTimestamp();
    expect(typeof result).toBe('number');
    expect(result).toBeGreaterThan(0);
  });

  test('formatTimestamp should handle invalid dates gracefully', () => {
    const result = formatTimestamp('invalid-date');
    // Should not throw, but return an invalid date string
    expect(typeof result).toBe('string');
  });
});