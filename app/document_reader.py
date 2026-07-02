import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from docx import Document
from pptx import Presentation
from pypdf import PdfReader


TEXT_EXTENSIONS = {".txt", ".md", ".yaml", ".yml", ".xml", ".html", ".css"}
CODE_EXTENSIONS = {".py", ".js", ".ts", ".java", ".c", ".cpp", ".h", ".hpp"}
DOCUMENT_EXTENSIONS = {".pdf", ".docx", ".csv", ".xlsx", ".json", ".pptx"}

SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | CODE_EXTENSIONS | DOCUMENT_EXTENSIONS


@dataclass
class LoadedDocument:
    file_path: str
    file_name: str
    file_extension: str
    source_label: str
    content: str


@dataclass
class FailedDocument:
    file_path: str
    error: str


@dataclass
class FolderReadResult:
    loaded_documents: list[LoadedDocument]
    failed_documents: list[FailedDocument]
    total_files_scanned: int
    supported_files_found: int
    unsupported_files_ignored: int


def validate_file_path(file_path: str) -> Path:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    return path


def validate_folder_path(folder_path: str) -> Path:
    path = Path(folder_path)

    if not path.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    if not path.is_dir():
        raise ValueError(f"Path is not a folder: {folder_path}")

    return path


def create_loaded_document(file_path: Path, source_label: str, content: str) -> LoadedDocument:
    return LoadedDocument(
        file_path=str(file_path),
        file_name=file_path.name,
        file_extension=file_path.suffix.lower(),
        source_label=source_label,
        content=content,
    )


def is_supported_file(file_path: Path) -> bool:
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def read_text_like_file(file_path: str, source_label: str = "Full file") -> list[LoadedDocument]:
    path = validate_file_path(file_path)
    content = path.read_text(encoding="utf-8", errors="replace")

    return [create_loaded_document(path, source_label, content)]


def read_json_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    try:
        parsed_json = json.loads(path.read_text(encoding="utf-8", errors="replace"))
        content = json.dumps(parsed_json, indent=2, ensure_ascii=False)
    except json.JSONDecodeError:
        content = path.read_text(encoding="utf-8", errors="replace")

    return [create_loaded_document(path, "Full JSON file", content)]


def read_pdf_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    reader = PdfReader(str(path))
    loaded_pages: list[LoadedDocument] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()

        if page_text:
            loaded_pages.append(create_loaded_document(path, f"Page {page_number}", page_text))

    return loaded_pages


def read_docx_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    document = Document(str(path))
    paragraphs: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    return [create_loaded_document(path, "Full document", "\n".join(paragraphs))]


def read_csv_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    dataframe = pd.read_csv(path)
    content = dataframe.to_string(index=False)

    return [create_loaded_document(path, "Full table", content)]


def read_excel_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    sheets = pd.read_excel(path, sheet_name=None)
    loaded_sheets: list[LoadedDocument] = []

    for sheet_name, dataframe in sheets.items():
        sheet_text = dataframe.to_string(index=False)
        loaded_sheets.append(create_loaded_document(path, f"Sheet: {sheet_name}", sheet_text))

    return loaded_sheets


def read_pptx_file(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)

    presentation = Presentation(str(path))
    loaded_slides: list[LoadedDocument] = []

    for slide_number, slide in enumerate(presentation.slides, start=1):
        slide_text_parts: list[str] = []

        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text = shape.text.strip()

                if text:
                    slide_text_parts.append(text)

        slide_text = "\n".join(slide_text_parts).strip()

        if slide_text:
            loaded_slides.append(create_loaded_document(path, f"Slide {slide_number}", slide_text))

    return loaded_slides


def read_document(file_path: str) -> list[LoadedDocument]:
    path = validate_file_path(file_path)
    file_extension = path.suffix.lower()

    if file_extension in TEXT_EXTENSIONS:
        return read_text_like_file(file_path)

    if file_extension in CODE_EXTENSIONS:
        return read_text_like_file(file_path, source_label="Full code file")

    if file_extension == ".json":
        return read_json_file(file_path)

    if file_extension == ".pdf":
        return read_pdf_file(file_path)

    if file_extension == ".docx":
        return read_docx_file(file_path)

    if file_extension == ".csv":
        return read_csv_file(file_path)

    if file_extension == ".xlsx":
        return read_excel_file(file_path)

    if file_extension == ".pptx":
        return read_pptx_file(file_path)

    raise ValueError(f"Unsupported file type: {file_extension}")


def read_single_file(file_path: str) -> FolderReadResult:
    path = validate_file_path(file_path)

    if not is_supported_file(path):
        return FolderReadResult(
            loaded_documents=[],
            failed_documents=[],
            total_files_scanned=1,
            supported_files_found=0,
            unsupported_files_ignored=1,
        )

    try:
        loaded_documents = read_document(str(path))
        failed_documents: list[FailedDocument] = []
    except Exception as error:
        loaded_documents = []
        failed_documents = [FailedDocument(file_path=str(path), error=str(error))]

    return FolderReadResult(
        loaded_documents=loaded_documents,
        failed_documents=failed_documents,
        total_files_scanned=1,
        supported_files_found=1,
        unsupported_files_ignored=0,
    )


def read_folder(folder_path: str) -> FolderReadResult:
    folder = validate_folder_path(folder_path)

    all_files = [file_path for file_path in folder.rglob("*") if file_path.is_file()]
    supported_files = [file_path for file_path in all_files if is_supported_file(file_path)]

    loaded_documents: list[LoadedDocument] = []
    failed_documents: list[FailedDocument] = []

    for file_path in sorted(supported_files):
        try:
            documents_from_file = read_document(str(file_path))
            loaded_documents.extend(documents_from_file)
        except Exception as error:
            failed_documents.append(FailedDocument(file_path=str(file_path), error=str(error)))

    return FolderReadResult(
        loaded_documents=loaded_documents,
        failed_documents=failed_documents,
        total_files_scanned=len(all_files),
        supported_files_found=len(supported_files),
        unsupported_files_ignored=len(all_files) - len(supported_files),
    )
