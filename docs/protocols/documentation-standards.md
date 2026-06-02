# Documentation Standards Protocol

## Purpose
Define standards for maintaining project documentation, particularly the living implementation plan, to ensure consistency, traceability, and usability across agent sessions.

## Scope
This protocol applies to:
- Living implementation plans (`plans/*_plan.md`)
- Technical documentation (`docs/`)
- Meeting notes and session summaries
- Implementation records and changelogs

## Documentation Principles

### 1. Living Documents
All major planning documents should be "living" - regularly updated to reflect current status, completed work, and next steps.

### 2. Traceability
Every significant change should be traceable to:
- The session/work period when it was made
- The specific task or decision that prompted it
- Relevant references to code, designs, or external resources

### 3. Consistency
Use consistent formatting, terminology, and structure across all documentation.

### 4. Accessibility
Documentation should be clear and usable by both human developers and AI agents.

## Living Implementation Plan Standards

### Structure
Each living implementation plan should contain:

1. **Header Metadata**
   - Document title and purpose
   - Last updated timestamp (ISO 8601 format)
   - Version or revision identifier if applicable

2. **Project Overview**
   - Brief description of what the plan tracks
   - Key objectives and scope

3. **Current Status**
   - Checklist of completed assessment/review tasks
   - Clear indication of what has been examined/validated

4. **Immediate Next Steps**
   - Ordered list of immediate actions derived from TODO items
   - Clear completion status indicators

5. **Phased Implementation Plan**
   - Clearly defined phases with timeframes
   - Specific tasks within each phase (checkboxes for completion)
   - Deliverables for each phase
   - Testing/validation steps for each phase

6. **Quality Gates**
   - Universal standards that apply across all phases
   - Testing, security, performance, and accessibility requirements

7. **Risk Management**
   - Rollback procedures
   - Fallback options
   - Known risks and mitigation strategies

8. **Notes & Updates Section**
   - Chronological log of significant updates
   - Timestamped entries for each major work session
   - Context about what was accomplished and decisions made

9. **Resources Section**
   - Links to related plans, specifications, and reference materials
   - Pointers to relevant code files and external documentation

### Update Protocol
When updating the living implementation plan:

1. **Timestamp Updates**
   - Update the "Last Updated" timestamp in the header
   - Add a new entry to the Notes & Updates section with:
     * ISO 8601 timestamp
     * Summary of work completed
     * References to relevant sessions or code changes
     * Any blockers or decisions made

2. **Task Completion**
   - Move completed tasks from "pending" to "completed" status
   - Update progress indicators in Immediate Next Steps and Phased sections
   - Add validation notes when applicable

3. **Session References**
   - When work is completed in a specific agent session, reference it:
     * Format: `YYYY-MM-DD HH:MM:SS: [Description] (see session: ses_...)`
     * Include relevant context from the session when helpful

4. **Cross-References**
   - Use relative links to other project documents:
     * Plans: `[Plan Name](plans/plan-name.md)`
     * Documentation: `[Doc Title](docs/path/to/doc.md)`
     * Code: `[File Description](path/to/file.js)`

### Minimum Viable Update
Any update to the living implementation plan should include at minimum:
- Updated timestamp
- One new Notes & Updates entry reflecting work since last update
- Any task status changes that occurred during the work period

## Session Documentation Standards

When concluding work sessions, agents should:

1. **Update the Living Plan**
   - Mark completed tasks
   - Add a Notes & Updates entry
   - Reference the session ID if doing significant work

2. **Create Session Summary (Optional but Recommended)**
   For complex work sessions, create a brief summary in:
   `docs/sessions/ses_[session-id]-[description].md`

   Containing:
   - Session ID and timeframe
   - Objectives and what was attempted
   - What was completed vs. what remains
   - Any blockers or issues encountered
   - Next steps identified
   - Relevant code changes made

3. **Link Related Work**
   - Reference related session documentation when appropriate
   - Use the session ID format: `ses_[alphanumeric]`

## Code Documentation References

When documenting code changes or implementations:

1. **File References**
   - Use relative paths from project root: `src/module/file.js`
   - For functions/classes: `src/module/file.js#functionName`

2. **Implementation Details**
   - When describing implemented features, reference:
     * The specific files modified
     * Key functions or classes changed
     * Configuration updates made
     * Any new files created

3. **Decision Rationales**
   - Document why specific approaches were chosen
   - Reference relevant sections of existing plans or external research
   - Note any trade-offs considered

## Change Tracking

For significant architectural or implementation changes:

1. **Before/After Documentation**
   - Briefly document the state before changes
   - Document what was changed and why
   - Note the expected impact

2. **Migration Notes**
   - If changes require migration steps, document them clearly
   - Include any backward compatibility considerations

3. **Deprecation Warnings**
   - When replacing existing functionality, note what is being deprecated
   - Provide timeline for removal if applicable

## Validation and Review

Documentation should be validated against:

1. **Completeness Check**
   - Does it cover what was actually implemented?
   - Are next steps clear?
   - Are status indicators accurate?

2. **Clarity Check**
   - Is it understandable to someone familiar with the project but not this specific work?
   - Are technical details explained appropriately?
   - Are acronyms defined on first use?

3. **Consistency Check**
   - Does it follow the same format as similar documents?
   - Are terminology and naming conventions consistent?
   - Are links working and pointing to correct locations?

## Example Entry Format

In the Notes & Updates section:
```
- YYYY-MM-DD HH:MM:SS: [Specific accomplishment or decision]. [Relevant context]. (see session: ses_... if applicable)
```

Examples:
```
- 2026-05-30 21:20:00: Updated living implementation plan to reflect completed assessment tasks and ready for Phase 1 initiation. OMO-Hermes bridge implementation expanded with task delegation and validation patterns. (see session: ses_188c4a407ffewmQaewnADgdcen)
- 2026-05-30 21:15:00: Began expanding OMO-Hermes integration in omo-integration.js to handle full bridge functionality between OMO and Hermes agents.
```

## Maintenance Responsibility

The primary agent or session working on implementation tasks is responsible for:
- Updating the living implementation plan before concluding work
- Ensuring documentation reflects actual completed work
- Making the plan the source of truth for what has been done and what remains

All agents should consult the living implementation plan before starting work to understand current status and next steps.