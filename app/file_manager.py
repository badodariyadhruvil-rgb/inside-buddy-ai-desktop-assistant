from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from app.file_logger import log_file_action
from app.file_safety import FileSafety

try:
    from send2trash import send2trash
except ImportError:  # pragma: no cover
    send2trash = None


TEXT_PREVIEW_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".yaml", ".yml"}


def format_file_size(size_bytes: int) -> str:
    """
    Convert bytes into a human-readable file size.
    """

    if size_bytes < 0:
        raise ValueError("File size cannot be negative.")

    units = ["bytes", "KB", "MB", "GB", "TB"]
    size = float(size_bytes)

    for unit in units:
        if size < 1024 or unit == units[-1]:
            if unit == "bytes":
                byte_count = int(size)
                label = "byte" if byte_count == 1 else "bytes"
                return f"{byte_count} {label}"

            return f"{size:.1f} {unit}"

        size /= 1024

    return f"{size_bytes} bytes"


@dataclass(frozen=True)
class FileSearchResult:
    name: str
    path: str
    extension: str
    size_bytes: int
    size_human: str
    modified_at: str


@dataclass(frozen=True)
class FilePreviewResult:
    name: str
    path: str
    extension: str
    size_bytes: int
    size_human: str
    modified_at: str
    preview_text: str
    truncated: bool
    max_characters: int


@dataclass(frozen=True)
class FileOperationResult:
    action: str
    source_path: str | None
    destination_path: str | None
    backup_path: str | None
    success: bool
    message: str


@dataclass(frozen=True)
class FolderOrganizationResult:
    source_folder: str
    files_moved: int
    folders_created: list[str]
    actions: list[FileOperationResult]
    success: bool
    message: str


