#!/usr/bin/env python3
"""
Universal File Intake Engine for Inside Buddy

Purpose:
- Read many local file types.
- Extract text safely.
- Chunk extracted text.
- Store a simple local searchable index.
- Answer questions from uploaded/selected files with citations.

Supported now:
- Text-like files: txt, md, csv, json, py, html, xml, log, yaml, yml
- PDFs: text PDFs with pypdf, scanned PDFs with OCR fallback
- Images: OCR with pytesseract
- Word: docx
- Excel: xlsx
- PowerPoint: pptx

Not supported yet:
- Videos
- Audio
- Password-protected documents
- Complex layout understanding
- Semantic embeddings

Safety:
- Read-only.
- Does not modify source files.
- Skips hidden folders/files by default.
- Skips very large files by default.
"""

from __future__ import annotations

import difflib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional


# ============================================================
# Configuration
# ============================================================

TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".csv",
    ".json",
    ".py",
    ".html",
    ".htm",
    ".xml",
    ".log",
    ".yaml",
    ".yml",
}

PDF_EXTENSIONS = {
    ".pdf",
}

IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".bmp",
    ".tiff",
    ".tif",
}

WORD_EXTENSIONS = {
    ".docx",
}

EXCEL_EXTENSIONS = {
    ".xlsx",
}

POWERPOINT_EXTENSIONS = {
    ".pptx",
}

SUPPORTED_EXTENSIONS = (
    TEXT_EXTENSIONS
    | PDF_EXTENSIONS
    | IMAGE_EXTENSIONS
    | WORD_EXTENSIONS
    | EXCEL_EXTENSIONS
    | POWERPOINT_EXTENSIONS
)

DEFAULT_INDEX_PATH = Path("data/universal_file_intake_index.json")

DEFAULT_MAX_FILE_SIZE_BYTES = 30_000_000
DEFAULT_MAX_FOLDER_FILES = 2_000

CHUNK_MAX_CHARS = 1_500
CHUNK_OVERLAP_CHARS = 200


# ============================================================
# Data models
# ============================================================

@dataclass(frozen=True)
class ExtractedChunk:
    """
    One searchable text chunk from one source file.

    page_number:
    - PDF page number if available
    - slide number for PowerPoint
    - sheet name for Excel can be stored in section
    """

    source_path: str
    source_name: str
    file_type: str
    chunk_index: int
    text: str
    page_number: Optional[int] = None
    section: Optional[str] = None


@dataclass(frozen=True)
class FileExtractionResult:
    """
    Result after trying to extract text from one file.
    """

    source_path: str
    source_name: str
    file_type: str
    success: bool
    text: str
    chunks: list[ExtractedChunk]
    error: Optional[str] = None


@dataclass(frozen=True)
class SearchHit:
    """
    One search result from the local intake index.
    """

    source_path: str
    source_name: str
    file_type: str
    text: str
    score: int
    page_number: Optional[int] = None
    section: Optional[str] = None


@dataclass(frozen=True)
class AnswerResult:
    """
    Final lightweight answer from local intake index.
    """

    answer: str
    hits: list[SearchHit]


# ============================================================
# General helpers
# ============================================================

def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def is_hidden_path(path: Path) -> bool:
    """
    Return True if any path part starts with a dot.

    Example:
    .git
    .venv
    .DS_Store
    """

    return any(part.startswith(".") for part in path.parts)


def normalize_text(text: str) -> str:
    """
    Clean extracted text enough for searching.
    """

    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def get_file_type(path: Path) -> str:
    """
    Convert extension into a readable file type.
    """

    suffix = path.suffix.lower()

    if suffix in TEXT_EXTENSIONS:
        return "text"
    if suffix in PDF_EXTENSIONS:
        return "pdf"
    if suffix in IMAGE_EXTENSIONS:
        return "image"
    if suffix in WORD_EXTENSIONS:
        return "word"
    if suffix in EXCEL_EXTENSIONS:
        return "excel"
    if suffix in POWERPOINT_EXTENSIONS:
        return "powerpoint"

    return "unsupported"


def should_skip_file(
    path: Path,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> Optional[str]:
    """
    Decide whether a file should be skipped.

    Returns:
    - None if file is okay
    - reason string if file should be skipped
    """

    if not path.exists():
        return "File does not exist."

    if not path.is_file():
        return "Path is not a file."

    if is_hidden_path(path):
        return "Hidden file skipped."

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        return f"Unsupported file extension: {path.suffix}"

    try:
        size = path.stat().st_size
    except OSError as exc:
        return f"Could not read file size: {exc}"

    if size > max_file_size_bytes:
        return f"File too large: {size} bytes."

    return None


def chunk_text(
    text: str,
    source_path: str,
    source_name: str,
    file_type: str,
    page_number: Optional[int] = None,
    section: Optional[str] = None,
    max_chars: int = CHUNK_MAX_CHARS,
    overlap_chars: int = CHUNK_OVERLAP_CHARS,
) -> list[ExtractedChunk]:
    """
    Split long text into searchable chunks.

    Why chunking matters:
    - Large files are difficult to search directly.
    - Chunks make citations and matching cleaner.
    """

    cleaned = normalize_text(text)

    if not cleaned:
        return []

    chunks: list[ExtractedChunk] = []
    start = 0
    chunk_index = 0

    while start < len(cleaned):
        end = min(len(cleaned), start + max_chars)
        chunk_content = cleaned[start:end].strip()

        if chunk_content:
            chunks.append(
                ExtractedChunk(
                    source_path=source_path,
                    source_name=source_name,
                    file_type=file_type,
                    chunk_index=chunk_index,
                    text=chunk_content,
                    page_number=page_number,
                    section=section,
                )
            )

        chunk_index += 1

        if end >= len(cleaned):
            break

        start = max(0, end - overlap_chars)

    return chunks


# ============================================================
# Extractors
# ============================================================

def extract_text_file(path: Path) -> str:
    """
    Extract text from simple text-like files.
    """

    return path.read_text(encoding="utf-8", errors="ignore")


def extract_pdf_file(path: Path) -> tuple[str, list[ExtractedChunk]]:
    """
    Extract text from PDF.

    Strategy:
    1. Try direct text extraction with pypdf.
    2. If very little text is found, try OCR fallback using pdf2image + pytesseract.

    Returns:
    - full text
    - chunks with page numbers
    """

    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is not installed. Run: pip install pypdf") from exc

    page_texts: list[tuple[int, str]] = []

    try:
        reader = PdfReader(str(path))
    except Exception as exc:
        raise RuntimeError(f"Could not open PDF. It may be encrypted or damaged: {exc}") from exc

    for index, page in enumerate(reader.pages, start=1):
        try:
            extracted = page.extract_text() or ""
        except Exception:
            extracted = ""

        extracted = normalize_text(extracted)

        if extracted:
            page_texts.append((index, extracted))

    direct_text = "\n\n".join(text for _, text in page_texts)

    # If direct PDF text is good enough, use it.
    if len(direct_text.strip()) >= 40:
        chunks: list[ExtractedChunk] = []
        for page_number, page_text in page_texts:
            chunks.extend(
                chunk_text(
                    text=page_text,
                    source_path=str(path),
                    source_name=path.name,
                    file_type="pdf",
                    page_number=page_number,
                )
            )
        return direct_text, chunks

    # Otherwise OCR fallback.
    ocr_text, ocr_chunks = extract_scanned_pdf_with_ocr(path)
    return ocr_text, ocr_chunks


def extract_scanned_pdf_with_ocr(path: Path) -> tuple[str, list[ExtractedChunk]]:
    """
    OCR scanned PDF pages.

    Requires:
    - brew install poppler
    - brew install tesseract
    - pip install pdf2image pytesseract pillow
    """

    try:
        from pdf2image import convert_from_path
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "OCR dependencies are missing. Run: pip install pdf2image pytesseract pillow"
        ) from exc

    try:
        images = convert_from_path(str(path), dpi=200)
    except Exception as exc:
        raise RuntimeError(
            "Could not convert scanned PDF pages to images. "
            "On macOS, run: brew install poppler"
        ) from exc

    all_page_texts: list[tuple[int, str]] = []

    for index, image in enumerate(images, start=1):
        try:
            page_text = pytesseract.image_to_string(image)
        except Exception as exc:
            raise RuntimeError(
                "OCR failed. On macOS, make sure Tesseract is installed: brew install tesseract"
            ) from exc

        page_text = normalize_text(page_text)

        if page_text:
            all_page_texts.append((index, page_text))

    full_text = "\n\n".join(text for _, text in all_page_texts)

    chunks: list[ExtractedChunk] = []
    for page_number, page_text in all_page_texts:
        chunks.extend(
            chunk_text(
                text=page_text,
                source_path=str(path),
                source_name=path.name,
                file_type="pdf",
                page_number=page_number,
            )
        )

    return full_text, chunks


