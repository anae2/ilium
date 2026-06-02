/**
 * Style Generator for SDL Compiler
 * 
 * Generates inline styles or CSS classes from SDL styles.
 */

/**
 * Generate global styles for the SDL surface
 * @param {Object} stylesSpec - SDL styles specification
 * @returns {string} CSS code for global styles
 */
function generateStyles(stylesSpec) {
  const { theme, colorScheme, typography, spacing } = stylesSpec;
  
  let stylesCSS = \"\";
  
  // Theme
  if (theme) {
    stylesCSS += \
      :root {
        --sdl-theme: \"\";
      }
    \;
  }
  
  // Color scheme
  if (colorScheme && typeof colorScheme === 'object') {
    const colorEntries = Object.entries(colorScheme).map(([key, value]) => {
      return \--sdl-color-: ;\;
    }).join('\\n');
    if (colorEntries) {
      stylesCSS += \
        :root {
          
        }
      \;
    }
  }
  
  // Typography
  if (typography && typeof typography === 'object') {
    const typoEntries = Object.entries(typography).map(([key, value]) => {
      return \--sdl-typo-: ;\;
    }).join('\\n');
    if (typoEntries) {
      stylesCSS += \
        :root {
          
        }
      \;
    }
  }
  
  // Spacing
  if (spacing && typeof spacing === 'object') {
    const spacingEntries = Object.entries(spacing).map(([key, value]) => {
      return \--sdl-spacing-: ;\;
    }).join('\\n');
    if (spacingEntries) {
      stylesCSS += \
        :root {
          
        }
      \;
    }
  }
  
  return stylesCSS;
}

/**
 * Generate style for an individual component
 * @param {Object} styleSpec - Component style specification
 * @returns {string} Inline style string
 */
function generateComponentStyle(styleSpec) {
  const styles = [];
  
  // Handle direct style properties
  Object.entries(styleSpec).forEach(([key, value]) => {
    // Convert camelCase to kebab-case for CSS
    const cssKey = key.replace(/([A-Z])/g, '-').toLowerCase();
    
    if (typeof value === 'string' || typeof value === 'number') {
      styles.push(${cssKey}: \"\";);
    } else if (value && typeof value === 'object') {
      // Handle nested objects (like { color: { main: '#fff' } })
      // For simplicity, we'll stringify and hope it's a simple value
      // In a real implementation, we'd handle specific known nested structures
      styles.push(${cssKey}: ;);
    }
  });
  
  return styles.length > 0 ? style={{ }} : \"\";
}

module.exports = {
  generateStyles,
  generateComponentStyle
};
