## System Architecture

### Components
- **Ilium**: Node.js-based agent orchestrator with autonomous capabilities
- **Helos**: Python backend with research capabilities, memory management, and documentation system
- **Event Bus**: Unified interface for communication between components

### Key Features
- Self-improving through skills
- Persistent memory across sessions
- Multi-platform gateway support
- Provider agnostic model switching

![Architecture Diagram](architecture/diagram.png)

## Development Workflow

1. **Documentation Phase** - Describe requirements in Markdown
2. **Code Implementation** - Write features in Ilium/Helos
3. **Automated Testing** - Run pytest suite
4. **Documentation Build** - Generate updated docs
5. **Code Review** - Include documentation updates in PR
6. **Merge** - Documentation updates roll out with code changes

## Maintenance

- **Automated Builds**: Trigger documentation rebuild on every PR
- **Style Checks**: Enforce Markdown formatting standards
- **Version Archives**: Keep historical documentation versions
- **Search Index**: Enable cross-document search