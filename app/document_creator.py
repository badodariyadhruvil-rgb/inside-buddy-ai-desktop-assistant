from dataclasses import dataclass
from pathlib import Path
import re


class DocumentCreationError(Exception):
    """Raised when a document cannot be created safely."""


@dataclass(frozen=True)
class DocumentCreationResult:
    """Stores the result of a document creation operation."""

    success: bool
    output_path: Path
    document_type: str
    bytes_written: int
    message: str


class DocumentCreator:
    """
    Creates simple documents for Inside Buddy.

    Phase 4.1 supports:
    - Text documents (.txt)
    - Markdown documents (.md)
    """

    def __init__(self, base_output_dir: str | Path = "generated_documents") -> None:
        self.base_output_dir = Path(base_output_dir).expanduser()

    def create_text_document(
        self,
        file_name: str,
        content: str,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        """
        Create a plain text document.

        Args:
            file_name: Name of the file to create.
            content: Text content to write inside the file.
            output_dir: Optional custom output folder.
            overwrite: If False, existing files are protected.

        Returns:
            DocumentCreationResult with creation details.
        """

        if not isinstance(content, str):
            raise DocumentCreationError("Text document content must be a string.")

        output_path = self._resolve_output_path(
            file_name=file_name,
            extension=".txt",
            output_dir=output_dir,
        )

        return self._write_text_file(
            output_path=output_path,
            content=content,
            document_type="text",
            overwrite=overwrite,
        )

    def create_markdown_document(
        self,
        title: str,
        sections: dict[str, str] | None = None,
        content: str | None = None,
        file_name: str | None = None,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        """
        Create a Markdown document.

        Args:
            title: Main document title.
            sections: Optional section heading and body mapping.
            content: Optional introduction or free text content.
            file_name: Optional file name. If missing, title is used.
            output_dir: Optional custom output folder.
            overwrite: If False, existing files are protected.

        Returns:
            DocumentCreationResult with creation details.
        """

        clean_title = title.strip()

        if not clean_title:
            raise DocumentCreationError("Markdown document title cannot be empty.")

        if sections is not None and not isinstance(sections, dict):
            raise DocumentCreationError("Markdown sections must be a dictionary.")

        markdown_content = self._build_markdown_content(
            title=clean_title,
            content=content,
            sections=sections,
        )

        final_file_name = file_name or self._slugify_title(clean_title)

        output_path = self._resolve_output_path(
            file_name=final_file_name,
            extension=".md",
            output_dir=output_dir,
        )

        return self._write_text_file(
            output_path=output_path,
            content=markdown_content,
            document_type="markdown",
            overwrite=overwrite,
        )

    def _write_text_file(
        self,
        output_path: Path,
        content: str,
        document_type: str,
        overwrite: bool,
    ) -> DocumentCreationResult:
        """
        Write text-based content to a file safely.
        """

        if output_path.exists() and not overwrite:
            raise DocumentCreationError(
                f"File already exists and overwrite is disabled: {output_path}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")

        bytes_written = output_path.stat().st_size

        return DocumentCreationResult(
            success=True,
            output_path=output_path,
            document_type=document_type,
            bytes_written=bytes_written,
            message=f"{document_type.capitalize()} document created successfully.",
        )

    def _resolve_output_path(
        self,
        file_name: str,
        extension: str,
        output_dir: str | Path | None,
    ) -> Path:
        """
        Build the final safe output path.
        """

        safe_file_name = self._sanitize_file_name(file_name)
        safe_file_name = self._ensure_extension(safe_file_name, extension)

        final_output_dir = Path(output_dir).expanduser() if output_dir else self.base_output_dir

        return final_output_dir / safe_file_name

    def _sanitize_file_name(self, file_name: str) -> str:
        """
        Remove unsafe characters from a file name.
        """

        clean_file_name = file_name.strip()

        if not clean_file_name:
            raise DocumentCreationError("File name cannot be empty.")

        clean_file_name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", clean_file_name)
        clean_file_name = re.sub(r"\s+", " ", clean_file_name)

        return clean_file_name

    def _ensure_extension(self, file_name: str, extension: str) -> str:
        """
        Make sure the file name has the correct extension.
        """

        if not extension.startswith("."):
            extension = f".{extension}"

        if Path(file_name).suffix.lower() != extension:
            return f"{file_name}{extension}"

        return file_name

    def _slugify_title(self, title: str) -> str:
        """
        Convert a document title into a simple file name.
        """

        slug = title.lower()
        slug = re.sub(r"[^a-z0-9]+", "-", slug)
        slug = slug.strip("-")

        return slug or "document"

    def _build_markdown_content(
        self,
        title: str,
        content: str | None,
        sections: dict[str, str] | None,
    ) -> str:
        """
        Convert title, content, and sections into Markdown format.
        """

        lines: list[str] = [f"# {title}", ""]

        if content:
            lines.append(content.strip())
            lines.append("")

        if sections:
            for section_title, section_body in sections.items():
                lines.append(f"## {section_title.strip()}")
                lines.append("")
                lines.append(section_body.strip())
                lines.append("")

        return "\n".join(lines).strip() + "\n"