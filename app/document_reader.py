from dataclasses import dataclass
from pathlib import Path

import pandas as pd
from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".csv", ".xlsx"}


@dataclass
class LoadedDocument:
    """
    Represents one document successfully loaded by Inside Buddy.

    Attributes:
        file_path: The path of the document.
        content: The extracted text content from the document.
    """
    file_path: str
    content: str


@dataclass
class FailedDocument:
    """
    Represents one document that Inside Buddy could not read.

    Attributes:
        file_path: The path of the failed document.
        error: The error message explaining why reading failed.
    """
    file_path: str
    error: str


@dataclass
class FolderReadResult:
    """
    Represents the full result of scanning a folder.

    Attributes:
        loaded_documents: Documents that were read successfully.
        failed_documents: Documents that failed during reading.
    """
    loaded_documents: list[LoadedDocument]
    failed_documents: list[FailedDocument]


def validate_file_path(file_path: str) -> Path:
    """
    Validate that the given path exists and points to a real file.

    Args:
        file_path: Path to the file.

    Returns:
        A pathlib Path object for the file.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the path is not a file.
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

    Args:
        folder_path: Path to the folder.

    Returns:
        A pathlib Path object for the folder.

    Raises:
        FileNotFoundError: If the folder does not exist.
        ValueError: If the path is not a folder.
    """
    path = Path(folder_path)

    if not path.exists():
        raise FileNotFoundError(f"Folder not found: {folder_path}")

    if not path.is_dir():
        raise ValueError(f"Path is not a folder: {folder_path}")

    return path


def read_text_file(file_path: str) -> str:
    """
    Read a plain text file and return its content.
    """
    path = validate_file_path(file_path)
    return path.read_text(encoding="utf-8")


def read_markdown_file(file_path: str) -> str:
    """
    Read a Markdown file and return its raw text content.
    """
    return read_text_file(file_path)


def read_pdf_file(file_path: str) -> str:
    """
    Read a PDF file and return extracted text from all pages.
    """
    path = validate_file_path(file_path)

    reader = PdfReader(str(path))
    extracted_pages: list[str] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()

        if page_text:
            extracted_pages.append(f"\n--- Page {page_number} ---\n{page_text}")

    return "\n".join(extracted_pages)


def read_docx_file(file_path: str) -> str:
    """
    Read a Microsoft Word .docx file and return paragraph text.
    """
    path = validate_file_path(file_path)

    document = Document(str(path))
    paragraphs: list[str] = []

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if text:
            paragraphs.append(text)

    return "\n".join(paragraphs)


def read_csv_file(file_path: str) -> str:
    """
    Read a CSV file and return its content as readable text.
    """
    path = validate_file_path(file_path)

    dataframe = pd.read_csv(path)
    return dataframe.to_string(index=False)


def read_excel_file(file_path: str) -> str:
    """
    Read an Excel file and return all sheets as readable text.
    """
    path = validate_file_path(file_path)

    sheets = pd.read_excel(path, sheet_name=None)
    extracted_sheets: list[str] = []

    for sheet_name, dataframe in sheets.items():
        sheet_text = dataframe.to_string(index=False)
        extracted_sheets.append(f"\n--- Sheet: {sheet_name} ---\n{sheet_text}")

    return "\n".join(extracted_sheets)


def is_supported_file(file_path: Path) -> bool:
    """
    Check whether a file has a supported extension.

    Args:
        file_path: Path object for the file.

    Returns:
        True if the file type is supported, otherwise False.
    """
    return file_path.suffix.lower() in SUPPORTED_EXTENSIONS


def find_supported_files(folder_path: str) -> list[Path]:
    """
    Recursively find all supported files inside a folder.

    Args:
        folder_path: Path to the folder that should be scanned.

    Returns:
        A sorted list of supported file paths.
    """
    folder = validate_folder_path(folder_path)

    supported_files = [
        file_path
        for file_path in folder.rglob("*")
        if file_path.is_file() and is_supported_file(file_path)
    ]

    return sorted(supported_files)


def read_document(file_path: str) -> str:
    """
    Read a supported document file based on its extension.

    Supported formats:
    - .txt
    - .md
    - .pdf
    - .docx
    - .csv
    - .xlsx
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

    Args:
        folder_path: Path to the folder.

    Returns:
        A FolderReadResult object containing successful and failed documents.
    """
    supported_files = find_supported_files(folder_path)

    loaded_documents: list[LoadedDocument] = []
    failed_documents: list[FailedDocument] = []

    for file_path in supported_files:
        try:
            content = read_document(str(file_path))

            loaded_documents.append(
                LoadedDocument(
                    file_path=str(file_path),
                    content=content,
                )
            )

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