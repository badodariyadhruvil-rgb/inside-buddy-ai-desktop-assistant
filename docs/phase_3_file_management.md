# Phase 3 - File Management

## Goal

Phase 3 adds safe file-management abilities to Inside Buddy.

The assistant can now:

- Search files
- Preview text-based files
- Rename files safely
- Copy files safely
- Move files safely
- Create folders
- Organize folders by file type
- Move files to macOS Trash safely
- Create backups before risky operations
- Log file-management actions

## Safety Principles

Phase 3 follows these safety rules:

- No permanent delete
- Files are moved to Trash instead of permanently deleted
- Backups are created before rename, move, organize, and trash operations
- Existing files are not overwritten automatically
- Risky actions require confirmation in the CLI
- File actions are logged in `storage/file_actions.log`

## Files Added or Updated

- `app/file_manager.py`
- `app/file_cli.py`
- `app/file_safety.py`
- `app/file_logger.py`
- `tests/test_file_manager.py`
- `tests/test_file_safety.py`

## Dependency Added

- `Send2Trash`

Install using:

```bash
python -m pip install Send2Trash