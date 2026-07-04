# Phase 7 - Computer Automation

## Current milestone

Phase 7A builds a safe macOS automation foundation for Inside Buddy.

## Completed in Phase 7A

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
- Execute only approved `.py` and `.sh` scripts from the `approved_scripts` folder.

## Safety rules

Inside Buddy should never perform destructive computer actions silently.

Protected actions include:

- Closing apps.
- Moving files.
- Emptying Trash.
- Running scripts.

The CLI asks for confirmation before risky actions.

## Approved scripts rule

Inside Buddy can only run scripts inside:

```text
approved_scripts/
```

This prevents accidental execution of unknown scripts from random folders.

## Future milestones

### Phase 7B

Connect this automation menu into the main Inside Buddy app.

### Phase 7C

Add natural-language command parsing, for example:

```text
open calculator
create a folder on desktop called invoices
organize my downloads
```

### Phase 7D

Add automation history logs and safer recovery features.

### Phase 7E

Add optional advanced Mac controls where supported.