def extract_image_file_with_ocr(path: Path) -> str:
    """
    Extract text from image using OCR.

    Requires:
    - brew install tesseract
    - pip install pytesseract pillow
    """

    try:
        from PIL import Image
        import pytesseract
    except ImportError as exc:
        raise RuntimeError(
            "Image OCR dependencies are missing. Run: pip install pytesseract pillow"
        ) from exc

    try:
        image = Image.open(path)
    except Exception as exc:
        raise RuntimeError(f"Could not open image: {exc}") from exc

    try:
        text = pytesseract.image_to_string(image)
    except Exception as exc:
        raise RuntimeError(
            "OCR failed. On macOS, make sure Tesseract is installed: brew install tesseract"
        ) from exc

    return text


def extract_word_file(path: Path) -> str:
    """
    Extract text from .docx Word documents.
    """

    try:
        import docx
    except ImportError as exc:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx") from exc

    document = docx.Document(str(path))

    parts: list[str] = []

    for paragraph in document.paragraphs:
        if paragraph.text.strip():
            parts.append(paragraph.text.strip())

    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))

    return "\n".join(parts)


def extract_excel_file(path: Path) -> str:
    """
    Extract readable text from .xlsx files.

    Each row becomes one text line.
    """

    try:
        import openpyxl
    except ImportError as exc:
        raise RuntimeError("openpyxl is not installed. Run: pip install openpyxl") from exc

    workbook = openpyxl.load_workbook(
        filename=str(path),
        read_only=True,
        data_only=True,
    )

    parts: list[str] = []

    for sheet in workbook.worksheets:
        parts.append(f"Sheet: {sheet.title}")

        for row in sheet.iter_rows(values_only=True):
            values = []
            for value in row:
                if value is None:
                    continue
                values.append(str(value))

            if values:
                parts.append(" | ".join(values))

    return "\n".join(parts)


def extract_powerpoint_file(path: Path) -> str:
    """
    Extract text from .pptx PowerPoint files.
    """

    try:
        from pptx import Presentation
    except ImportError as exc:
        raise RuntimeError("python-pptx is not installed. Run: pip install python-pptx") from exc

    presentation = Presentation(str(path))

    parts: list[str] = []

    for slide_index, slide in enumerate(presentation.slides, start=1):
        parts.append(f"Slide {slide_index}")

        for shape in slide.shapes:
            if hasattr(shape, "text"):
                shape_text = str(shape.text).strip()
                if shape_text:
                    parts.append(shape_text)

    return "\n".join(parts)


