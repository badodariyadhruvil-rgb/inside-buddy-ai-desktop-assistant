# Inside Buddy — Super Phase 1 Brain

## Goal

Super Phase 1 adds the first advanced brain layer to Inside Buddy.

The brain does not directly execute actions. Its job is to understand a plain-English command and produce a safe structured decision.

## Why this exists

Before this layer, Inside Buddy had many separate abilities:

- Document reading
- RAG question answering
- File management
- Document creation
- Document editing
- Image management
- Computer automation
- Voice assistant
- Memory
- Health checks

The missing part was a central decision layer.

This brain answers:

1. What does the user want?
2. Which Inside Buddy module should handle it?
3. Is the request read-only, safe, risky, or unsupported?
4. Should the app ask for confirmation?
5. What should happen next?

## Current approach

This version uses a deterministic rule-based router.

That means it uses known keywords and phrases to classify commands.

This is the safest first approach because:

- It works offline.
- It does not need an API key.
- It is private.
- It is easy to test.
- It is predictable.
- It avoids executing risky work automatically.

## Supported intents

- ask_documents
- summarize_documents
- search_files
- organize_files
- create_document
- edit_document
- manage_images
- automate_computer
- voice_command
- memory_add
- memory_search
- system_health
- help
- unknown

## Safety levels

### read_only

The command only reads or searches data.

Examples:

- Ask documents
- Summarize PDF
- Search files
- Show memory
- Run health check

### safe

The command creates something new but does not overwrite existing files.

Examples:

- Create a new report
- Save a memory note

### needs_confirmation

The command may change files, documents, images, or system state.

Examples:

- Organize folder
- Edit document
- Manage duplicate images
- Open/close apps

### high_risk

The command contains destructive words such as delete, trash, wipe, overwrite, or reset.

These must always require exact confirmation.

### unsupported

The command could not be matched clearly.

## How to run

From the project root:

```bash
python scripts/super_phase_1_brain_cli.py --examples
md
