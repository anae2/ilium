# OMO Integration Skill

## Description
This skill enables delegation of tasks to Oh My OpenAgent (OMO) agents from within the Ilium system.

## Capabilities
- Register and manage OMO agents as Ilium subagents
- Delegate tasks to OMO agents using the hermes-opencode-plugin bridge
- Monitor task execution and collect results
- Handle agent lifecycle and communication

## Usage
When you need to delegate complex tasks that benefit from specialized OMO agents, use this skill to:
1. Register the task with an appropriate OMO agent
2. Monitor execution progress
3. Collect and verify results
4. Handle any errors or retries

## Example Delegation
```javascript
// Delegate a frontend UI task to OMO's ui-coding-agent
const taskId = await delegateToOMO({
  agentType: 'ui-coding-agent',
  task: 'Create a React component for displaying user profiles',
  context: { /* relevant context */ }
});
```

## Requirements
- hermes-opencode-plugin properly configured
- OMO agent registry accessible
- Communication channels established

