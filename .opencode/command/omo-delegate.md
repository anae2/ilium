# OMO Delegate Command

## Description
Delegate tasks to Oh My OpenAgent (OMO) agents from within the Ilium system.

## Usage
omo-delegate <agent-type> <task-description>

## Examples
omo-delegate ui-coding-agent "Create a React component for user profiles"
omo-delegate feature-developer "Implement a new API endpoint for user management"
omo-delegate debugger "Investigate and fix the memory leak in the data processor"

## Options
  -c, --context <json>    Additional context for the task (JSON format)
  -t, --timeout <ms>      Task timeout in milliseconds (default: 300000)
  -w, --wait              Wait for task completion before returning
  -h, --help              Show help and exit
