from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass(frozen=True)
class FileSearchResult:
    """
    Represents one file found during a file search.

    This class stores safe, useful metadata about a file.
    It does not open, edit, move, or delete the file.
    """

    name: str
    path: str
    extension: str
    size_bytes: int
    modified_at: str


class FileManager:
    """
    Handles safe file-management operations.

    Current milestone:
    - Search files by name.
    - Filter files by extension.
    - Search recursively inside folders.

    Future milestones:
    - Rename files.
    - Move files.
    - Copy files.
    - Delete files safely.
    - Organize folders.
    """

    def search_files(
        self,
        folder_path: str,
        query: str = "",
        extension: str | None = None,
        recursive: bool = True,
    ) -> list[FileSearchResult]:
        """
        Search files inside a folder.

        Args:
            folder_path:
                The folder where we want to search.

            query:
                Text that should appear in the file name.
                Example: "robot" will match "robot_notes.pdf".

            extension:
                Optional file extension filter.
                Example: ".pdf" or "pdf".

            recursive:
                If True, search inside subfolders too.
                If False, search only the selected folder.

        Returns:
            A list of FileSearchResult objects.
        """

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

    def _normalize_extension(self, extension: str | None) -> str | None:
        """
        Normalize file extension input.

        Examples:
            "pdf" becomes ".pdf"
            ".PDF" becomes ".pdf"
            None stays None
        """

        if extension is None:
            return None

        cleaned_extension = extension.strip().lower()

        if not cleaned_extension:
            return None

        if not cleaned_extension.startswith("."):
            cleaned_extension = f".{cleaned_extension}"

        return cleaned_extension

    def _build_file_result(self, file_path: Path) -> FileSearchResult:
        """
        Convert a Path object into a FileSearchResult object.
        """

        file_stat = file_path.stat()

        modified_time = datetime.fromtimestamp(file_stat.st_mtime).strftime(
            "%Y-%m-%d %H:%M:%S"
        )

        return FileSearchResult(
            name=file_path.name,
            path=str(file_path),
            extension=file_path.suffix.lower(),
            size_bytes=file_stat.st_size,
            modified_at=modified_time,
        )