from __future__ import annotations

import shutil
import subprocess
import sys
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse


@dataclass(frozen=True)
class AutomationResult:
    """Standard response object returned by every automation action."""

    success: bool
    action: str
    message: str
    details: dict[str, object] = field(default_factory=dict)


class ComputerAutomation:
    """
    Safe macOS-focused automation helper for Inside Buddy.

    This class performs computer actions.
    The menu or future GUI layer handles user confirmation before risky actions.
    """

    IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".heic", ".tiff", ".bmp", ".webp"}

    FILE_CATEGORIES: dict[str, set[str]] = {
        "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".heic", ".tiff"},
        "Documents": {".pdf", ".doc", ".docx", ".txt", ".md", ".rtf"},
        "Spreadsheets": {".csv", ".xls", ".xlsx", ".numbers"},
        "Presentations": {".ppt", ".pptx", ".key"},
        "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
        "Audio": {".mp3", ".wav", ".m4a", ".aac", ".flac"},
        "Video": {".mp4", ".mov", ".avi", ".mkv", ".webm"},
        "Code": {
            ".py",
            ".js",
            ".ts",
            ".html",
            ".css",
            ".json",
            ".xml",
            ".yaml",
            ".yml",
            ".java",
            ".cpp",
            ".c",
            ".h",
            ".swift",
            ".sh",
        },
    }

    def __init__(self, approved_scripts_dir: Path | str | None = None) -> None:
        self.approved_scripts_dir = Path(approved_scripts_dir or "approved_scripts").expanduser().resolve()

    def open_application(self, app_name: str) -> AutomationResult:
        clean_app_name = app_name.strip()
        if not clean_app_name:
            return self._failure("open_application", "Application name cannot be empty.")

        result = self._run_command(["open", "-a", clean_app_name])
        if result.returncode == 0:
            return self._success("open_application", f"Opened application: {clean_app_name}")

        return self._failure(
            "open_application",
            f"Could not open application: {clean_app_name}",
            {"stderr": result.stderr.strip()},
        )

    def close_application(self, app_name: str) -> AutomationResult:
        clean_app_name = app_name.strip()
        if not clean_app_name:
            return self._failure("close_application", "Application name cannot be empty.")

        escaped_name = self._escape_applescript_string(clean_app_name)
        result = self._run_command(["osascript", "-e", f'tell application "{escaped_name}" to quit'])

        if result.returncode == 0:
            return self._success("close_application", f"Closed application: {clean_app_name}")

        return self._failure(
            "close_application",
            f"Could not close application: {clean_app_name}",
            {"stderr": result.stderr.strip()},
        )

    def launch_website(self, url: str) -> AutomationResult:
        clean_url = url.strip()
        parsed_url = urlparse(clean_url)

        if parsed_url.scheme not in {"http", "https"} or not parsed_url.netloc:
            return self._failure(
                "launch_website",
                "Only full http or https URLs are allowed, for example: https://example.com",
            )

        opened = webbrowser.open(clean_url)

        if opened:
            return self._success("launch_website", f"Opened website: {clean_url}")

        return self._failure("launch_website", f"Could not open website: {clean_url}")

    def create_folder(self, folder_path: Path | str) -> AutomationResult:
        path = Path(folder_path).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)

        return self._success("create_folder", f"Folder is ready: {path}", {"path": str(path)})

    def reveal_in_finder(self, target_path: Path | str) -> AutomationResult:
        path = Path(target_path).expanduser().resolve()

        if not path.exists():
            return self._failure("reveal_in_finder", f"Path does not exist: {path}")

        result = self._run_command(["open", "-R", str(path)])

        if result.returncode == 0:
            return self._success("reveal_in_finder", f"Revealed in Finder: {path}")

        return self._failure(
            "reveal_in_finder",
            f"Could not reveal path in Finder: {path}",
            {"stderr": result.stderr.strip()},
        )

    def open_folder(self, folder_path: Path | str) -> AutomationResult:
        path = Path(folder_path).expanduser().resolve()

        if not path.exists() or not path.is_dir():
            return self._failure("open_folder", f"Folder does not exist: {path}")

        result = self._run_command(["open", str(path)])

        if result.returncode == 0:
            return self._success("open_folder", f"Opened folder: {path}")

        return self._failure(
            "open_folder",
            f"Could not open folder: {path}",
            {"stderr": result.stderr.strip()},
        )

    def set_system_volume(self, percent: int) -> AutomationResult:
        if percent < 0 or percent > 100:
            return self._failure("set_system_volume", "Volume must be between 0 and 100.")

        result = self._run_command(["osascript", "-e", f"set volume output volume {percent}"])

        if result.returncode == 0:
            return self._success("set_system_volume", f"System volume set to {percent}%")

        return self._failure(
            "set_system_volume",
            "Could not set system volume.",
            {"stderr": result.stderr.strip()},
        )

    def get_system_volume(self) -> AutomationResult:
        result = self._run_command(["osascript", "-e", "output volume of (get volume settings)"])

        if result.returncode == 0:
            volume_text = result.stdout.strip()
            return self._success(
                "get_system_volume",
                f"Current system volume is {volume_text}%",
                {"volume": volume_text},
            )

        return self._failure(
            "get_system_volume",
            "Could not read system volume.",
            {"stderr": result.stderr.strip()},
        )

    def mute_system_volume(self) -> AutomationResult:
        result = self._run_command(["osascript", "-e", "set volume output muted true"])

        if result.returncode == 0:
            return self._success("mute_system_volume", "System volume muted.")

        return self._failure(
            "mute_system_volume",
            "Could not mute system volume.",
            {"stderr": result.stderr.strip()},
        )

    def unmute_system_volume(self) -> AutomationResult:
        result = self._run_command(["osascript", "-e", "set volume output muted false"])

        if result.returncode == 0:
            return self._success("unmute_system_volume", "System volume unmuted.")

        return self._failure(
            "unmute_system_volume",
            "Could not unmute system volume.",
            {"stderr": result.stderr.strip()},
        )

    def change_wallpaper(self, image_path: Path | str) -> AutomationResult:
        path = Path(image_path).expanduser().resolve()

        if not path.exists() or not path.is_file():
            return self._failure("change_wallpaper", f"Image file does not exist: {path}")

        if path.suffix.lower() not in self.IMAGE_EXTENSIONS:
            return self._failure(
                "change_wallpaper",
                f"Unsupported wallpaper image type: {path.suffix}. Use jpg, png, heic, tiff, bmp, or webp.",
            )

        escaped_path = self._escape_applescript_string(str(path))
        script = f'tell application "System Events" to set picture of every desktop to POSIX file "{escaped_path}"'
        result = self._run_command(["osascript", "-e", script])

        if result.returncode == 0:
            return self._success("change_wallpaper", f"Wallpaper changed to: {path}")

        return self._failure(
            "change_wallpaper",
            "Could not change wallpaper.",
            {"stderr": result.stderr.strip()},
        )

    def organize_downloads_by_type(self, dry_run: bool = True) -> AutomationResult:
        downloads = Path.home() / "Downloads"
        return self.organize_folder_by_type(downloads, dry_run=dry_run)

    def organize_folder_by_type(self, folder_path: Path | str, dry_run: bool = True) -> AutomationResult:
        folder = Path(folder_path).expanduser().resolve()

        if not folder.exists() or not folder.is_dir():
            return self._failure("organize_folder_by_type", f"Folder does not exist: {folder}")

        plan: list[dict[str, str]] = []
        moved: list[dict[str, str]] = []

        for item in sorted(folder.iterdir()):
            if not item.is_file():
                continue

            category = self._category_for_file(item)
            destination_folder = folder / category
            destination_path = self._unique_destination(destination_folder / item.name)

            entry = {
                "file": str(item),
                "category": category,
                "destination": str(destination_path),
            }
            plan.append(entry)

            if not dry_run:
                destination_folder.mkdir(parents=True, exist_ok=True)
                shutil.move(str(item), str(destination_path))
                moved.append(entry)

        if dry_run:
            return self._success(
                "organize_folder_by_type",
                f"Dry run complete. {len(plan)} file(s) would be organized.",
                {"folder": str(folder), "dry_run": True, "plan": plan},
            )

        return self._success(
            "organize_folder_by_type",
            f"Organization complete. {len(moved)} file(s) moved.",
            {"folder": str(folder), "dry_run": False, "moved": moved},
        )

    def empty_trash(self, confirm_phrase: str) -> AutomationResult:
        if confirm_phrase != "EMPTY TRASH":
            return self._failure(
                "empty_trash",
                'Safety check failed. Type exactly "EMPTY TRASH" to confirm.',
            )

        result = self._run_command(["osascript", "-e", 'tell application "Finder" to empty trash'])

        if result.returncode == 0:
            return self._success("empty_trash", "Trash emptied successfully.")

        return self._failure(
            "empty_trash",
            "Could not empty Trash.",
            {"stderr": result.stderr.strip()},
        )

    def execute_approved_script(self, script_path: Path | str) -> AutomationResult:
        path = Path(script_path).expanduser().resolve()
        allowed_folder = self.approved_scripts_dir

        if not self._is_inside_folder(path, allowed_folder):
            return self._failure(
                "execute_approved_script",
                f"Script is blocked. Approved scripts must be inside: {allowed_folder}",
                {"script": str(path)},
            )

        if not path.exists() or not path.is_file():
            return self._failure("execute_approved_script", f"Script does not exist: {path}")

        if path.suffix == ".py":
            command = [sys.executable, str(path)]
        elif path.suffix == ".sh":
            command = ["bash", str(path)]
        else:
            return self._failure(
                "execute_approved_script",
                "Only .py and .sh scripts are supported.",
            )

        result = self._run_command(command, timeout_seconds=120)

        if result.returncode == 0:
            return self._success(
                "execute_approved_script",
                f"Script executed successfully: {path.name}",
                {"stdout": result.stdout.strip(), "stderr": result.stderr.strip()},
            )

        return self._failure(
            "execute_approved_script",
            f"Script failed: {path.name}",
            {
                "stdout": result.stdout.strip(),
                "stderr": result.stderr.strip(),
                "returncode": result.returncode,
            },
        )

    def get_battery_status(self) -> AutomationResult:
        result = self._run_command(["pmset", "-g", "batt"])

        if result.returncode == 0:
            return self._success(
                "get_battery_status",
                "Battery status read successfully.",
                {"battery_status": result.stdout.strip()},
            )

        return self._failure(
            "get_battery_status",
            "Could not read battery status.",
            {"stderr": result.stderr.strip()},
        )

    def sleep_display(self) -> AutomationResult:
        result = self._run_command(["pmset", "displaysleepnow"])

        if result.returncode == 0:
            return self._success("sleep_display", "Display sleep command sent.")

        return self._failure(
            "sleep_display",
            "Could not sleep display.",
            {"stderr": result.stderr.strip()},
        )

    def _category_for_file(self, file_path: Path) -> str:
        suffix = file_path.suffix.lower()

        for category, extensions in self.FILE_CATEGORIES.items():
            if suffix in extensions:
                return category

        return "Other"

    def _unique_destination(self, destination: Path) -> Path:
        if not destination.exists():
            return destination

        counter = 1

        while True:
            candidate = destination.with_name(f"{destination.stem}_{counter}{destination.suffix}")
            if not candidate.exists():
                return candidate

            counter += 1

    def _run_command(self, command: Iterable[str], timeout_seconds: int = 30) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            list(command),
            text=True,
            capture_output=True,
            timeout=timeout_seconds,
            check=False,
        )

    def _is_inside_folder(self, path: Path, folder: Path) -> bool:
        try:
            path.resolve().relative_to(folder.resolve())
            return True
        except ValueError:
            return False

    def _escape_applescript_string(self, value: str) -> str:
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def _success(
        self,
        action: str,
        message: str,
        details: dict[str, object] | None = None,
    ) -> AutomationResult:
        return AutomationResult(True, action, message, details or {})

    def _failure(
        self,
        action: str,
        message: str,
        details: dict[str, object] | None = None,
    ) -> AutomationResult:
        return AutomationResult(False, action, message, details or {})
