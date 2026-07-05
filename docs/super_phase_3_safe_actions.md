# Inside Buddy — Super Phase 3 Safe Action Executor

## Goal

Super Phase 3 gives Inside Buddy the ability to safely prepare and perform file actions.

This phase connects natural language commands to controlled file operations.

## Why this phase exists

Earlier phases allowed Inside Buddy to understand commands and answer from documents.

Super Phase 3 moves the assistant toward action:

- Search files
- Create folders
- Copy files
- Move files
- Rename files
- Organize folders
- Safe-delete files

## Safety design

Inside Buddy does not directly perform file changes unless the user adds:

```bash
--apply
