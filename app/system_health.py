from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Literal

HealthStatus = Literal["PASS", "WARN", "FAIL"]

_STATUS_RANK: dict[str, int] = {"PASS": 0, "WARN": 1, "FAIL": 2}


@dataclass(frozen=True)
class HealthCheckItem:
    """One result produced by the Inside Buddy health checker."""

    name: str
    status: HealthStatus
    message: str
    details: dict[str, str] = field(default_factory=dict)


@dataclass
class HealthReport:
    """A full health report containing many health check items."""

    project_root: Path
    created_at: str
    items: list[HealthCheckItem] = field(default_factory=list)

    def add(
        self,
        name: str,
        status: HealthStatus,
        message: str,
        details: dict[str, str] | None = None,
    ) -> None:
        self.items.append(
            HealthCheckItem(
                name=name,
                status=status,
                message=message,
                details=details or {},
            )
        )

    @property
    def overall_status(self) -> HealthStatus:
        if not self.items:
            return "WARN"

        worst_item = max(self.items, key=lambda item: _STATUS_RANK[item.status])
        return worst_item.status

    def status_counts(self) -> dict[str, int]:
        counts = {"PASS": 0, "WARN": 0, "FAIL": 0}

        for item in self.items:
            counts[item.status] += 1

        return counts

    def to_dict(self) -> dict[str, object]:
        return {
            "project_root": str(self.project_root),
            "created_at": self.created_at,
            "overall_status": self.overall_status,
            "status_counts": self.status_counts(),
            "items": [
                {
                    "name": item.name,
                    "status": item.status,
                    "message": item.message,
                    "details": item.details,
                }
                for item in self.items
            ],
        }

    def to_markdown(self) -> str:
        counts = self.status_counts()

        lines = [
            "# Inside Buddy Health Report",
            "",
            f"Project root: `{self.project_root}`",
            f"Created at: `{self.created_at}`",
            f"Overall status: **{self.overall_status}**",
            "",
            "## Summary",
            "",
            f"- PASS: {counts['PASS']}",
            f"- WARN: {counts['WARN']}",
            f"- FAIL: {counts['FAIL']}",
            "",
            "## Checks",
            "",
        ]

        for item in self.items:
            lines.append(f"### {item.status} — {item.name}")
            lines.append("")
            lines.append(item.message)

            if item.details:
                lines.append("")
                for key, value in item.details.items():
                    lines.append(f"- {key}: `{value}`")

            lines.append("")

        return "\n".join(lines).strip() + "\n"


