/**
 * Component Mapper for SDL Compiler
 * 
 * Maps SDL component types to actual React component imports and provides
 * the correct import paths and component names.
 */

/**
 * Map SDL component name to import path
 * @param {string} sdlComponent - SDL component name (e.g., 'EntityCard')
 * @returns {string} Relative import path
 */
function getImportPath(sdlComponent) {
  // Map trusted components to their paths
  const componentMap = {
    'EntityCard': '../components/trusted/EntityCard',
    'TimelineStrip': '../components/trusted/TimelineStrip',
    'FactList': '../components/trusted/FactList',
    'AgentStatusBadge': '../components/trusted/AgentStatusBadge',
    'SearchInput': '../components/trusted/SearchInput',
    'GraphMiniView': '../components/trusted/GraphMiniView',
    'ConversationThread': '../components/trusted/ConversationThread',
    'MetricGauge': '../components/trusted/MetricGauge'
  };
  
  return componentMap[sdlComponent] || `../components/${sdlComponent}`;
}

/**
 * Map SDL component name to React component name (for import)
 * @param {string} sdlComponent - SDL component name
 * @returns {string} Component name to use in import statement
 */
function getComponentName(sdlComponent) {
  // For trusted components, use the same name
  // In a more complex system, this might map differently
  return sdlComponent;
}

/**
 * Get both import path and component name for a component
 * @param {string} sdlComponent - SDL component name
 * @returns {Object} Object with path and name properties
 */
function getComponentInfo(sdlComponent) {
  return {
    path: getImportPath(sdlComponent),
    name: getComponentName(sdlComponent)
  };
}

module.exports = {
  getImportPath,
  getComponentName,
  getComponentInfo
};
