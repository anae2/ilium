/**
 * Conditional Renderer for SDL Compiler
 * 
 * Implements conditional rendering based on SDL visibility rules.
 */

/**
 * Generate visibility and animation props for a component based on SDL visibility specification
 * @param {Object} visibilitySpec - SDL visibility specification
 * @returns {Object} Object with condition and animation properties for JSX
 */
function generateVisibility(visibilitySpec) {
  const { show, animation = ''none'' } = visibilitySpec;
  
  // If show is not specified, default to true (always show)
  if (show === undefined) {
    return {
      condition: ''true'',
      animation: animation
    };
  }
  
  // If show is a boolean, return it directly
  if (typeof show === ''boolean'') {
    return {
      condition: show.toString(),
      animation: animation
    };
  }
  
  // If show is an object with a condition and dataSources
  if (show && typeof show === ''object'' && show.condition) {
    const condition = show.condition;
    const dataSources = show.dataSources || [];
    
    // In a real implementation, we would check that the dataSources are available
    // For now, we just return the condition as is
    return {
      condition: `(${condition})`,
      animation: animation
    };
  }
  
  // Fallback: convert to boolean
  return {
    condition: !!show,
    animation: animation
  };
}

module.exports = { generateVisibility };