def extract_file(
    path: str | Path,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> FileExtractionResult:
    """
    Extract text and chunks from one file.

    This is the main file-level entry point.
    """

    file_path = Path(path).expanduser().resolve()
    file_type = get_file_type(file_path)

    skip_reason = should_skip_file(
        path=file_path,
        max_file_size_bytes=max_file_size_bytes,
    )

    if skip_reason is not None:
        return FileExtractionResult(
            source_path=str(file_path),
            source_name=file_path.name,
            file_type=file_type,
            success=False,
            text="",
            chunks=[],
            error=skip_reason,
        )

    try:
        if file_type == "text":
            text = extract_text_file(file_path)
            chunks = chunk_text(
                text=text,
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
            )

        elif file_type == "pdf":
            text, chunks = extract_pdf_file(file_path)

        elif file_type == "image":
            text = extract_image_file_with_ocr(file_path)
            chunks = chunk_text(
                text=text,
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
            )

        elif file_type == "word":
            text = extract_word_file(file_path)
            chunks = chunk_text(
                text=text,
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
            )

        elif file_type == "excel":
            text = extract_excel_file(file_path)
            chunks = chunk_text(
                text=text,
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
            )

        elif file_type == "powerpoint":
            text = extract_powerpoint_file(file_path)
            chunks = chunk_text(
                text=text,
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
            )

        else:
            return FileExtractionResult(
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
                success=False,
                text="",
                chunks=[],
                error=f"Unsupported file type: {file_type}",
            )

        text = normalize_text(text)

        if not text:
            return FileExtractionResult(
                source_path=str(file_path),
                source_name=file_path.name,
                file_type=file_type,
                success=False,
                text="",
                chunks=[],
                error="No readable text was extracted.",
            )

        return FileExtractionResult(
            source_path=str(file_path),
            source_name=file_path.name,
            file_type=file_type,
            success=True,
            text=text,
            chunks=chunks,
            error=None,
        )

    except Exception as exc:
        return FileExtractionResult(
            source_path=str(file_path),
            source_name=file_path.name,
            file_type=file_type,
            success=False,
            text="",
            chunks=[],
            error=str(exc),
        )


# ============================================================
# Folder intake
# ============================================================

def iter_supported_files_from_folder(
    folder_path: str | Path,
    max_files: int = DEFAULT_MAX_FOLDER_FILES,
) -> Iterable[Path]:
    """
    Yield supported files from a folder recursively.
    """

    root = Path(folder_path).expanduser().resolve()

    if not root.exists() or not root.is_dir():
        return

    count = 0

    for path in root.rglob("*"):
        if count >= max_files:
            break

        if not path.is_file():
            continue

        if is_hidden_path(path):
            continue

        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        count += 1
        yield path


def extract_folder(
    folder_path: str | Path,
    max_files: int = DEFAULT_MAX_FOLDER_FILES,
    max_file_size_bytes: int = DEFAULT_MAX_FILE_SIZE_BYTES,
) -> list[FileExtractionResult]:
    """
    Extract text from supported files in a folder.
    """

    results: list[FileExtractionResult] = []

    for file_path in iter_supported_files_from_folder(
        folder_path=folder_path,
        max_files=max_files,
    ):
        result = extract_file(
            path=file_path,
            max_file_size_bytes=max_file_size_bytes,
        )
        results.append(result)

    return results


# ============================================================
# Index save/load
# ============================================================

def save_index(
    chunks: list[ExtractedChunk],
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> None:
    """
    Save chunks to local JSON index.
    """

    output_path = Path(index_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = {
        "created_at": now_iso(),
        "chunk_count": len(chunks),
        "chunks": [asdict(chunk) for chunk in chunks],
    }

    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def load_index(
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> list[ExtractedChunk]:
    """
    Load chunks from local JSON index.
    """

    input_path = Path(index_path)

    if not input_path.exists():
        return []

    payload = json.loads(input_path.read_text(encoding="utf-8"))

    chunks = []
    for item in payload.get("chunks", []):
        chunks.append(ExtractedChunk(**item))

    return chunks


def intake_files(
    paths: list[str | Path],
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> tuple[list[FileExtractionResult], list[ExtractedChunk]]:
    """
    Extract and index multiple files.
    """

    results: list[FileExtractionResult] = []
    chunks: list[ExtractedChunk] = []

    for path in paths:
        result = extract_file(path)
        results.append(result)

        if result.success:
            chunks.extend(result.chunks)

    save_index(chunks, index_path=index_path)

    return results, chunks


def intake_folder(
    folder_path: str | Path,
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> tuple[list[FileExtractionResult], list[ExtractedChunk]]:
    """
    Extract and index a folder.
    """

    results = extract_folder(folder_path)

    chunks: list[ExtractedChunk] = []
    for result in results:
        if result.success:
            chunks.extend(result.chunks)

    save_index(chunks, index_path=index_path)

    return results, chunks


# ============================================================
# Search and answer
# ============================================================

SEARCH_STOP_WORDS = {
    "what",
    "when",
    "where",
    "which",
    "who",
    "whom",
    "whose",
    "why",
    "how",
    "is",
    "are",
    "am",
    "was",
    "were",
    "be",
    "been",
    "being",
    "the",
    "a",
    "an",
    "of",
    "my",
    "me",
    "i",
    "you",
    "your",
    "to",
    "in",
    "on",
    "for",
    "from",
    "and",
    "or",
    "with",
    "date",
    "tell",
    "show",
    "give",
    "please",
}


def extract_search_terms(question: str) -> list[str]:
    """
    Extract useful terms from a question.
    """

    raw_terms = re.findall(r"[a-zA-Z0-9]+", question.lower())

    terms: list[str] = []
    for term in raw_terms:
        if len(term) < 3:
            continue

        if term in SEARCH_STOP_WORDS:
            continue

        if term not in terms:
            terms.append(term)

    joined = " ".join(raw_terms)

    if any(word in joined for word in ["expiry", "expiration", "expire", "expires", "expresion"]):
        for synonym in ["expiry", "expiration", "expire", "expires", "valid"]:
            if synonym not in terms:
                terms.append(synonym)

    return terms


def make_snippet(text: str, terms: list[str], max_length: int = 500) -> str:
    """
    Create a short snippet around the first matched search term.
    """

    cleaned = normalize_text(text)
    lower = cleaned.lower()

    first_index = -1

    for term in terms:
        index = lower.find(term.lower())
        if index != -1:
            first_index = index
            break

    if first_index == -1:
        snippet = cleaned[:max_length]
    else:
        start = max(0, first_index - 160)
        end = min(len(cleaned), first_index + max_length)
        snippet = cleaned[start:end]

    snippet = " ".join(snippet.split())

    if len(snippet) > max_length:
        snippet = snippet[:max_length].rstrip() + "..."

    return snippet


def search_chunks(
    question: str,
    chunks: list[ExtractedChunk],
    limit: int = 5,
) -> list[SearchHit]:
    """
    Search chunks using simple keyword scoring.

    This is not semantic search yet.
    Later we can replace scoring with embeddings.
    """

    terms = extract_search_terms(question)

    if not terms:
        return []

    hits: list[SearchHit] = []

    for chunk in chunks:
        searchable = f"{chunk.source_name}\n{chunk.text}".lower()

        score = 0
        for term in terms:
            score += searchable.count(term.lower())

        if score <= 0:
            continue

        hits.append(
            SearchHit(
                source_path=chunk.source_path,
                source_name=chunk.source_name,
                file_type=chunk.file_type,
                text=make_snippet(chunk.text, terms),
                score=score,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )

    hits.sort(key=lambda hit: hit.score, reverse=True)
    return hits[:limit]


def find_expiry_date_if_requested(
    question: str,
    hits: list[SearchHit],
) -> Optional[str]:
    """
    Try to extract expiry date from search results.

    This is intentionally conservative and simple.
    """

    question_lower = question.lower()

    asks_expiry = any(
        word in question_lower
        for word in [
            "expiry",
            "expiration",
            "expire",
            "expires",
            "valid until",
            "expresion",
        ]
    )

    if not asks_expiry:
        return None

    date_patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b",
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
        r"\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}\b",
    ]

    for hit in hits:
        text_lower = hit.text.lower()

        if not any(
            word in text_lower
            for word in ["expiry", "expiration", "expire", "expires", "valid"]
        ):
            continue

        for pattern in date_patterns:
            match = re.search(pattern, hit.text, flags=re.IGNORECASE)
            if match:
                return match.group(0)

    return None



# ============================================================
# Entity-aware QA helpers
# ============================================================

ENTITY_ALIASES = {
    "passport": [
        "passport",
        "passpoer",
        "pasport",
        "passprt",
        "passpor",
        "passpord",
        "passpot",
    ],
    "licence": [
        "licence",
        "license",
        "driving",
        "driving licence",
        "driving license",
        "dl",
    ],
    "marksheet": [
        "marksheet",
        "mark sheet",
        "result",
        "school result",
    ],
    "certificate": [
        "certificate",
        "certificat",
        "cert",
    ],
    "visa": [
        "visa",
        "residence permit",
        "permit",
        "aufenthaltstitel",
    ],
    "resume": [
        "resume",
        "cv",
        "curriculum vitae",
    ],
}


GENERIC_SOURCE_WORDS = {
    "pdf",
    "docx",
    "xlsx",
    "pptx",
    "txt",
    "scan",
    "copy",
    "file",
    "document",
    "new",
    "old",
}


def normalize_for_matching(value: str) -> str:
    """
    Normalize text for fuzzy matching.
    """

    return " ".join(re.findall(r"[a-zA-Z0-9]+", value.lower()))


def similarity_score(left: str, right: str) -> float:
    """
    Return similarity between two strings.
    """

    return difflib.SequenceMatcher(None, left.lower(), right.lower()).ratio()


def fuzzy_word_matches(word: str, candidate: str, cutoff: float = 0.76) -> bool:
    """
    Check whether one word roughly matches another.

    Example:
    passpoer ≈ passport
    pasport ≈ passport
    """

    word = word.lower().strip()
    candidate = candidate.lower().strip()

    if not word or not candidate:
        return False

    if word == candidate:
        return True

    if candidate in word or word in candidate:
        return True

    if len(word) < 4 or len(candidate) < 4:
        return False

    return similarity_score(word, candidate) >= cutoff


def detect_question_entity(question: str) -> Optional[str]:
    """
    Detect main document/entity from user question.

    Handles:
    - passport
    - Passport
    - PASSPORT
    - passpoer
    - pasport
    """

    normalized_question = normalize_for_matching(question)
    question_tokens = normalized_question.split()

    for entity, aliases in ENTITY_ALIASES.items():
        for alias in aliases:
            normalized_alias = normalize_for_matching(alias)

            if normalized_alias and normalized_alias in normalized_question:
                return entity

            alias_tokens = normalized_alias.split()

            for token in question_tokens:
                for alias_token in alias_tokens:
                    if fuzzy_word_matches(token, alias_token):
                        return entity

    return None


def text_matches_entity(value: str, entity: str) -> bool:
    """
    Check whether text or filename matches an entity.
    """

    normalized_value = normalize_for_matching(value)
    value_tokens = normalized_value.split()

    aliases = ENTITY_ALIASES.get(entity, [entity])

    for alias in aliases:
        normalized_alias = normalize_for_matching(alias)

        if normalized_alias and normalized_alias in normalized_value:
            return True

        alias_tokens = normalized_alias.split()

        for value_token in value_tokens:
            for alias_token in alias_tokens:
                if fuzzy_word_matches(value_token, alias_token):
                    return True

    return False


def hit_matches_entity(hit: SearchHit, entity: str) -> bool:
    """
    Check whether a search hit belongs to the requested entity.
    """

    return (
        text_matches_entity(hit.source_name, entity)
        or text_matches_entity(hit.text, entity)
    )


def chunk_source_matches_entity(chunk: ExtractedChunk, entity: str) -> bool:
    """
    Check whether chunk source filename matches an entity.
    """

    return text_matches_entity(chunk.source_name, entity)


def find_entity_source_candidates(
    question: str,
    chunks: list[ExtractedChunk],
) -> list[SearchHit]:
    """
    Find all source files that match the entity in the question.

    Example:
    If user asks about passpoer/passport, return all passport-looking files.
    """

    entity = detect_question_entity(question)

    if entity is None:
        return []

    seen_paths: set[str] = set()
    candidates: list[SearchHit] = []

    for chunk in chunks:
        if chunk.source_path in seen_paths:
            continue

        if not chunk_source_matches_entity(chunk, entity):
            continue

        seen_paths.add(chunk.source_path)

        candidates.append(
            SearchHit(
                source_path=chunk.source_path,
                source_name=chunk.source_name,
                file_type=chunk.file_type,
                text=f"Candidate {entity} file: {chunk.source_name}",
                score=100,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )

    candidates.sort(key=lambda hit: hit.source_name.lower())
    return candidates


def question_mentions_specific_source(
    question: str,
    source_name: str,
    entity: Optional[str],
) -> bool:
    """
    Decide whether user clearly selected a specific file.

    Example:
    If files are:
    - Old Passport.pdf
    - New Passport.pdf

    "passport expiry" is not specific.
    "new passport expiry" is specific.
    """

    normalized_question = normalize_for_matching(question)
    normalized_stem = normalize_for_matching(Path(source_name).stem)

    if normalized_stem and normalized_stem in normalized_question:
        return True

    stem_tokens = normalized_stem.split()

    entity_words: set[str] = set()
    if entity is not None:
        for alias in ENTITY_ALIASES.get(entity, [entity]):
            entity_words.update(normalize_for_matching(alias).split())

    meaningful_tokens = [
        token
        for token in stem_tokens
        if len(token) >= 3
        and token not in entity_words
        and token not in GENERIC_SOURCE_WORDS
    ]

    for token in meaningful_tokens:
        if token in normalized_question:
            return True

    return False


def select_chunks_for_specific_source(
    question: str,
    chunks: list[ExtractedChunk],
    candidates: list[SearchHit],
    entity: Optional[str],
) -> Optional[list[ExtractedChunk]]:
    """
    If user identifies one candidate file, return only that file's chunks.
    """

    for candidate in candidates:
        if question_mentions_specific_source(
            question=question,
            source_name=candidate.source_name,
            entity=entity,
        ):
            return [
                chunk
                for chunk in chunks
                if chunk.source_path == candidate.source_path
            ]

    return None


def build_multiple_source_clarification_answer(
    entity: str,
    candidates: list[SearchHit],
) -> AnswerResult:
    """
    Ask user to choose the correct source instead of guessing.
    """

    lines = [
        f"I found {len(candidates)} {entity}-related files.",
        "",
        "Please tell me which one I should use:",
        "",
    ]

    for index, candidate in enumerate(candidates, start=1):
        lines.append(f"{index}. {candidate.source_name}")

    lines.extend(
        [
            "",
            "Example:",
            f"use {candidates[0].source_name} and tell me the expiry date",
        ]
    )

    return AnswerResult(
        answer="\n".join(lines),
        hits=candidates,
    )


def filter_hits_for_question_entity(
    question: str,
    hits: list[SearchHit],
) -> list[SearchHit]:
    """
    Prefer hits matching the requested entity.
    """

    entity = detect_question_entity(question)

    if entity is None:
        return hits

    matching_hits = [
        hit
        for hit in hits
        if hit_matches_entity(hit, entity)
    ]

    if matching_hits:
        return matching_hits

    return hits


def extract_dates_with_context(text: str, context_radius: int = 80) -> list[tuple[str, str]]:
    """
    Extract dates with nearby context.
    """

    date_patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b",
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
        r"\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}\b",
    ]

    results: list[tuple[str, str]] = []

    for pattern in date_patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            start = max(0, match.start() - context_radius)
            end = min(len(text), match.end() + context_radius)
            context = " ".join(text[start:end].split())
            results.append((match.group(0), context))

    return results


def context_has_expiry_signal(context: str) -> bool:
    """
    Check if date context contains expiry-related wording.
    """

    context_lower = context.lower()

    expiry_signals = [
        "expiry",
        "expiration",
        "expire",
        "expires",
        "valid until",
        "valid upto",
        "valid up to",
        "date of expiry",
        "expiry date",
        "validity",
    ]

    return any(signal in context_lower for signal in expiry_signals)


def context_has_bad_date_signal(context: str) -> bool:
    """
    Reject likely non-expiry date contexts.
    """

    context_lower = context.lower()

    bad_signals = [
        "date of birth",
        "birth",
        "dob",
        "issued",
        "issue date",
        "date of issue",
        "admission",
        "exam",
        "marks",
        "school",
        "result",
        "printed",
    ]

    return any(signal in context_lower for signal in bad_signals)


def find_best_expiry_date_from_hits(
    question: str,
    hits: list[SearchHit],
) -> Optional[str]:
    """
    Strict expiry-date extraction.
    """

    question_lower = question.lower()

    asks_expiry = any(
        word in question_lower
        for word in [
            "expiry",
            "expiration",
            "expire",
            "expires",
            "valid until",
            "validity",
            "expresion",
            "expression",
        ]
    )

    if not asks_expiry:
        return None

    relevant_hits = filter_hits_for_question_entity(
        question=question,
        hits=hits,
    )

    scored_dates: list[tuple[int, str]] = []

    for hit in relevant_hits:
        date_contexts = extract_dates_with_context(hit.text)

        for date_value, context in date_contexts:
            if not context_has_expiry_signal(context):
                continue

            if context_has_bad_date_signal(context):
                continue

            score = hit.score

            entity = detect_question_entity(question)

            if entity is not None and hit_matches_entity(hit, entity):
                score += 30

            if "passport" in hit.source_name.lower():
                score += 20

            if "date of expiry" in context.lower():
                score += 15

            if (
                "valid until" in context.lower()
                or "valid upto" in context.lower()
                or "valid up to" in context.lower()
            ):
                score += 10

            scored_dates.append((score, date_value))

    if not scored_dates:
        return None

    scored_dates.sort(key=lambda item: item[0], reverse=True)
    return scored_dates[0][1]



def answer_question_from_chunks(
    question: str,
    chunks: list[ExtractedChunk],
) -> AnswerResult:
    """
    Answer a question from extracted chunks.

    Improvements:
    - Understands typos like passpoer -> passport.
    - Case-insensitive.
    - If multiple matching files exist, asks the user to choose.
    - Does not guess between old/new passport files.
    - Extracts expiry only when date is near expiry/validity wording.
    """

    entity = detect_question_entity(question)

    entity_candidates = find_entity_source_candidates(
        question=question,
        chunks=chunks,
    )

    if entity is not None and len(entity_candidates) > 1:
        selected_chunks = select_chunks_for_specific_source(
            question=question,
            chunks=chunks,
            candidates=entity_candidates,
            entity=entity,
        )

        if selected_chunks is None:
            return build_multiple_source_clarification_answer(
                entity=entity,
                candidates=entity_candidates,
            )

        chunks_to_search = selected_chunks

    elif entity is not None and len(entity_candidates) == 1:
        chunks_to_search = [
            chunk
            for chunk in chunks
            if chunk.source_path == entity_candidates[0].source_path
        ]

    else:
        chunks_to_search = chunks

    hits = search_chunks(
        question=question,
        chunks=chunks_to_search,
    )

    if not hits:
        if entity is not None and entity_candidates:
            return AnswerResult(
                answer=(
                    f"I found {entity}-related file(s), but I could not find matching text for your exact question. "
                    "Try asking with words like expiry, expiration, valid until, validity, or date of expiry."
                ),
                hits=entity_candidates,
            )

        return AnswerResult(
            answer=(
                "I could not find a grounded answer in the current uploaded/selected files. "
                "Try uploading the relevant file or selecting the correct folder."
            ),
            hits=[],
        )

    filtered_hits = filter_hits_for_question_entity(
        question=question,
        hits=hits,
    )

    strict_expiry_date = find_best_expiry_date_from_hits(
        question=question,
        hits=filtered_hits,
    )

    question_lower = question.lower()
    asks_expiry = any(
        word in question_lower
        for word in [
            "expiry",
            "expiration",
            "expire",
            "expires",
            "valid until",
            "validity",
            "expresion",
            "expression",
        ]
    )

    if strict_expiry_date:
        return AnswerResult(
            answer=(
                f"I found a possible expiry/expiration date: {strict_expiry_date}.\n\n"
                "I selected it because it appeared near expiry/validity wording in the most relevant cited source. "
                "Please verify it from the cited source before using it officially."
            ),
            hits=filtered_hits,
        )

    if asks_expiry:
        lines = [
            "I found related document matches, but I am not confident enough to give one expiry date.",
            "",
            "Reason: I could not find a date clearly near words like Expiry, Expiration, Expires, Validity, or Valid Until in the most relevant source.",
            "",
            "Most relevant matches:",
        ]

        for hit in filtered_hits[:3]:
            location = hit.source_name
            if hit.page_number is not None:
                location += f", page {hit.page_number}"

            lines.append(f"- {location}: {hit.text}")

        return AnswerResult(
            answer="\n".join(lines),
            hits=filtered_hits,
        )

    lines = [
        "I found relevant information in your uploaded/selected files, but I cannot confidently reduce it to one final answer yet.",
        "",
        "Most relevant matches:",
    ]

    for hit in filtered_hits[:3]:
        location = hit.source_name

        if hit.page_number is not None:
            location += f", page {hit.page_number}"

        lines.append(f"- {location}: {hit.text}")

    return AnswerResult(
        answer="\n".join(lines),
        hits=filtered_hits,
    )



def answer_question_from_index(
    question: str,
    index_path: str | Path = DEFAULT_INDEX_PATH,
) -> AnswerResult:
    """
    Load saved index and answer a question.
    """

    chunks = load_index(index_path=index_path)
    return answer_question_from_chunks(question, chunks)


# ============================================================
# Human-readable summaries
# ============================================================

def summarize_extraction_results(results: list[FileExtractionResult]) -> str:
    """
    Create a readable summary after intake.
    """

    success_count = sum(1 for result in results if result.success)
    fail_count = len(results) - success_count

    lines = [
        "# Universal File Intake Summary",
        "",
        f"Files processed: {len(results)}",
        f"Successful: {success_count}",
        f"Failed/skipped: {fail_count}",
        "",
    ]

    if success_count:
        lines.append("## Successful files")
        for result in results:
            if result.success:
                lines.append(
                    f"- {result.source_name} ({result.file_type}) — {len(result.chunks)} chunks"
                )
        lines.append("")

    if fail_count:
        lines.append("## Failed or skipped files")
        for result in results:
            if not result.success:
                lines.append(
                    f"- {result.source_name} ({result.file_type}) — {result.error}"
                )
        lines.append("")

    return "\n".join(lines)


# ============================================================
# Flexible QA override
# Added later in the file on purpose:
# Python will use these latest function definitions.
# ============================================================

import difflib as _inside_buddy_difflib


FLEXIBLE_ENTITY_ALIASES = {
    "passport": [
        "passport",
        "passpoer",
        "pasport",
        "passprt",
        "passpor",
        "passpord",
        "passpot",
    ],
    "licence": [
        "licence",
        "license",
        "driving",
        "driving licence",
        "driving license",
        "dl",
    ],
    "marksheet": [
        "marksheet",
        "mark sheet",
        "result",
        "school result",
    ],
    "certificate": [
        "certificate",
        "certificat",
        "cert",
    ],
    "visa": [
        "visa",
        "residence permit",
        "permit",
        "aufenthaltstitel",
    ],
    "resume": [
        "resume",
        "cv",
        "curriculum vitae",
    ],
}


FLEXIBLE_DATE_INTENT_WORDS = [
    "date",
    "expiry",
    "expiration",
    "expire",
    "expires",
    "valid",
    "validity",
    "until",
    "end",
    "last",
    "finish",
    "expresion",
    "expression",
]


FLEXIBLE_EXPIRY_SIGNALS = [
    "expiry",
    "expiration",
    "expire",
    "expires",
    "valid until",
    "valid upto",
    "valid up to",
    "date of expiry",
    "expiry date",
    "validity",
    "valid",
]


FLEXIBLE_NON_EXPIRY_SIGNALS = [
    "date of birth",
    "birth",
    "dob",
    "issued",
    "issue date",
    "date of issue",
    "place of birth",
    "printed",
    "exam",
    "marks",
    "school",
    "result",
    "admission",
]


def flexible_normalize(value: str) -> str:
    return " ".join(re.findall(r"[a-zA-Z0-9]+", value.lower()))


def flexible_tokens(value: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", value.lower())


def flexible_similarity(left: str, right: str) -> float:
    return _inside_buddy_difflib.SequenceMatcher(
        None,
        left.lower(),
        right.lower(),
    ).ratio()


def flexible_word_match(left: str, right: str, cutoff: float = 0.74) -> bool:
    left = left.lower().strip()
    right = right.lower().strip()

    if not left or not right:
        return False

    if left == right:
        return True

    if left in right or right in left:
        return True

    if len(left) < 4 or len(right) < 4:
        return False

    return flexible_similarity(left, right) >= cutoff


def detect_question_entity(question: str) -> Optional[str]:
    """
    Flexible entity detection.

    Examples:
    - passport
    - Passport
    - PASSPORT
    - passpoer
    - pasport
    all become:
    passport
    """

    question_text = flexible_normalize(question)
    question_tokens = flexible_tokens(question)

    for entity, aliases in FLEXIBLE_ENTITY_ALIASES.items():
        for alias in aliases:
            alias_text = flexible_normalize(alias)

            if alias_text and alias_text in question_text:
                return entity

            alias_tokens = flexible_tokens(alias)

            for q_token in question_tokens:
                for alias_token in alias_tokens:
                    if flexible_word_match(q_token, alias_token):
                        return entity

    return None


def flexible_text_matches_entity(value: str, entity: str) -> bool:
    text = flexible_normalize(value)
    tokens = flexible_tokens(value)

    aliases = FLEXIBLE_ENTITY_ALIASES.get(entity, [entity])

    for alias in aliases:
        alias_text = flexible_normalize(alias)

        if alias_text and alias_text in text:
            return True

        alias_tokens = flexible_tokens(alias)

        for token in tokens:
            for alias_token in alias_tokens:
                if flexible_word_match(token, alias_token):
                    return True

    return False


def flexible_question_has_date_intent(question: str) -> bool:
    question_tokens = flexible_tokens(question)

    for token in question_tokens:
        for intent_word in FLEXIBLE_DATE_INTENT_WORDS:
            if flexible_word_match(token, intent_word):
                return True

    return False


def flexible_question_has_expiry_intent(question: str) -> bool:
    question_text = flexible_normalize(question)

    expiry_words = [
        "expiry",
        "expiration",
        "expire",
        "expires",
        "validity",
        "valid until",
        "end date",
        "last date",
        "finish date",
        "expresion",
        "expression",
    ]

    for word in expiry_words:
        if flexible_normalize(word) in question_text:
            return True

    question_tokens = flexible_tokens(question)

    for token in question_tokens:
        for word in expiry_words:
            for word_token in flexible_tokens(word):
                if flexible_word_match(token, word_token):
                    return True

    return False


def flexible_find_entity_sources(
    question: str,
    chunks: list[ExtractedChunk],
) -> list[SearchHit]:
    entity = detect_question_entity(question)

    if entity is None:
        return []

    seen_paths: set[str] = set()
    candidates: list[SearchHit] = []

    for chunk in chunks:
        if chunk.source_path in seen_paths:
            continue

        if not flexible_text_matches_entity(chunk.source_name, entity):
            continue

        seen_paths.add(chunk.source_path)

        candidates.append(
            SearchHit(
                source_path=chunk.source_path,
                source_name=chunk.source_name,
                file_type=chunk.file_type,
                text=f"Candidate {entity} file: {chunk.source_name}",
                score=100,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )

    candidates.sort(key=lambda item: item.source_name.lower())
    return candidates


def flexible_source_is_selected_by_question(
    question: str,
    source_name: str,
    entity: Optional[str],
) -> bool:
    question_text = flexible_normalize(question)
    source_stem = flexible_normalize(Path(source_name).stem)

    if source_stem and source_stem in question_text:
        return True

    entity_words: set[str] = set()

    if entity is not None:
        for alias in FLEXIBLE_ENTITY_ALIASES.get(entity, [entity]):
            entity_words.update(flexible_tokens(alias))

    source_tokens = [
        token
        for token in flexible_tokens(Path(source_name).stem)
        if token not in entity_words
        and token not in {"pdf", "docx", "xlsx", "pptx", "txt", "scan", "file", "document"}
        and len(token) >= 3
    ]

    for token in source_tokens:
        if token in question_text:
            return True

    return False


def flexible_chunks_for_selected_source(
    question: str,
    chunks: list[ExtractedChunk],
    candidates: list[SearchHit],
    entity: Optional[str],
) -> Optional[list[ExtractedChunk]]:
    for candidate in candidates:
        if flexible_source_is_selected_by_question(
            question=question,
            source_name=candidate.source_name,
            entity=entity,
        ):
            return [
                chunk
                for chunk in chunks
                if chunk.source_path == candidate.source_path
            ]

    return None


def flexible_build_source_choice_answer(
    entity: str,
    candidates: list[SearchHit],
) -> AnswerResult:
    lines = [
        f"I found {len(candidates)} {entity}-related files.",
        "",
        "Please tell me which one I should use:",
        "",
    ]

    for index, candidate in enumerate(candidates, start=1):
        lines.append(f"{index}. {candidate.source_name}")

    lines.extend(
        [
            "",
            "Example:",
            f"use {candidates[0].source_name} and tell me the date",
        ]
    )

    return AnswerResult(
        answer="\n".join(lines),
        hits=candidates,
    )


def flexible_extract_dates_with_context(
    text: str,
    radius: int = 100,
) -> list[tuple[str, str]]:
    date_patterns = [
        r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",
        r"\b\d{1,2}\.\d{1,2}\.\d{2,4}\b",
        r"\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b",
        r"\b\d{1,2}\s+(?:jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\s+\d{4}\b",
    ]

    results: list[tuple[str, str]] = []

    for pattern in date_patterns:
        for match in re.finditer(pattern, text, flags=re.IGNORECASE):
            start = max(0, match.start() - radius)
            end = min(len(text), match.end() + radius)
            context = " ".join(text[start:end].split())
            results.append((match.group(0), context))

    return results


def flexible_context_has_any_signal(context: str, signals: list[str]) -> bool:
    context_text = flexible_normalize(context)

    for signal in signals:
        if flexible_normalize(signal) in context_text:
            return True

    return False


def flexible_clean_mrz_line(line: str) -> str:
    chars = []

    for char in line.upper():
        if char.isalnum() or char == "<":
            chars.append(char)

    return "".join(chars)


def flexible_normalize_mrz_date(value: str) -> str:
    replacements = {
        "O": "0",
        "Q": "0",
        "I": "1",
        "L": "1",
        "S": "5",
        "B": "8",
        "Z": "2",
    }

    return "".join(replacements.get(char.upper(), char) for char in value)


def flexible_format_mrz_date(value: str) -> Optional[str]:
    value = flexible_normalize_mrz_date(value)

    if len(value) != 6 or not value.isdigit():
        return None

    yy = int(value[0:2])
    mm = int(value[2:4])
    dd = int(value[4:6])

    if mm < 1 or mm > 12:
        return None

    if dd < 1 or dd > 31:
        return None

    yyyy = 2000 + yy if yy <= 69 else 1900 + yy

    return f"{dd:02d}/{mm:02d}/{yyyy}"


def flexible_find_passport_mrz_expiry(text: str) -> Optional[str]:
    cleaned_lines = []

    for raw_line in text.splitlines():
        cleaned = flexible_clean_mrz_line(raw_line)

        if len(cleaned) >= 30 and "<" in cleaned:
            cleaned_lines.append(cleaned)

    for line in cleaned_lines:
        if len(line) >= 27:
            candidate = line[21:27]
            formatted = flexible_format_mrz_date(candidate)

            if formatted is not None:
                return formatted

    compact = flexible_clean_mrz_line(text)

    if len(compact) >= 88 and "<" in compact:
        second_line = compact[44:88]
        candidate = second_line[21:27]
        formatted = flexible_format_mrz_date(candidate)

        if formatted is not None:
            return formatted

    return None


def flexible_build_hits_from_chunks(
    chunks: list[ExtractedChunk],
    limit: int = 5,
) -> list[SearchHit]:
    hits: list[SearchHit] = []

    for chunk in chunks[:limit]:
        hits.append(
            SearchHit(
                source_path=chunk.source_path,
                source_name=chunk.source_name,
                file_type=chunk.file_type,
                text=make_snippet(chunk.text, terms=[]),
                score=1,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )

    return hits


def flexible_find_best_date_answer(
    question: str,
    chunks: list[ExtractedChunk],
    entity: Optional[str],
) -> Optional[AnswerResult]:
    """
    Flexible date answer.

    It does not require exact words.
    It tries:
    1. clear expiry/validity context
    2. passport MRZ fallback
    3. useful list of all found dates if exact meaning is unclear
    """

    all_date_candidates: list[tuple[int, str, str, ExtractedChunk]] = []

    for chunk in chunks:
        date_contexts = flexible_extract_dates_with_context(chunk.text)

        for date_value, context in date_contexts:
            score = 1

            if flexible_context_has_any_signal(context, FLEXIBLE_EXPIRY_SIGNALS):
                score += 50

            if flexible_context_has_any_signal(context, FLEXIBLE_NON_EXPIRY_SIGNALS):
                score -= 20

            if entity is not None and flexible_text_matches_entity(chunk.source_name, entity):
                score += 20

            if "passport" in chunk.source_name.lower():
                score += 10

            all_date_candidates.append((score, date_value, context, chunk))

    wants_expiry = flexible_question_has_expiry_intent(question)
    wants_any_date = flexible_question_has_date_intent(question)

    if entity == "passport" and wants_any_date:
        combined_text = "\n".join(chunk.text for chunk in chunks)
        mrz_date = flexible_find_passport_mrz_expiry(combined_text)

        if mrz_date is not None:
            return AnswerResult(
                answer=(
                    f"I found a possible passport expiry/expiration date: {mrz_date}.\n\n"
                    "I found it from the passport-readable/MRZ-style text. "
                    "Please verify it from the cited source before using it officially."
                ),
                hits=flexible_build_hits_from_chunks(chunks),
            )

    if wants_expiry:
        strong_candidates = [
            item
            for item in all_date_candidates
            if item[0] >= 50
        ]

        if strong_candidates:
            strong_candidates.sort(key=lambda item: item[0], reverse=True)
            _, date_value, context, chunk = strong_candidates[0]

            return AnswerResult(
                answer=(
                    f"I found a possible expiry/expiration date: {date_value}.\n\n"
                    f"Nearby text: {context}\n\n"
                    "Please verify it from the cited source before using it officially."
                ),
                hits=[
                    SearchHit(
                        source_path=chunk.source_path,
                        source_name=chunk.source_name,
                        file_type=chunk.file_type,
                        text=context,
                        score=100,
                        page_number=chunk.page_number,
                        section=chunk.section,
                    )
                ],
            )

    if wants_any_date and all_date_candidates:
        all_date_candidates.sort(key=lambda item: item[0], reverse=True)

        lines = [
            "I found date-like values in the most relevant file(s), but I could not confirm one exact field with high confidence.",
            "",
            "Possible dates found:",
        ]

        hits: list[SearchHit] = []

        for index, (score, date_value, context, chunk) in enumerate(all_date_candidates[:5], start=1):
            location = chunk.source_name

            if chunk.page_number is not None:
                location += f", page {chunk.page_number}"

            lines.append(f"{index}. {date_value} — {location}")
            lines.append(f"   Nearby text: {context}")

            hits.append(
                SearchHit(
                    source_path=chunk.source_path,
                    source_name=chunk.source_name,
                    file_type=chunk.file_type,
                    text=context,
                    score=score,
                    page_number=chunk.page_number,
                    section=chunk.section,
                )
            )

        lines.extend(
            [
                "",
                "You can ask again with the exact file name or field, for example:",
                "use Passport.pdf and tell me the expiry date",
            ]
        )

        return AnswerResult(
            answer="\n".join(lines),
            hits=hits,
        )

    return None


def extract_search_terms(question: str) -> list[str]:
    """
    Flexible search terms with typo/entity expansion.
    """

    terms: list[str] = []

    for token in flexible_tokens(question):
        if len(token) < 3:
            continue

        if token in SEARCH_STOP_WORDS:
            continue

        if token not in terms:
            terms.append(token)

    entity = detect_question_entity(question)

    if entity is not None:
        for alias in FLEXIBLE_ENTITY_ALIASES.get(entity, [entity]):
            for token in flexible_tokens(alias):
                if token not in terms:
                    terms.append(token)

        if entity not in terms:
            terms.append(entity)

    if flexible_question_has_date_intent(question):
        for token in [
            "date",
            "expiry",
            "expiration",
            "valid",
            "validity",
            "until",
            "expires",
        ]:
            if token not in terms:
                terms.append(token)

    return terms


def search_chunks(
    question: str,
    chunks: list[ExtractedChunk],
    limit: int = 5,
) -> list[SearchHit]:
    """
    Flexible search:
    - exact matching
    - typo-tolerant token matching
    - source filename boost
    """

    query_terms = extract_search_terms(question)

    if not query_terms:
        return []

    hits: list[SearchHit] = []

    for chunk in chunks:
        source_tokens = flexible_tokens(chunk.source_name)
        text_tokens = flexible_tokens(chunk.text)
        searchable_text = f"{chunk.source_name}\n{chunk.text}".lower()

        score = 0

        for term in query_terms:
            score += searchable_text.count(term.lower()) * 3

            for source_token in source_tokens:
                if flexible_word_match(term, source_token):
                    score += 8

            for text_token in text_tokens[:400]:
                if flexible_word_match(term, text_token):
                    score += 1

        if score <= 0:
            continue

        hits.append(
            SearchHit(
                source_path=chunk.source_path,
                source_name=chunk.source_name,
                file_type=chunk.file_type,
                text=make_snippet(chunk.text, query_terms),
                score=score,
                page_number=chunk.page_number,
                section=chunk.section,
            )
        )

    hits.sort(key=lambda hit: hit.score, reverse=True)
    return hits[:limit]


def answer_question_from_chunks(
    question: str,
    chunks: list[ExtractedChunk],
) -> AnswerResult:
    """
    Flexible answer engine.

    This version is intentionally more useful:
    - It understands spelling mistakes.
    - It inspects the relevant source file even if exact query words are missing.
    - It returns possible values instead of only refusing.
    - It asks clarification when multiple matching files exist.
    """

    entity = detect_question_entity(question)

    entity_candidates = flexible_find_entity_sources(
        question=question,
        chunks=chunks,
    )

    if entity is not None and len(entity_candidates) > 1:
        selected_chunks = flexible_chunks_for_selected_source(
            question=question,
            chunks=chunks,
            candidates=entity_candidates,
            entity=entity,
        )

        if selected_chunks is None:
            return flexible_build_source_choice_answer(
                entity=entity,
                candidates=entity_candidates,
            )

        chunks_to_use = selected_chunks

    elif entity is not None and len(entity_candidates) == 1:
        chunks_to_use = [
            chunk
            for chunk in chunks
            if chunk.source_path == entity_candidates[0].source_path
        ]

    else:
        chunks_to_use = chunks

    date_answer = flexible_find_best_date_answer(
        question=question,
        chunks=chunks_to_use,
        entity=entity,
    )

    if date_answer is not None:
        return date_answer

    hits = search_chunks(
        question=question,
        chunks=chunks_to_use,
    )

    if not hits:
        if entity is not None and entity_candidates:
            return AnswerResult(
                answer=(
                    f"I found {entity}-related file(s), but I could not extract a clear answer from the readable text.\n\n"
                    "Possible reasons: OCR/PDF extraction missed the important text, the scan is unclear, or the file contains the information as an image/layout that needs better OCR."
                ),
                hits=entity_candidates,
            )

        return AnswerResult(
            answer=(
                "I could not find a grounded answer in the current uploaded/selected files. "
                "Try uploading the relevant file or selecting the correct folder."
            ),
            hits=[],
        )

    lines = [
        "I found relevant information in your uploaded/selected files.",
        "",
        "Best matches:",
    ]

    for hit in hits[:3]:
        location = hit.source_name

        if hit.page_number is not None:
            location += f", page {hit.page_number}"

        lines.append(f"- {location}: {hit.text}")

    return AnswerResult(
        answer="\n".join(lines),
        hits=hits,
    )
