# Phase 13-20 Combined Desktop Sprint

## Goal

This sprint upgrades Inside Buddy from a working assistant into a more professional desktop experience.

## Completed Achievements

- Phase 13: Desktop app upgrade foundation
- Phase 14: Chat UI
- Phase 15: Local document Q&A/search UI
- Phase 16: Safe file manager UI
- Phase 17: Voice-style commands with macOS speech
- Phase 18: Settings and editable memory UI
- Phase 19: Mac launcher generation
- Phase 20: Diagnostics, logs, docs, and tests

## Files Added

- app/desktop_sprint.py
- scripts/inside_buddy_desktop.py
- tests/test_desktop_sprint.py
- docs/phase_13_20_desktop_sprint.md

## Runtime Data

Desktop settings, memory, diagnostics, and logs are stored in:

- .inside_buddy_data/

This folder should stay local and should not be committed to Git.

## Run

Use this command from the project root:

    python scripts/inside_buddy_desktop.py

## Test

Use this command from the project root:

    python -m pytest tests/test_desktop_sprint.py

## Mac Launcher

Create launcher files with:

    python - <<'PY'
    from app.desktop_sprint import create_launcher_files
    print(create_launcher_files())
    PY

Then double-click:

    Open Inside Buddy.command

## Notes

This sprint does not replace the earlier terminal assistant.

It adds a desktop layer safely on top of the existing project.
