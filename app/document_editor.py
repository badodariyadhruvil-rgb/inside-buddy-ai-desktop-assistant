"""
Document editing utilities for Inside Buddy.

Phase 5 goal:
- Edit existing Word documents.
- Edit existing Excel workbooks.
- Edit existing PowerPoint presentations.
- Perform safe PDF operations such as merge and split.

Safety rule:
Before modifying an existing file, this module creates a backup copy.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterable, Sequence

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from pypdf import PdfReader, PdfWriter


SUPPORTED_EDIT_EXTENSIONS = {".docx", ".xlsx", ".pptx", ".pdf"}


@dataclass(frozen=True)
class EditResult:
    """
    Represents the result of a document editing operation.
    """

    success: bool
    original_path: Path | None
    output_path: Path
    backup_path: Path | None
    message: str


def _validate_existing_file(file_path: str | Path) -> Path:
    """
    Validate that the given path exists and is a file.
    """

    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {path}")

    return path


def _validate_supported_extension(path: Path) -> None:
    """
    Validate that the file extension is supported by Phase 5 editing.
    """

    if path.suffix.lower() not in SUPPORTED_EDIT_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type: {path.suffix}. "
            f"Supported types are: {', '.join(sorted(SUPPORTED_EDIT_EXTENSIONS))}"
        )


def _create_backup(file_path: Path, backup_dir: str | Path | None = None) -> Path:
    """
    Create a timestamped backup copy of a file.
    """

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    if backup_dir is None:
        destination_folder = file_path.parent
    else:
        destination_folder = Path(backup_dir).expanduser().resolve()
        destination_folder.mkdir(parents=True, exist_ok=True)

    backup_name = f"{file_path.stem}.backup_{timestamp}{file_path.suffix}"
    backup_path = destination_folder / backup_name

    shutil.copy2(file_path, backup_path)
    return backup_path


def append_text_to_docx(
    file_path: str | Path,
    text: str,
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Append text to the end of a Word document.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".docx":
        raise ValueError("append_text_to_docx only supports .docx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    document = Document(source_path)
    document.add_paragraph(text)
    document.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=f"Text appended to Word document: {final_output_path}",
    )


def replace_text_in_docx(
    file_path: str | Path,
    old_text: str,
    new_text: str,
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Replace text inside a Word document.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".docx":
        raise ValueError("replace_text_in_docx only supports .docx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    document = Document(source_path)
    replacement_count = 0

    for paragraph in document.paragraphs:
        for run in paragraph.runs:
            if old_text in run.text:
                run.text = run.text.replace(old_text, new_text)
                replacement_count += 1

    document.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=(
            f"Replaced {replacement_count} occurrence(s) in Word document: "
            f"{final_output_path}"
        ),
    )


def remove_docx_paragraphs_containing(
    file_path: str | Path,
    search_text: str,
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Remove paragraphs from a Word document if they contain specific text.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".docx":
        raise ValueError("remove_docx_paragraphs_containing only supports .docx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    document = Document(source_path)
    removed_count = 0

    for paragraph in list(document.paragraphs):
        if search_text in paragraph.text:
            paragraph_element = paragraph._element
            paragraph_element.getparent().remove(paragraph_element)
            removed_count += 1

    document.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=(
            f"Removed {removed_count} paragraph(s) from Word document: "
            f"{final_output_path}"
        ),
    )


def update_excel_cell(
    file_path: str | Path,
    sheet_name: str,
    cell: str,
    value: str | int | float | bool,
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Update one cell in an Excel workbook.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".xlsx":
        raise ValueError("update_excel_cell only supports .xlsx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    workbook = load_workbook(source_path)

    if sheet_name not in workbook.sheetnames:
        raise ValueError(
            f"Sheet '{sheet_name}' not found. Available sheets: {workbook.sheetnames}"
        )

    worksheet = workbook[sheet_name]
    worksheet[cell] = value
    workbook.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=f"Updated cell {cell} in sheet '{sheet_name}': {final_output_path}",
    )


def append_excel_row(
    file_path: str | Path,
    sheet_name: str,
    row_values: Sequence[str | int | float | bool],
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Append a new row to an Excel worksheet.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".xlsx":
        raise ValueError("append_excel_row only supports .xlsx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    workbook = load_workbook(source_path)

    if sheet_name not in workbook.sheetnames:
        raise ValueError(
            f"Sheet '{sheet_name}' not found. Available sheets: {workbook.sheetnames}"
        )

    worksheet = workbook[sheet_name]
    worksheet.append(list(row_values))
    workbook.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=f"Appended row to sheet '{sheet_name}': {final_output_path}",
    )


def add_slide_to_pptx(
    file_path: str | Path,
    title: str,
    content: str,
    output_path: str | Path | None = None,
    create_backup: bool = True,
) -> EditResult:
    """
    Add a title and content slide to a PowerPoint presentation.
    """

    source_path = _validate_existing_file(file_path)
    _validate_supported_extension(source_path)

    if source_path.suffix.lower() != ".pptx":
        raise ValueError("add_slide_to_pptx only supports .pptx files.")

    final_output_path = Path(output_path).expanduser().resolve() if output_path else source_path

    backup_path = None
    if create_backup and final_output_path == source_path:
        backup_path = _create_backup(source_path)

    presentation = Presentation(source_path)

    title_and_content_layout = presentation.slide_layouts[1]
    slide = presentation.slides.add_slide(title_and_content_layout)

    slide.shapes.title.text = title

    content_placeholder = slide.placeholders[1]
    content_placeholder.text = content

    presentation.save(final_output_path)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=backup_path,
        message=f"Added slide to PowerPoint presentation: {final_output_path}",
    )


def merge_pdfs(
    input_paths: Iterable[str | Path],
    output_path: str | Path,
) -> EditResult:
    """
    Merge multiple PDFs into one PDF.
    """

    resolved_input_paths = [_validate_existing_file(path) for path in input_paths]

    if not resolved_input_paths:
        raise ValueError("At least one input PDF is required.")

    for path in resolved_input_paths:
        if path.suffix.lower() != ".pdf":
            raise ValueError(f"Only PDF files can be merged. Invalid file: {path}")

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()

    for path in resolved_input_paths:
        writer.append(str(path))

    with final_output_path.open("wb") as output_file:
        writer.write(output_file)

    return EditResult(
        success=True,
        original_path=None,
        output_path=final_output_path,
        backup_path=None,
        message=f"Merged {len(resolved_input_paths)} PDF file(s): {final_output_path}",
    )


def split_pdf_pages(
    file_path: str | Path,
    output_path: str | Path,
    start_page: int,
    end_page: int,
) -> EditResult:
    """
    Extract a page range from a PDF and save it as a new PDF.

    Page numbers are 1-based for the user.
    """

    source_path = _validate_existing_file(file_path)

    if source_path.suffix.lower() != ".pdf":
        raise ValueError("split_pdf_pages only supports .pdf files.")

    if start_page < 1:
        raise ValueError("start_page must be 1 or greater.")

    if end_page < start_page:
        raise ValueError("end_page must be greater than or equal to start_page.")

    reader = PdfReader(str(source_path))
    total_pages = len(reader.pages)

    if end_page > total_pages:
        raise ValueError(
            f"PDF has only {total_pages} page(s). Cannot extract page {end_page}."
        )

    final_output_path = Path(output_path).expanduser().resolve()
    final_output_path.parent.mkdir(parents=True, exist_ok=True)

    writer = PdfWriter()

    for page_index in range(start_page - 1, end_page):
        writer.add_page(reader.pages[page_index])

    with final_output_path.open("wb") as output_file:
        writer.write(output_file)

    return EditResult(
        success=True,
        original_path=source_path,
        output_path=final_output_path,
        backup_path=None,
        message=(
            f"Extracted pages {start_page}-{end_page} from PDF: "
            f"{final_output_path}"
        ),
    )
