// Ilium Obsidian Module
// Consolidated module for Obsidian vault operations

const search = require('./search');
const compression = require('./compression');
const watcher = require('./watcher');
const organizer = require('./organizer');

module.exports = {
  search: search.search,
  compress: compression.compress,
  startWatcher: watcher.startWatcher,
  stopWatcher: watcher.stopWatcher,
  organizeNote: organizer.organizeNote,
  applyOrganizationRules: organizer.applyOrganizationRules
};