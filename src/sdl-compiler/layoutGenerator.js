'use strict';

/**
 * Layout Generator for SDL Compiler
 * 
 * Generates layout CSS and inline styles based on SDL layout specification.
 */

/**
 * Generate layout CSS for the SDL surface
 * @param {Object} layoutSpec - SDL layout specification
 * @returns {string} CSS code for layout
 */
function generateLayout(layoutSpec) {
  const { type = 'fluid', grid, flex } = layoutSpec;
  
  let layoutCSS = '';
  
  switch (type) {
    case 'fixed':
      layoutCSS = 
        .sdl-surface {
          width: 100%;
          max-width: 1200px;
          margin: 0 auto;
          padding: 1rem;
        }
      ;
      break;
    case 'fluid':
      layoutCSS = 
        .sdl-surface {
          width: 100%;
          padding: 1rem;
          box-sizing: border-box;
        }
      ;
      break;
    case 'grid':
      layoutCSS = generateGridLayout(grid || {});
      break;
    case 'flex':
      layoutCSS = generateFlexLayout(flex || {});
      break;
    default:
      layoutCSS = 
        .sdl-surface {
          width: 100%;
          padding: 1rem;
        }
      ;
  }
  
  return layoutCSS;
}

/**
 * Generate grid layout CSS
 * @param {Object} gridSpec - Grid layout specification
 * @returns {string} CSS code for grid layout
 */
function generateGridLayout(gridSpec) {
  const { columns, rows, gap } = gridSpec;
  
  const columnsValue = columns || 'repeat(auto-fill, minmax(250px, 1fr))';
  const rowsValue = rows || 'auto';
  const rowGap = gap?.row || '1rem';
  const columnGap = gap?.column || '1rem';
  
  return 
    .sdl-surface {
      display: grid;
      grid-template-columns: ;
      grid-template-rows: ;
      gap:  ;
      padding: 1rem;
    }
  ;
}

/**
 * Generate flex layout CSS
 * @param {Object} flexSpec - Flex layout specification
 * @returns {string} CSS code for flex layout
 */
function generateFlexLayout(flexSpec) {
  const { direction, wrap, justifyContent, alignItems, alignContent } = flexSpec;
  
  const directionValue = direction || 'row';
  const wrapValue = wrap || 'nowrap';
  const justifyValue = justifyContent || 'flex-start';
  const alignItemsValue = alignItems || 'stretch';
  const alignContentValue = alignContent || 'stretch';
  
  return 
    .sdl-surface {
      display: flex;
      flex-direction: ;
      flex-wrap: ;
      justify-content: ;
      align-items: ;
      align-content: ;
      padding: 1rem;
    }
  ;
}

/**
 * Generate layout style for an individual component
 * @param {Object} layoutSpec - Component layout specification
 * @returns {string} Inline style string
 */
function generateComponentLayout(layoutSpec) {
  const { position, size, margin, padding } = layoutSpec;
  
  const styles = [];
  
  // Position
  if (position) {
    if (position.x !== undefined) styles.push(left: px;);
    if (position.y !== undefined) styles.push(	op: px;);
    if (position.z !== undefined) styles.push(z-index: ;);
  }
  
  // Size
  if (size) {
    if (size.width !== undefined) styles.push(width: ;);
    if (size.height !== undefined) styles.push(height: ;);
  }
  
  // Margin
  if (margin) {
    if (margin.top !== undefined) styles.push(margin-top: px;);
    if (margin.right !== undefined) styles.push(margin-right: px;);
    if (margin.bottom !== undefined) styles.push(margin-bottom: px;);
    if (margin.left !== undefined) styles.push(margin-left: px;);
  }
  
  // Padding
  if (padding) {
    if (padding.top !== undefined) styles.push(padding-top: px;);
    if (padding.right !== undefined) styles.push(padding-right: px;);
    if (padding.bottom !== undefined) styles.push(padding-bottom: px;);
    if (padding.left !== undefined) styles.push(padding-left: px;);
  }
  
  return styles.length > 0 ? style={{ }} : '';
}

module.exports = {
  generateLayout,
  generateComponentLayout
};
