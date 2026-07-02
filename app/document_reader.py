from pathlib import Path

from pypdf import PdfReader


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


def read_text_file(file_path: str) -> str:
    """
    Read a plain text file and return its content.
    """
    path = validate_file_path(file_path)
    return path.read_text(encoding="utf-8")


def read_markdown_file(file_path: str) -> str:
    """
    Read a Markdown file and return its raw text content.

    Markdown files are text files with formatting symbols,
    so we can read them using the same logic as text files.
    """
    return read_text_file(file_path)


def read_pdf_file(file_path: str) -> str:
    """
    Read a PDF file and return extracted text from all pages.

    Args:
        file_path: Path to the PDF file.

    Returns:
        Extracted text from the PDF.
    """
    path = validate_file_path(file_path)

    reader = PdfReader(str(path))
    extracted_pages: list[str] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text()

        if page_text:
            extracted_pages.append(f"\n--- Page {page_number} ---\n{page_text}")

    return "\n".join(extracted_pages)


def read_document(file_path: str) -> str:
    """
    Read a supported document file based on its extension.

    Supported formats:
    - .txt
    - .md
    - .pdf
    """
    path = validate_file_path(file_path)
    file_extension = path.suffix.lower()

    if file_extension == ".txt":
        return read_text_file(file_path)

    if file_extension == ".md":
        return read_markdown_file(file_path)

    if file_extension == ".pdf":
        return read_pdf_file(file_path)

    raise ValueError(f"Unsupported file type: {file_extension}")