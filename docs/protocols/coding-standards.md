# Coding Standards

> Unified standards for all Ilium and Helos code.

## File Naming

| Language | Convention | Example |
|----------|------------|---------|
| Node.js | camelCase | `daimonServer.js`, `eventBridge.js` |
| Python | snake_case | `event_bridge.py`, `daimon_events.py` |
| React | PascalCase | `AgentStatusPanel.jsx` |
| Docs | kebab-case | `daimon-system.md` |
| Config | lowercase | `config.yaml`, `mkdocs.yml` |

## Encoding

- **Always** UTF-8 without BOM
- BOM characters (\uFEFF) cause issues in both Python imports and JSX parsing
- Add to `.editorconfig`: `charset = utf-8`

## Python Standards

### Style
- Use `from __future__ import annotations` at top of every Python file
- Prefer modern union syntax: `str | None` over `Optional[str]`
- Type hints on all public functions
- Docstrings in Google style or NumPy style (pick one, be consistent)

### Module Structure
```python
"""Module docstring."""

from __future__ import annotations

import stdlib
import third_party
import local

logger = logging.getLogger(__name__)


def public_function(arg: str) -> dict:
    """Short description.
    
    Args:
        arg: Description.
    
    Returns:
        Description.
    """
    ...


class PublicClass:
    """Class docstring."""
    
    def __init__(self, config: Config) -> None:
        self.config = config
```

### Error Handling
- Use specific exception types
- Log at appropriate levels (DEBUG for flow, INFO for milestones, WARNING for recoverable, ERROR for failures)
- Never silently swallow exceptions

## Node.js Standards

### Style
- Use `const` by default, `let` only when reassignment needed
- Prefer `async/await` over raw Promises
- Use CommonJS (`require`/`module.exports`) — consistent with existing codebase
- Type complex objects with JSDoc: `@param {DaimonSpirit} spirit`

### Module Structure
```javascript
/**
 * Module docstring.
 */

const { EventEmitter } = require('events');
const { SomeClass } = require('./someClass');


class MyClass {
  constructor(config) {
    this.config = config;
  }
  
  async doWork(input) {
    // ...
  }
}

module.exports = { MyClass };
```

## React Standards

### Component Structure
```jsx
import React, { useEffect, useState } from 'react';
import { useAgentStore } from '../../store/useAgentStore';
import './ComponentName.css';

const ComponentName = ({ propA, propB }) => {
  const [localState, setLocalState] = useState(null);
  const { daimons } = useAgentStore((state) => state);
  
  useEffect(() => {
    // side effects
  }, [propA]);
  
  if (!daimons) return <div>Loading...</div>;
  
  return (
    <div className="component-name">
      {/* JSX */}
    </div>
  );
};

export default ComponentName;
```

## Documentation Standards

- Every subdirectory with >2 source files gets a `README.md`
- Every public API function gets a docstring with Args/Returns
- Architecture decisions go in `helos/architectures/v1/decisions/YYYY-MM-DD-title.md`
- Update `docs/index.md` when adding new top-level documentation pages

## Research Directive

**Graphiti-first, then web.** When researching any topic:

1. **Query Graphiti first** — search the knowledge graph for existing research, notes, and entity relationships. This is the system's accumulated knowledge and prevents redundant research.
2. **Search the web second** — for information not in Graphiti, use web search to find current, authoritative sources.
3. **Synthesize and store** — combine Graphiti context + web findings into a synthesis, then store back to Graphiti as a new episode and reflect to Obsidian.
4. **Obsidian is the UI layer** — write formatted markdown to the vault for Helen's review. Graphiti is the source of truth; Obsidian is the reflection.

**Do NOT reference the Obsidian vault as the primary knowledge source.** The vault is a read-optimized UI. Graphiti is the query-optimized backend. Always query Graphiti first, then the web, then write results to both.

## Naming Conventions

### Daimons
- **Name**: lowercase, mythological figure (`thoth`, `ptah`, `seshat`, `maat`, `anpu`)
- **File**: `createThoth()` in `daimons.js`
- **Domain**: `research`, `development`, `system`, `philosophy`, `daimon_mgmt`
- **Color**: Each Daimon has a canonical color (stored in frontend store)
- **Glyph**: Each Daimon has a Unicode/Egyptian glyph (stored in frontend store)

### Events
- **Format**: `category.action` (e.g., `research.query`, `system.health_check`)
- **Categories**: `research`, `development`, `system`, `philosophy`, `daimon_mgmt`, `daimon` (lifecycle)
- **Lifecycles**: `daimon.initialized`, `daimon.activated`, `daimon.deactivated`, `daimon.error`

### Files
- **Test files**: `*.test.js` or `test_*.py` alongside source
- **Config files**: `config.yaml` or `config.js`
- **Docs**: Each major subsystem has a doc in `docs/architecture/`
