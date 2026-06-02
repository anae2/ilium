// Unit tests for the watcher controller
const watcherModule = require('../watcher');

describe('startWatcher', () => {
  it('should be a function', () => {
    expect(typeof watcherModule.startWatcher).toBe('function');
  });
});

describe('stopWatcher', () => {
  it('should be a function', () => {
    expect(typeof watcherModule.stopWatcher).toBe('function');
  });
});