class InsideBuddyHealthChecker:
    """Runs safe diagnostics for the local Inside Buddy project."""

    def __init__(self, project_root: str | Path = ".") -> None:
        self.project_root = Path(project_root).expanduser().resolve()

    def run_all_checks(self) -> HealthReport:
        report = HealthReport(
            project_root=self.project_root,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        self.check_project_root(report)
        self.check_python_version(report)
        self.check_virtual_environment(report)
        self.check_required_paths(report)
        self.check_pytest_available(report)
        self.check_git_status(report)
        self.check_runtime_data_policy(report)

        return report

    def check_project_root(self, report: HealthReport) -> None:
        if not self.project_root.exists():
            report.add("Project root", "FAIL", "The project root folder does not exist.")
            return

        if not self.project_root.is_dir():
            report.add(
                "Project root",
                "FAIL",
                "The project root path exists, but it is not a folder.",
            )
            return

        report.add(
            "Project root",
            "PASS",
            "Project root folder is available.",
            {"path": str(self.project_root)},
        )

    def check_python_version(self, report: HealthReport) -> None:
        version = sys.version_info
        version_text = f"{version.major}.{version.minor}.{version.micro}"

        if version.major == 3 and version.minor >= 11:
            report.add(
                "Python version",
                "PASS",
                "Python version is suitable for Inside Buddy.",
                {"version": version_text},
            )
            return

        report.add(
            "Python version",
            "FAIL",
            "Inside Buddy should run on Python 3.11 or newer.",
            {"version": version_text},
        )

    def check_virtual_environment(self, report: HealthReport) -> None:
        in_venv = sys.prefix != sys.base_prefix or bool(os.environ.get("VIRTUAL_ENV"))

        if in_venv:
            report.add(
                "Virtual environment",
                "PASS",
                "A Python virtual environment appears to be active.",
                {"sys_prefix": sys.prefix},
            )
            return

        report.add(
            "Virtual environment",
            "WARN",
            "No active virtual environment was detected. Activate `.venv` before running the app.",
            {"sys_prefix": sys.prefix},
        )

    def check_required_paths(self, report: HealthReport) -> None:
        required_paths = [
            "app",
            "tests",
            "scripts",
            "docs",
            "requirements.txt",
            "app/__init__.py",
        ]

        missing = [
            relative_path
            for relative_path in required_paths
            if not (self.project_root / relative_path).exists()
        ]

        if missing:
            report.add(
                "Required project paths",
                "FAIL",
                "Some required project paths are missing.",
                {"missing": ", ".join(missing)},
            )
            return

        report.add(
            "Required project paths",
            "PASS",
            "Required project folders and files are present.",
            {"checked": ", ".join(required_paths)},
        )

    def check_pytest_available(self, report: HealthReport) -> None:
        try:
            import pytest  # type: ignore  # noqa: F401
        except Exception as exc:
            report.add(
                "Pytest availability",
                "FAIL",
                "Pytest is not available in the current environment.",
                {"error": str(exc)},
            )
            return

        report.add(
            "Pytest availability",
            "PASS",
            "Pytest is installed and importable.",
        )

    def check_git_status(self, report: HealthReport) -> None:
        git_folder = self.project_root / ".git"

        if not git_folder.exists():
            report.add(
                "Git repository",
                "WARN",
                "This folder does not appear to be a Git repository.",
            )
            return

        try:
            result = subprocess.run(
                ["git", "status", "--porcelain"],
                cwd=self.project_root,
                text=True,
                capture_output=True,
                check=False,
                timeout=10,
            )
        except Exception as exc:
            report.add(
                "Git status",
                "WARN",
                "Git status could not be checked.",
                {"error": str(exc)},
            )
            return

        if result.returncode != 0:
            report.add(
                "Git status",
                "WARN",
                "Git returned an error while checking repository status.",
                {"stderr": result.stderr.strip()},
            )
            return

        changed_lines = [line for line in result.stdout.splitlines() if line.strip()]

        if changed_lines:
            report.add(
                "Git status",
                "WARN",
                "Repository has uncommitted changes.",
                {"changed_items": str(len(changed_lines))},
            )
            return

        report.add("Git status", "PASS", "Git working tree is clean.")

    def check_runtime_data_policy(self, report: HealthReport) -> None:
        gitignore_path = self.project_root / ".gitignore"
        runtime_entries = [
            ".inside_buddy_data/",
            ".inside_buddy_memory/",
            ".inside_buddy_backups/",
        ]

        if not gitignore_path.exists():
            report.add(
                "Runtime data gitignore policy",
                "WARN",
                "`.gitignore` was not found. Runtime data should not be committed.",
            )
            return

        text = gitignore_path.read_text(encoding="utf-8")
        missing_entries = [entry for entry in runtime_entries if entry not in text]

        if missing_entries:
            report.add(
                "Runtime data gitignore policy",
                "WARN",
                "Some local runtime folders are not ignored yet.",
                {"missing_entries": ", ".join(missing_entries)},
            )
            return

        report.add(
            "Runtime data gitignore policy",
            "PASS",
            "Local runtime data folders are protected from accidental Git commits.",
            {"entries": ", ".join(runtime_entries)},
        )


@dataclass(frozen=True)
class BackupItem:
    source: str
    backup_path: str
    item_type: Literal["file", "directory"]


@dataclass(frozen=True)
class BackupResult:
    backup_name: str
    backup_folder: Path
    created_items: list[BackupItem]
    skipped_items: list[str]
    manifest_path: Path

    def to_dict(self) -> dict[str, object]:
        return {
            "backup_name": self.backup_name,
            "backup_folder": str(self.backup_folder),
            "created_items": [item.__dict__ for item in self.created_items],
            "skipped_items": self.skipped_items,
            "manifest_path": str(self.manifest_path),
        }


@dataclass(frozen=True)
class RestoreResult:
    backup_name: str
    restored_items: list[str]
    skipped_items: list[str]
    safety_backup_folder: Path | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "backup_name": self.backup_name,
            "restored_items": self.restored_items,
            "skipped_items": self.skipped_items,
            "safety_backup_folder": str(self.safety_backup_folder)
            if self.safety_backup_folder
            else None,
        }


