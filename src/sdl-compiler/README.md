# SDL Compiler

This directory contains the SDL (Surface Definition Language) compiler for the Ilium PKA system.
The compiler transforms SDL JSON documents into React component code.

## Files

- `compiler.js` - Main compiler function
- `componentMapper.js` - Maps SDL component types to actual React component imports
- `layoutGenerator.js` - Generates layout CSS and inline styles based on SDL layout specification
- `styleGenerator.js` - Generates inline styles or CSS classes from SDL styles
- `conditionalRenderer.js` - Implements conditional rendering based on SDL visibility rules
- `interactionHandler.js` - Generates stubs for interaction handlers (events)
- `testSDL.js` - Sample SDL document for testing the compiler
- `README.md` - This file

## Usage

The main entry point is the `compileSDL` function in `compiler.js`.

```javascript
const { compileSDL } = require('./compiler');

const sdlDocument = {
  // Your SDL document here
};

const reactComponentCode = compileSDL(sdlDocument);
console.log(reactComponentCode);
```

## SDL Format

SDL documents should follow the schema defined in `../docs/sdl/sdl-schema.json`.

## Component Mapping

The component mapper translates SDL component names to actual component paths:

- `EntityCard` -> `../components/trusted/EntityCard`
- `TimelineStrip` -> `../components/trusted/TimelineStrip`
- `FactList` -> `../components/trusted/FactList`
- `AgentStatusBadge` -> `../components/trusted/AgentStatusBadge`
- `SearchInput` -> `../components/trusted/SearchInput`
- `GraphMiniView` -> `../components/trusted/GraphMiniView`
- `ConversationThread` -> `../components/trusted/ConversationThread`
- `MetricGauge` -> `../components/trusted/MetricGauge`

## License

MIT
