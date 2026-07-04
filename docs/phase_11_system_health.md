# Phase 11 — System Health, Diagnostics, Runtime Backup, and Restore

## Objective

Phase 11 adds a production-safety layer to Inside Buddy.

The goal is to check whether the project is healthy before running advanced features and to safely back up local runtime data such as memory and internal app data.

## Why this phase matters

Inside Buddy now has many modules:

- Document reading
- RAG question answering
- File management
- Document creation
- Document editing
- Image management
- Computer automation
- Voice assistant
- Memory
- Future AI feature planning

As the project grows, safety becomes very important.

Phase 11 helps prevent:

- Running the app without a virtual environment
- Missing required folders
- Accidentally committing local runtime data
- Losing memory or app data
- Restoring old data without preserving current data
- Continuing development when Git is not clean

## Files added

### `app/system_health.py`

This is the main backend module.

It contains:

- `HealthCheckItem`
- `HealthReport`
- `InsideBuddyHealthChecker`
- `BackupItem`
- `BackupResult`
- `RestoreResult`
- `RuntimeBackupManager`
- `get_platform_summary`

### `scripts/phase_11_system_health.py`

This is the command-line interface for Phase 11.

It supports:

```bash
python scripts/phase_11_system_health.py health
python scripts/phase_11_system_health.py platform
python scripts/phase_11_system_health.py backup --label before_phase_12
python scripts/phase_11_system_health.py list-backups
python scripts/phase_11_system_health.py restore BACKUP_NAME
python scripts/phase_11_system_health.py restore BACKUP_NAME --overwrite
