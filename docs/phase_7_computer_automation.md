# Phase 7 - Computer Automation

## Status

Phase 7 is complete at the safe foundation level.

## Completed sub-phases

### Phase 7A - Safe automation core

Completed:

- Open macOS applications.
- Close macOS applications.
- Launch safe websites.
- Create folders.
- Reveal files and folders in Finder.
- Set system volume.
- Change wallpaper.
- Organize folders by file type.
- Preview folder organization before moving files.
- Empty Trash only after exact confirmation.
- Execute only approved Python and shell scripts from the approved_scripts folder.

### Phase 7B - Reusable automation menu

Completed:

- Created reusable Phase 7 menu.
- Standalone script uses the reusable menu.
- Phase 7 can run independently without breaking the main app.

### Phase 7C - Natural-language automation commands

Completed examples:

- open calculator
- launch https://www.google.com
- create folder demo_phase_7
- create a folder on desktop called invoices
- set volume to 40
- get volume
- mute volume
- unmute volume
- battery status
- organize ~/Downloads dry run
- empty trash

### Phase 7D - Automation history

Completed:

- Automation actions are saved as JSON Lines.
- Default history path: storage/automation_history.jsonl
- The Phase 7 menu can show recent automation history.

### Phase 7E - Extra safe Mac controls

Completed:

- Get battery status.
- Get current system volume.
- Mute system volume.
- Unmute system volume.
- Sleep display with confirmation.
- Open folder in Finder.

## Safety rules

Inside Buddy should never perform destructive computer actions silently.

Protected actions include:

- Closing apps.
- Moving files.
- Emptying Trash.
- Running scripts.
- Sleeping display.

## Approved scripts rule

Inside Buddy can only run scripts inside:

approved_scripts/

This prevents accidental execution of unknown scripts from random folders.

## How to run Phase 7

Run:

python scripts/computer_automation_cli.py

Optional launcher:

python scripts/run_inside_buddy_phase7.py

## Optional main app connector

A helper script is available:

python scripts/connect_phase7_to_main.py

It creates a backup of app/main.py and adds this helper function:

open_phase7_computer_automation_from_main()

The script does not guess your main menu number. This protects your existing Phase 1 to Phase 6 menu.
