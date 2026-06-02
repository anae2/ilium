const { compress } = require('./pipeline');

// Simple utility function that agents can import and use
module.exports = {
  compress,
  // For advanced usage, expose the components
  pipeline: require('./pipeline'),
  relevance: require('./relevance'),
  summary: require('./summary')
};