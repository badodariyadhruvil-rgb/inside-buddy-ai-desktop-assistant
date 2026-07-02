from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".csv", ".xlsx"}


@dataclass
class LoadedDocument:
    """
    Represents one readable document section loaded by Inside Buddy.

    One physical file can become one or more LoadedDocument objects.

    Examples:
    - TXT file: one LoadedDocument
    - Markdown file: one LoadedDocument
    - Word file: one LoadedDocument
    - CSV file: one LoadedDocument
    - PDF file: one LoadedDocument per page
    - Excel file: one LoadedDocument per sheet

    Attributes:
        file_path: Full path of the source file.
        file_name: Name of the source file.
        file_extension: File extension such as .pdf or .docx.
        source_label: Human-readable source location such as Page 1 or Sheet: Features.
        content: Extracted text content.
    """
    file_path: str
    file_name: str
    file_extension: str
    source_label: str
    content: str


@dataclass
class FailedDocument:
    """
    Represents one document that Inside Buddy could not read.
    """
    file_path: str
    error: str


@dataclass
class FolderReadResult:
    """
    Represents the full result of scanning a folder.
    """
    loaded_documents: list[LoadedDocument]
    failed_documents: list[FailedDocument]


def validate_file_path(file_path: str) -> Path:
    """
    Validate that the given path exists and points to a real file.
    """
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not path.is_file():
        raise ValueError(f"Path is not a file: {file_path}")

    return path


def validate_folder_path(folder_path: str) -> Path:
    """
    Validate that the given path exists and points to a real folder.
    """
    path = Path(folder_path)

    if not path.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    if not path.is_dir():
        raise ValueError(f"Path is not a folder: {folder_path}")

    return path


def create_loaded_document(
    file_path: Path,
    source_label: str,
    content: str,
) -> LoadedDocument:
    """
    Create a LoadedDocument object with standard metadata.
    """
    return LoadedDocument(
        file_path=str(file_path),
        file_name=file_path.name,
        file_extension=file_path.suffix.lower(),
        source_label=source_label,
        content=content,
    )


def read_text_file(file_path: str) -> list[LoadedDocument]:
    """
    Read a plain text file and return it as one LoadedDocument.
    """
    path = validate_file_path(file_path)
    content = path.read_text(encoding="utf-8")

    return [
        create_loaded_document(
            file_path=path,
            source_label="Full file",
            content=content,
        )
    ]


def read_markdown_file(file_path: str) -> list[LoadedDocument]:
    """
    Read a Markdown file and return it as one LoadedDocument.
    """
    return read_text_file(file_path)


def read_pdf_file(file_path: str) -> list[LoadedDocument]:
    """
    Read a PDF file and return one LoadedDocument per page.
    """
    path = validate_file_path(file_path)

    reader = PdfReader(str(path))
    loaded_pages: list[LoadedDocument] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()

        if page_text:
            loaded_pages.append(
                create_loaded_document(
                    file_path=path,
                    source_label=f"Page {page_number}",
                    content=page_text,
                )
            )

    return loaded_pages


def read_docx_file(file_path: str) -> list[LoadedDocument]:
    """
    Read a Microsoft Word .docx file and return paragraph text as one LoadedDocument.
    """
    path = validate_file_path(file_path)

    document = Document(str(path))
    paragraphs: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    content = "\n".join(paragraphs)

    return [
        create_loaded_document(
            file_path=path,
            source_label="Full document",
            content=content,
        )
    ]


def read_csv_file(file_path: str) -> list[LoadedDocument]:
    """
    Read a CSV file and return it as one LoadedDocument.
    """
    path = validate_file_path(file_path)

    dataframe = pd.read_csv(path)
    content = dataframe.to_string(index=False)

    return [
        create_loaded_document(
            file_path=path,
            source_label="Full table",
            content=content,
        )
    ]


def read_excel_file(file_path: str) -> list[LoadedDocument]:
    """
    Read an Excel file and return one LoadedDocument per sheet.
    """
    path = validate_file_path(file_path)

    sheets = pd.read_excel(path, sheet_name=None)
    loaded_sheets: list[LoadedDocument] = []

    for sheet_name, dataframe in sheets.items():
        sheet_text = dataframe.to_string(index=False)

        loaded_sheets.append(
            create_loaded_document(
                file_path=path,
                source_label=f"Sheet: {sheet_name}",
                content=sheet_text,
            )
        )

    return loaded_sheets


def is_supported_file(file_path: Path) -> bool:
    """
    Check whether a file has a supported extension.
    """
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def find_supported_files(folder_path: str) -> list[Path]:
    """
    Recursively find all supported files inside a folder.
    """
    folder = validate_folder_path(folder_path)

    supported_files = [
        file_path
        for file_path in folder.rglob("*")
        if file_path.is_file() and is_supported_file(file_path)
    ]

    return sorted(supported_files)


def read_document(file_path: str) -> list[LoadedDocument]:
    """
    Read a supported document file based on its extension.

    Returns a list because some files produce multiple source-aware parts:
    - PDF: one item per page
    - Excel: one item per sheet
    """
    path = validate_file_path(file_path)
    file_extension = path.suffix.lower()

    if file_extension == ".txt":
        return read_text_file(file_path)

    if file_extension == ".md":
        return read_markdown_file(file_path)

    if file_extension == ".pdf":
        return read_pdf_file(file_path)

    if file_extension == ".docx":
        return read_docx_file(file_path)

    if file_extension == ".csv":
        return read_csv_file(file_path)

    if file_extension == ".xlsx":
        return read_excel_file(file_path)

    raise ValueError(f"Unsupported file type: {file_extension}")


def read_folder(folder_path: str) -> FolderReadResult:
    """
    Read all supported documents inside a folder recursively.

    If one file fails, the assistant records the error and continues
    reading the remaining files.
    """
    supported_files = find_supported_files(folder_path)

    loaded_documents: list[LoadedDocument] = []
    failed_documents: list[FailedDocument] = []

    for file_path in supported_files:
        try:
            documents_from_file = read_document(str(file_path))
            loaded_documents.extend(documents_from_file)

        except Exception as error:
            failed_documents.append(
                FailedDocument(
                    file_path=str(file_path),
                    error=str(error),
                )
            )

    return FolderReadResult(
        loaded_documents=loaded_documents,
        failed_documents=failed_documents,
    )