class FileManager:
    """
    Handles safe file-management operations for Inside Buddy.
    """

    def __init__(
        self,
        backup_root: str | Path = "storage/backups",
        log_path: str | Path = "storage/file_actions.log",
    ) -> None:
        self.safety = FileSafety(backup_root=backup_root)
        self.log_path = Path(log_path).expanduser()

    def search_files(
        self,
        folder_path: str,
        query: str = "",
        extension: str | None = None,
        recursive: bool = True,
    ) -> list[FileSearchResult]:
        folder = Path(folder_path).expanduser().resolve()

        if not folder.exists():
            raise FileNotFoundError(f"Folder does not exist: {folder}")

        if not folder.is_dir():
            raise NotADirectoryError(f"Path is not a folder: {folder}")

        normalized_query = query.lower().strip()
        normalized_extension = self._normalize_extension(extension)

        search_pattern = "**/*" if recursive else "*"
        results: list[FileSearchResult] = []

        for item in folder.glob(search_pattern):
            if not item.is_file():
                continue

            if normalized_query and normalized_query not in item.name.lower():
                continue

            if normalized_extension and item.suffix.lower() != normalized_extension:
                continue

            results.append(self._build_file_result(item))

        return sorted(results, key=lambda result: result.name.lower())

    def preview_file(
        self,
        file_path: str,
        max_characters: int = 1000,
    ) -> FilePreviewResult:
        file = self.safety.ensure_file_exists(file_path)

        if max_characters <= 0:
            raise ValueError("max_characters must be greater than 0.")

        extension = file.suffix.lower()

        if extension not in TEXT_PREVIEW_EXTENSIONS:
            supported = ", ".join(sorted(TEXT_PREVIEW_EXTENSIONS))
            raise ValueError(
                f"Unsupported preview file type: {extension or 'no extension'}. "
                f"Supported types: {supported}"
            )

        with file.open("r", encoding="utf-8", errors="replace") as opened_file:
            preview_text = opened_file.read(max_characters + 1)

        truncated = len(preview_text) > max_characters
        preview_text = preview_text[:max_characters]

        file_stat = file.stat()

        return FilePreviewResult(
            name=file.name,
            path=str(file),
            extension=extension,
            size_bytes=file_stat.st_size,
            size_human=format_file_size(file_stat.st_size),
            modified_at=self._format_modified_time(file_stat.st_mtime),
            preview_text=preview_text,
            truncated=truncated,
            max_characters=max_characters,
        )

    def rename_file(
        self,
        file_path: str,
        new_name: str,
        create_backup: bool = True,
    ) -> FileOperationResult:
        source = self.safety.ensure_file_exists(file_path)
        cleaned_name = self._validate_file_name(new_name)

        destination = source.with_name(cleaned_name)
        self.safety.ensure_destination_available(destination, overwrite=False)

        backup_path = None

        if create_backup:
            backup_path = self.safety.create_backup(source, "rename_file")

        source.rename(destination)

        result = FileOperationResult(
            action="rename_file",
            source_path=str(source),
            destination_path=str(destination),
            backup_path=str(backup_path) if backup_path else None,
            success=True,
            message=f"Renamed file to {destination.name}.",
        )

        self._log_operation(result)
        return result

    def copy_file(
        self,
        source_path: str,
        destination_folder: str,
        new_name: str | None = None,
        overwrite: bool = False,
        backup_existing_destination: bool = True,
    ) -> FileOperationResult:
        source = self.safety.ensure_file_exists(source_path)
        destination_folder_path = self.safety.ensure_folder_exists(destination_folder)

        final_name = self._validate_file_name(new_name) if new_name else source.name
        destination = destination_folder_path / final_name

        if source.resolve() == destination.resolve():
            raise ValueError("Source and destination cannot be the same file.")

        self.safety.ensure_destination_available(destination, overwrite=overwrite)

        backup_path = None

        if destination.exists() and overwrite and backup_existing_destination:
            backup_path = self.safety.create_backup(destination, "copy_overwrite")

        shutil.copy2(source, destination)

        result = FileOperationResult(
            action="copy_file",
            source_path=str(source),
            destination_path=str(destination.resolve()),
            backup_path=str(backup_path) if backup_path else None,
            success=True,
            message=f"Copied file to {destination.resolve()}.",
        )

        self._log_operation(result)
        return result

    def move_file(
        self,
        source_path: str,
        destination_folder: str,
        new_name: str | None = None,
        create_backup: bool = True,
    ) -> FileOperationResult:
        source = self.safety.ensure_file_exists(source_path)
        destination_folder_path = self.safety.ensure_folder_exists(destination_folder)

        final_name = self._validate_file_name(new_name) if new_name else source.name
        destination = destination_folder_path / final_name

        if source.resolve() == destination.resolve():
            raise ValueError("Source and destination cannot be the same file.")

        self.safety.ensure_destination_available(destination, overwrite=False)

        backup_path = None

        if create_backup:
            backup_path = self.safety.create_backup(source, "move_file")

        shutil.move(str(source), str(destination))

        result = FileOperationResult(
            action="move_file",
            source_path=str(source),
            destination_path=str(destination.resolve()),
            backup_path=str(backup_path) if backup_path else None,
            success=True,
            message=f"Moved file to {destination.resolve()}.",
        )

        self._log_operation(result)
        return result

    def create_folder(
        self,
        folder_path: str,
        exist_ok: bool = True,
    ) -> FileOperationResult:
        folder = self.safety.validate_non_empty_path(folder_path)

        if folder.exists() and not folder.is_dir():
            raise NotADirectoryError(f"Path exists but is not a folder: {folder}")

        folder.mkdir(parents=True, exist_ok=exist_ok)

        result = FileOperationResult(
            action="create_folder",
            source_path=None,
            destination_path=str(folder),
            backup_path=None,
            success=True,
            message=f"Folder ready: {folder}.",
        )

        self._log_operation(result)
        return result

    def organize_folder_by_type(
        self,
        folder_path: str,
        create_backup: bool = True,
        dry_run: bool = False,
    ) -> FolderOrganizationResult:
        folder = self.safety.ensure_folder_exists(folder_path)

        actions: list[FileOperationResult] = []
        folders_created: list[str] = []

        for item in sorted(folder.iterdir(), key=lambda path: path.name.lower()):
            if not item.is_file():
                continue

            if item.name.startswith("."):
                continue

            category = FileSafety.categorize_extension(item.suffix)
            category_folder = folder / category
            destination = self.safety.generate_unique_path(category_folder / item.name)

            if dry_run:
                actions.append(
                    FileOperationResult(
                        action="organize_file",
                        source_path=str(item),
                        destination_path=str(destination),
                        backup_path=None,
                        success=True,
                        message="Dry run: file would be moved.",
                    )
                )
                continue

            if not category_folder.exists():
                category_folder.mkdir(parents=True, exist_ok=True)
                folders_created.append(str(category_folder.resolve()))

            backup_path = None

            if create_backup:
                backup_path = self.safety.create_backup(item, "organize_folder")

            shutil.move(str(item), str(destination))

            operation = FileOperationResult(
                action="organize_file",
                source_path=str(item),
                destination_path=str(destination.resolve()),
                backup_path=str(backup_path) if backup_path else None,
                success=True,
                message=f"Moved {item.name} to {category}.",
            )

            actions.append(operation)
            self._log_operation(operation)

        result = FolderOrganizationResult(
            source_folder=str(folder),
            files_moved=len(actions),
            folders_created=folders_created,
            actions=actions,
            success=True,
            message=f"Organized {len(actions)} file(s).",
        )

        log_file_action(
            action="organize_folder_by_type",
            details={
                "source_folder": result.source_folder,
                "files_moved": result.files_moved,
                "folders_created": result.folders_created,
                "dry_run": dry_run,
            },
            log_path=self.log_path,
        )

        return result

    def move_file_to_trash(
        self,
        file_path: str,
        create_backup: bool = True,
    ) -> FileOperationResult:
        if send2trash is None:
            raise RuntimeError(
                "Send2Trash is not installed. Run: python -m pip install Send2Trash"
            )

        source = self.safety.ensure_file_exists(file_path)

        backup_path = None

        if create_backup:
            backup_path = self.safety.create_backup(source, "trash_file")

        send2trash(str(source))

        result = FileOperationResult(
            action="trash_file",
            source_path=str(source),
            destination_path="Trash",
            backup_path=str(backup_path) if backup_path else None,
            success=True,
            message=f"Moved file to Trash: {source.name}.",
        )

        self._log_operation(result)
        return result

    def _normalize_extension(self, extension: str | None) -> str | None:
        if extension is None:
            return None

        cleaned_extension = extension.strip().lower()

        if not cleaned_extension:
            return None

        if not cleaned_extension.startswith("."):
            cleaned_extension = f".{cleaned_extension}"

        return cleaned_extension

    def _build_file_result(self, file_path: Path) -> FileSearchResult:
        file_stat = file_path.stat()

        return FileSearchResult(
            name=file_path.name,
            path=str(file_path),
            extension=file_path.suffix.lower(),
            size_bytes=file_stat.st_size,
            size_human=format_file_size(file_stat.st_size),
            modified_at=self._format_modified_time(file_stat.st_mtime),
        )

    def _validate_file_name(self, file_name: str | None) -> str:
        if file_name is None:
            raise ValueError("File name cannot be empty.")

        cleaned_name = file_name.strip()

        if not cleaned_name:
            raise ValueError("File name cannot be empty.")

        if "/" in cleaned_name or "\\" in cleaned_name:
            raise ValueError("File name must not include folder separators.")

        return cleaned_name

    def _format_modified_time(self, timestamp: float) -> str:
        return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S")

    def _log_operation(self, result: FileOperationResult) -> None:
        log_file_action(
            action=result.action,
            details={
                "source_path": result.source_path,
                "destination_path": result.destination_path,
                "backup_path": result.backup_path,
                "success": result.success,
                "message": result.message,
            },
            log_path=self.log_path,
        )