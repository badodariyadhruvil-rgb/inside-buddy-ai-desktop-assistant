from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import html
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
    Creates documents for Inside Buddy.

    Supported in Phase 4:
    - .txt
    - .md
    - .docx
    - .xlsx
    - .pptx
    - .pdf
    - simple template-based text/markdown/pdf creation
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
        if not isinstance(content, str):
            raise DocumentCreationError("Text document content must be a string.")

        output_path = self._resolve_output_path(file_name, ".txt", output_dir)
        return self._write_text_file(output_path, content, "text", overwrite)

    def create_markdown_document(
        self,
        title: str,
        sections: dict[str, str] | None = None,
        content: str | None = None,
        file_name: str | None = None,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        clean_title = self._validate_non_empty_text(title, "Markdown title")

        if sections is not None and not isinstance(sections, dict):
            raise DocumentCreationError("Markdown sections must be a dictionary.")

        markdown_content = self._build_markdown_content(clean_title, content, sections)
        final_file_name = file_name or self._slugify_title(clean_title)

        output_path = self._resolve_output_path(final_file_name, ".md", output_dir)

        return self._write_text_file(
            output_path=output_path,
            content=markdown_content,
            document_type="markdown",
            overwrite=overwrite,
        )

    def create_word_document(
        self,
        title: str,
        paragraphs: list[str] | None = None,
        sections: dict[str, str] | None = None,
        tables: list[dict[str, Any]] | None = None,
        file_name: str | None = None,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        try:
            from docx import Document
        except ImportError as exc:
            raise DocumentCreationError(
                "python-docx is required to create Word documents. "
                "Install it with: pip install python-docx"
            ) from exc

        clean_title = self._validate_non_empty_text(title, "Word document title")
        final_file_name = file_name or self._slugify_title(clean_title)

        output_path = self._resolve_output_path(final_file_name, ".docx", output_dir)
        self._ensure_can_write(output_path, overwrite)

        document = Document()
        document.add_heading(clean_title, level=0)

        for paragraph in paragraphs or []:
            document.add_paragraph(str(paragraph))

        for section_title, section_body in (sections or {}).items():
            document.add_heading(str(section_title), level=1)
            document.add_paragraph(str(section_body))

        for table_data in tables or []:
            self._add_word_table(document, table_data)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        document.save(output_path)

        return self._build_result(
            output_path=output_path,
            document_type="word",
            message="Word document created successfully.",
        )

    def create_excel_workbook(
        self,
        file_name: str,
        sheets: dict[str, list[list[Any]]],
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font
        except ImportError as exc:
            raise DocumentCreationError(
                "openpyxl is required to create Excel workbooks. "
                "Install it with: pip install openpyxl"
            ) from exc

        if not isinstance(sheets, dict) or not sheets:
            raise DocumentCreationError("Excel workbook requires at least one sheet.")

        output_path = self._resolve_output_path(file_name, ".xlsx", output_dir)
        self._ensure_can_write(output_path, overwrite)

        workbook = Workbook()
        default_sheet = workbook.active
        workbook.remove(default_sheet)

        for sheet_name, rows in sheets.items():
            if not isinstance(rows, list):
                raise DocumentCreationError("Each Excel sheet must contain a list of rows.")

            worksheet = workbook.create_sheet(title=self._safe_excel_sheet_name(sheet_name))

            for row in rows:
                if not isinstance(row, list):
                    raise DocumentCreationError("Each Excel row must be a list.")
                worksheet.append(row)

            if rows:
                for cell in worksheet[1]:
                    cell.font = Font(bold=True)

                worksheet.freeze_panes = "A2"
                worksheet.auto_filter.ref = worksheet.dimensions
                self._autosize_excel_columns(worksheet)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        workbook.save(output_path)

        return self._build_result(
            output_path=output_path,
            document_type="excel",
            message="Excel workbook created successfully.",
        )

    def create_powerpoint_presentation(
        self,
        title: str,
        slides: list[dict[str, Any]],
        subtitle: str | None = None,
        file_name: str | None = None,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        try:
            from pptx import Presentation
        except ImportError as exc:
            raise DocumentCreationError(
                "python-pptx is required to create PowerPoint files. "
                "Install it with: pip install python-pptx"
            ) from exc

        clean_title = self._validate_non_empty_text(title, "PowerPoint title")

        if not isinstance(slides, list):
            raise DocumentCreationError("PowerPoint slides must be a list.")

        final_file_name = file_name or self._slugify_title(clean_title)
        output_path = self._resolve_output_path(final_file_name, ".pptx", output_dir)
        self._ensure_can_write(output_path, overwrite)

        presentation = Presentation()

        title_slide_layout = presentation.slide_layouts[0]
        title_slide = presentation.slides.add_slide(title_slide_layout)
        title_slide.shapes.title.text = clean_title

        if subtitle and len(title_slide.placeholders) > 1:
            title_slide.placeholders[1].text = subtitle

        content_slide_layout = presentation.slide_layouts[1]

        for slide_data in slides:
            self._add_powerpoint_content_slide(
                presentation=presentation,
                layout=content_slide_layout,
                slide_data=slide_data,
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        presentation.save(output_path)

        return self._build_result(
            output_path=output_path,
            document_type="powerpoint",
            message="PowerPoint presentation created successfully.",
        )

    def create_pdf_document(
        self,
        title: str,
        paragraphs: list[str] | None = None,
        sections: dict[str, str] | None = None,
        tables: list[dict[str, Any]] | None = None,
        file_name: str | None = None,
        output_dir: str | Path | None = None,
        overwrite: bool = False,
    ) -> DocumentCreationResult:
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import (
                Paragraph,
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
            )
        except ImportError as exc:
            raise DocumentCreationError(
                "reportlab is required to create PDFs. "
                "Install it with: pip install reportlab"
            ) from exc

        clean_title = self._validate_non_empty_text(title, "PDF title")
        final_file_name = file_name or self._slugify_title(clean_title)

        output_path = self._resolve_output_path(final_file_name, ".pdf", output_dir)
        self._ensure_can_write(output_path, overwrite)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        styles = getSampleStyleSheet()

        story: list[Any] = [
            Paragraph(html.escape(clean_title), styles["Title"]),
            Spacer(1, 12),
        ]

        for paragraph in paragraphs or []:
            story.append(Paragraph(html.escape(str(paragraph)), styles["BodyText"]))
            story.append(Spacer(1, 8))

        for section_title, section_body in (sections or {}).items():
            story.append(Paragraph(html.escape(str(section_title)), styles["Heading2"]))
            story.append(Paragraph(html.escape(str(section_body)), styles["BodyText"]))
            story.append(Spacer(1, 8))

        for table_data in tables or []:
            normalized_table = self._normalize_table_data(table_data)

            if normalized_table["title"]:
                story.append(
                    Paragraph(html.escape(normalized_table["title"]), styles["Heading3"])
                )

            table_rows = []

            if normalized_table["headers"]:
                table_rows.append([str(value) for value in normalized_table["headers"]])

            table_rows.extend(
                [[str(value) for value in row] for row in normalized_table["rows"]]
            )

            if table_rows:
                pdf_table = Table(table_rows)
                pdf_table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ]
                    )
                )

                story.append(pdf_table)
                story.append(Spacer(1, 12))

        document = SimpleDocTemplate(str(output_path), pagesize=A4)
        document.build(story)

        return self._build_result(
            output_path=output_path,
            document_type="pdf",
            message="PDF document created successfully.",
        )

    def create_from_template(
        self,
        template_content: str,
        values: dict[str, Any],
        file_name: str,
        output_format: str = "markdown",
        output_dir: str | Path | None = None,
        overwrite: bool = False,
        strict: bool = True,
    ) -> DocumentCreationResult:
        rendered_content = self.render_template(
            template_content=template_content,
            values=values,
            strict=strict,
        )

        normalized_format = output_format.strip().lower()

        if normalized_format in {"txt", "text"}:
            return self.create_text_document(
                file_name=file_name,
                content=rendered_content,
                output_dir=output_dir,
                overwrite=overwrite,
            )

        if normalized_format in {"md", "markdown"}:
            output_path = self._resolve_output_path(file_name, ".md", output_dir)
            return self._write_text_file(
                output_path=output_path,
                content=rendered_content,
                document_type="template-markdown",
                overwrite=overwrite,
            )

        if normalized_format == "pdf":
            title = str(
                values.get("title") or Path(file_name).stem.replace("-", " ").title()
            )

            return self.create_pdf_document(
                title=title,
                paragraphs=[rendered_content],
                file_name=file_name,
                output_dir=output_dir,
                overwrite=overwrite,
            )

        raise DocumentCreationError(
            "Template output_format must be one of: text, txt, markdown, md, pdf."
        )

    def render_template(
        self,
        template_content: str,
        values: dict[str, Any],
        strict: bool = True,
    ) -> str:
        if not isinstance(template_content, str):
            raise DocumentCreationError("Template content must be a string.")

        if not isinstance(values, dict):
            raise DocumentCreationError("Template values must be a dictionary.")

        placeholders = set(
            re.findall(r"{{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*}}", template_content)
        )

        missing_placeholders = sorted(placeholders - set(values.keys()))

        if strict and missing_placeholders:
            missing = ", ".join(missing_placeholders)
            raise DocumentCreationError(f"Missing template values for: {missing}")

        def replace_placeholder(match: re.Match[str]) -> str:
            key = match.group(1)
            return str(values.get(key, match.group(0)))

        return re.sub(
            r"{{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*}}",
            replace_placeholder,
            template_content,
        )

    def _write_text_file(
        self,
        output_path: Path,
        content: str,
        document_type: str,
        overwrite: bool,
    ) -> DocumentCreationResult:
        self._ensure_can_write(output_path, overwrite)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")

        return self._build_result(
            output_path=output_path,
            document_type=document_type,
            message=f"{document_type.capitalize()} document created successfully.",
        )

    def _ensure_can_write(self, output_path: Path, overwrite: bool) -> None:
        if output_path.exists() and not overwrite:
            raise DocumentCreationError(
                f"File already exists and overwrite is disabled: {output_path}"
            )

    def _build_result(
        self,
        output_path: Path,
        document_type: str,
        message: str,
    ) -> DocumentCreationResult:
        return DocumentCreationResult(
            success=True,
            output_path=output_path,
            document_type=document_type,
            bytes_written=output_path.stat().st_size,
            message=message,
        )

    def _resolve_output_path(
        self,
        file_name: str,
        extension: str,
        output_dir: str | Path | None,
    ) -> Path:
        safe_file_name = self._sanitize_file_name(file_name)
        safe_file_name = self._ensure_extension(safe_file_name, extension)

        final_output_dir = (
            Path(output_dir).expanduser() if output_dir else self.base_output_dir
        )

        return final_output_dir / safe_file_name

    def _sanitize_file_name(self, file_name: str) -> str:
        clean_file_name = self._validate_non_empty_text(file_name, "File name")

        clean_file_name = clean_file_name.replace("..", "_")
        clean_file_name = re.sub(r'[<>:"/\\|?*\x00-\x1F]', "_", clean_file_name)
        clean_file_name = re.sub(r"\s+", " ", clean_file_name)

        return clean_file_name

    def _ensure_extension(self, file_name: str, extension: str) -> str:
        if not extension.startswith("."):
            extension = f".{extension}"

        if Path(file_name).suffix.lower() != extension:
            return f"{file_name}{extension}"

        return file_name

    def _slugify_title(self, title: str) -> str:
        slug = title.lower()
        slug = re.sub(r"[^a-z0-9]+", "-", slug)
        slug = slug.strip("-")

        return slug or "document"

    def _validate_non_empty_text(self, value: str, field_name: str) -> str:
        if not isinstance(value, str):
            raise DocumentCreationError(f"{field_name} must be a string.")

        clean_value = value.strip()

        if not clean_value:
            raise DocumentCreationError(f"{field_name} cannot be empty.")

        return clean_value

    def _build_markdown_content(
        self,
        title: str,
        content: str | None,
        sections: dict[str, str] | None,
    ) -> str:
        lines: list[str] = [f"# {title}", ""]

        if content:
            lines.append(content.strip())
            lines.append("")

        if sections:
            for section_title, section_body in sections.items():
                lines.append(f"## {str(section_title).strip()}")
                lines.append("")
                lines.append(str(section_body).strip())
                lines.append("")

        return "\n".join(lines).strip() + "\n"

    def _normalize_table_data(self, table_data: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(table_data, dict):
            raise DocumentCreationError("Table data must be a dictionary.")

        title = str(table_data.get("title", "")).strip()
        headers = table_data.get("headers", [])
        rows = table_data.get("rows", [])

        if not isinstance(headers, list):
            raise DocumentCreationError("Table headers must be a list.")

        if not isinstance(rows, list):
            raise DocumentCreationError("Table rows must be a list.")

        for row in rows:
            if not isinstance(row, list):
                raise DocumentCreationError("Each table row must be a list.")

        return {
            "title": title,
            "headers": headers,
            "rows": rows,
        }

    def _add_word_table(self, document: Any, table_data: dict[str, Any]) -> None:
        normalized_table = self._normalize_table_data(table_data)

        headers = normalized_table["headers"]
        rows = normalized_table["rows"]

        if normalized_table["title"]:
            document.add_heading(normalized_table["title"], level=2)

        column_count = len(headers) if headers else max(
            (len(row) for row in rows),
            default=0,
        )

        if column_count == 0:
            return

        table = document.add_table(rows=1 if headers else 0, cols=column_count)
        table.style = "Table Grid"

        if headers:
            for index, header in enumerate(headers):
                table.rows[0].cells[index].text = str(header)

        for row in rows:
            row_cells = table.add_row().cells

            for index, value in enumerate(row[:column_count]):
                row_cells[index].text = str(value)

    def _add_powerpoint_content_slide(
        self,
        presentation: Any,
        layout: Any,
        slide_data: dict[str, Any],
    ) -> None:
        if not isinstance(slide_data, dict):
            raise DocumentCreationError("Each PowerPoint slide must be a dictionary.")

        slide_title = str(slide_data.get("title", "Untitled Slide")).strip()

        if not slide_title:
            slide_title = "Untitled Slide"

        bullets = slide_data.get("bullets", [])
        content = slide_data.get("content")

        if bullets is not None and not isinstance(bullets, list):
            raise DocumentCreationError("PowerPoint slide bullets must be a list.")

        slide = presentation.slides.add_slide(layout)
        slide.shapes.title.text = slide_title

        body_placeholder = slide.placeholders[1]
        text_frame = body_placeholder.text_frame
        text_frame.clear()

        if content:
            text_frame.text = str(content)

        for bullet in bullets or []:
            paragraph = text_frame.add_paragraph()
            paragraph.text = str(bullet)
            paragraph.level = 0

    def _safe_excel_sheet_name(self, sheet_name: str) -> str:
        clean_name = self._validate_non_empty_text(str(sheet_name), "Excel sheet name")
        clean_name = re.sub(r"[\\/*?:\[\]]", "_", clean_name)

        return clean_name[:31]

    def _autosize_excel_columns(self, worksheet: Any) -> None:
        for column_cells in worksheet.columns:
            max_length = 0
            column_letter = column_cells[0].column_letter

            for cell in column_cells:
                value = "" if cell.value is None else str(cell.value)
                max_length = max(max_length, len(value))

            worksheet.column_dimensions[column_letter].width = min(max_length + 2, 50)