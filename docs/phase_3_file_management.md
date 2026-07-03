# Phase 3 - File Management

## Goal

Phase 3 adds file-management abilities to Inside Buddy.

The assistant will gradually learn to:

- Search files
- Locate files
- Rename files
- Move files
- Copy files
- Delete files safely
- Create folders
- Organize folders

## Milestone 3.1 - Safe File Search

This milestone adds the ability to search files inside a selected folder.

Supported features:

- Search by file name
- Filter by extension
- Search recursively inside subfolders
- Return file metadata:
  - file name
  - full path
  - extension
  - file size
  - last modified date

## Safety

This milestone is read-only.

It does not:

- Rename files
- Move files
- Copy files
- Delete files
- Modify folder contents

## Files Added

- `app/file_manager.py`
- `app/file_cli.py`
- `tests/test_file_manager.py`

## How to Run

```bash
python -m app.file_cli