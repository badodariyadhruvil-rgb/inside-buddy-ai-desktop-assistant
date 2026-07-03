from __future__ import annotations

import re
import shutil
from datetime import datetime
from pathlib import Path


class FileSafety:
    """
    Safety helper for file-management operations.

    This class centralizes checks like:
    - path validation
    - file existence checks
    - folder existence checks
    - overwrite prevention
    - backup creation
    - unique destination generation
    """

    def __init__(self, backup_root: str | Path = "storage/backups") -> None:
        self.backup_root = Path(backup_root).expanduser()

    def validate_non_empty_path(self, path: str | Path) -> Path:
        """
        Reject empty paths.
        """

        if path is None:
            raise ValueError("Path cannot be empty.")

        raw_path = str(path).strip()

        if not raw_path:
            raise ValueError("Path cannot be empty.")

        return Path(raw_path).expanduser().resolve()

    def ensure_file_exists(self, file_path: str | Path) -> Path:
        """
        Validate that a path exists and points to a file.
        """

        file = self.validate_non_empty_path(file_path)

        if not file.exists():
            raise FileNotFoundError(f"File does not exist: {file}")

        if not file.is_file():
            raise IsADirectoryError(f"Path is not a file: {file}")

        return file

    def ensure_folder_exists(self, folder_path: str | Path) -> Path:
        """
        Validate that a path exists and points to a folder.
        """

        folder = self.validate_non_empty_path(folder_path)

        if not folder.exists():
            raise FileNotFoundError(f"Folder does not exist: {folder}")

        if not folder.is_dir():
            raise NotADirectoryError(f"Path is not a folder: {folder}")

        return folder

    def ensure_destination_available(
        self,
        destination_path: str | Path,
        overwrite: bool = False,
    ) -> Path:
        """
        Check whether a destination path is safe to use.

        By default, overwrite is disabled.
        """

        destination = self.validate_non_empty_path(destination_path)

        if destination.exists() and not overwrite:
            raise FileExistsError(f"Destination already exists: {destination}")

        if destination.exists() and destination.is_dir():
            raise IsADirectoryError(
                f"Destination points to a folder, not a file: {destination}"
            )

        return destination

    def create_backup(self, file_path: str | Path, operation: str) -> Path:
        """
        Create a backup copy before a risky operation.
        """

        source = self.ensure_file_exists(file_path)

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        safe_operation = self._safe_folder_name(operation)

        backup_folder = self.backup_root / safe_operation / timestamp
        backup_folder.mkdir(parents=True, exist_ok=True)

        backup_file = backup_folder / source.name
        shutil.copy2(source, backup_file)

        return backup_file.resolve()

    def generate_unique_path(self, destination_path: str | Path) -> Path:
        """
        Generate a non-conflicting path.

        Example:
        sample.txt already exists -> sample_1.txt
        """

        destination = self.validate_non_empty_path(destination_path)

        if not destination.exists():
            return destination

        parent = destination.parent
        stem = destination.stem
        suffix = destination.suffix

        counter = 1

        while True:
            candidate = parent / f"{stem}_{counter}{suffix}"

            if not candidate.exists():
                return candidate.resolve()

            counter += 1

    @staticmethod
    def categorize_extension(extension: str) -> str:
        """
        Convert file extension into a folder category.
        """

        normalized_extension = extension.lower().strip()

        documents = {
            ".pdf",
            ".doc",
            ".docx",
            ".txt",
            ".md",
            ".rtf",
            ".odt",
        }

        spreadsheets = {
            ".csv",
            ".xls",
            ".xlsx",
        }

        presentations = {
            ".ppt",
            ".pptx",
        }

        images = {
            ".jpg",
            ".jpeg",
            ".png",
            ".gif",
            ".webp",
            ".heic",
            ".bmp",
            ".tiff",
        }

        audio = {
            ".mp3",
            ".wav",
            ".aac",
            ".flac",
            ".m4a",
        }

        videos = {
            ".mp4",
            ".mov",
            ".avi",
            ".mkv",
            ".webm",
        }

        code = {
            ".py",
            ".js",
            ".ts",
            ".html",
            ".css",
            ".java",
            ".cpp",
            ".c",
            ".h",
            ".json",
            ".yaml",
            ".yml",
            ".sh",
        }

        archives = {
            ".zip",
            ".rar",
            ".7z",
            ".tar",
            ".gz",
        }

        if normalized_extension in documents:
            return "Documents"

        if normalized_extension in spreadsheets:
            return "Spreadsheets"

        if normalized_extension in presentations:
            return "Presentations"

        if normalized_extension in images:
            return "Images"

        if normalized_extension in audio:
            return "Audio"

        if normalized_extension in videos:
            return "Videos"

        if normalized_extension in code:
            return "Code"

        if normalized_extension in archives:
            return "Archives"

        return "Other"

    @staticmethod
    def _safe_folder_name(name: str) -> str:
        """
        Convert any operation name into a safe folder name.
        """

        cleaned_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", name).strip("_")

        return cleaned_name or "operation"