class RuntimeBackupManager:
    """Creates and restores safe backups for Inside Buddy runtime data."""

    DEFAULT_BACKUP_PATHS = [
        ".inside_buddy_data",
        ".inside_buddy_memory",
    ]

    def __init__(self, project_root: str | Path = ".") -> None:
        self.project_root = Path(project_root).expanduser().resolve()
        self.backup_root = (
            self.project_root / ".inside_buddy_backups" / "runtime_snapshots"
        )

    def create_backup(
        self,
        label: str | None = None,
        include_paths: Iterable[str] | None = None,
    ) -> BackupResult:
        safe_label = self._safe_label(label or "runtime")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_name = f"{timestamp}_{safe_label}"

        backup_folder = self.backup_root / backup_name
        backup_folder.mkdir(parents=True, exist_ok=False)

        relative_paths = list(include_paths or self.DEFAULT_BACKUP_PATHS)

        created_items: list[BackupItem] = []
        skipped_items: list[str] = []

        for relative_path in relative_paths:
            source = self._safe_project_path(relative_path)

            if not source.exists():
                skipped_items.append(f"{relative_path} does not exist")
                continue

            destination = backup_folder / relative_path
            destination.parent.mkdir(parents=True, exist_ok=True)

            if source.is_dir():
                shutil.copytree(source, destination)
                item_type: Literal["file", "directory"] = "directory"
            else:
                shutil.copy2(source, destination)
                item_type = "file"

            created_items.append(
                BackupItem(
                    source=relative_path,
                    backup_path=str(destination.relative_to(backup_folder)),
                    item_type=item_type,
                )
            )

        manifest = {
            "backup_name": backup_name,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "project_root": str(self.project_root),
            "created_items": [item.__dict__ for item in created_items],
            "skipped_items": skipped_items,
        }

        manifest_path = backup_folder / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        return BackupResult(
            backup_name=backup_name,
            backup_folder=backup_folder,
            created_items=created_items,
            skipped_items=skipped_items,
            manifest_path=manifest_path,
        )

    def list_backups(self) -> list[dict[str, object]]:
        if not self.backup_root.exists():
            return []

        backups: list[dict[str, object]] = []

        for folder in sorted(self.backup_root.iterdir(), reverse=True):
            if not folder.is_dir():
                continue

            manifest_path = folder / "manifest.json"

            if manifest_path.exists():
                try:
                    manifest = json.loads(
                        manifest_path.read_text(encoding="utf-8")
                    )
                except json.JSONDecodeError:
                    manifest = {}
            else:
                manifest = {}

            backups.append(
                {
                    "backup_name": folder.name,
                    "backup_folder": str(folder),
                    "created_at": manifest.get("created_at", "unknown"),
                    "created_items": manifest.get("created_items", []),
                    "skipped_items": manifest.get("skipped_items", []),
                }
            )

        return backups

    def restore_backup(self, backup_name: str, overwrite: bool = False) -> RestoreResult:
        backup_folder = self._safe_backup_folder(backup_name)
        manifest_path = backup_folder / "manifest.json"

        if not manifest_path.exists():
            raise FileNotFoundError(f"Backup manifest not found: {manifest_path}")

        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        created_items = manifest.get("created_items", [])

        restored_items: list[str] = []
        skipped_items: list[str] = []
        safety_backup_folder: Path | None = None

        for item in created_items:
            relative_source = str(item["source"])
            backed_up_path = backup_folder / str(item["backup_path"])
            destination = self._safe_project_path(relative_source)

            if not backed_up_path.exists():
                skipped_items.append(f"{relative_source} missing inside backup")
                continue

            if destination.exists():
                if not overwrite:
                    skipped_items.append(
                        f"{relative_source} already exists; use overwrite to replace it"
                    )
                    continue

                if safety_backup_folder is None:
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    safety_backup_folder = (
                        self.project_root
                        / ".inside_buddy_backups"
                        / "before_restore"
                        / timestamp
                    )
                    safety_backup_folder.mkdir(parents=True, exist_ok=True)

                safety_destination = safety_backup_folder / relative_source
                safety_destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(destination), str(safety_destination))

            destination.parent.mkdir(parents=True, exist_ok=True)

            if backed_up_path.is_dir():
                shutil.copytree(backed_up_path, destination)
            else:
                shutil.copy2(backed_up_path, destination)

            restored_items.append(relative_source)

        return RestoreResult(
            backup_name=backup_name,
            restored_items=restored_items,
            skipped_items=skipped_items,
            safety_backup_folder=safety_backup_folder,
        )

    def _safe_label(self, label: str) -> str:
        cleaned = "".join(
            character if character.isalnum() or character in {"-", "_"} else "_"
            for character in label
        )
        cleaned = cleaned.strip("_")

        return cleaned or "runtime"

    def _safe_project_path(self, relative_path: str) -> Path:
        path = Path(relative_path)

        if path.is_absolute():
            raise ValueError("Only project-relative paths are allowed.")

        resolved = (self.project_root / path).resolve()

        if not resolved.is_relative_to(self.project_root):
            raise ValueError(f"Path escapes project root: {relative_path}")

        return resolved

    def _safe_backup_folder(self, backup_name: str) -> Path:
        if backup_name != Path(backup_name).name:
            raise ValueError("Backup name must be a folder name, not a path.")

        backup_folder = (self.backup_root / backup_name).resolve()

        if not backup_folder.is_relative_to(self.backup_root.resolve()):
            raise ValueError("Backup path escapes backup root.")

        if not backup_folder.exists() or not backup_folder.is_dir():
            raise FileNotFoundError(f"Backup folder not found: {backup_name}")

        return backup_folder


def get_platform_summary() -> dict[str, str]:
    return {
        "system": platform.system(),
        "release": platform.release(),
        "machine": platform.machine(),
        "python": platform.python_version(),
    }
