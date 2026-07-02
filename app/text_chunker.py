from dataclasses import dataclass

from app.document_reader import LoadedDocument


@dataclass
class TextChunk:
    """
    Represents one smaller text chunk created from a loaded document.

    Attributes:
        chunk_id: Unique readable ID for the chunk.
        file_path: Original source file path.
        file_name: Original source file name.
        file_extension: Original source file extension.
        source_label: Source location such as Full file, Page 1, or Sheet: Features.
        chunk_index: Chunk number inside that source document section.
        content: Text content of the chunk.
    """
    chunk_id: str
    file_path: str
    file_name: str
    file_extension: str
    source_label: str
    chunk_index: int
    content: str


def split_text_into_chunks(
    text: str,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[str]:
    """
    Split a long text into smaller overlapping chunks.

    Args:
        text: The input text to split.
        chunk_size: Maximum number of characters per chunk.
        chunk_overlap: Number of characters repeated between chunks.

    Returns:
        A list of text chunks.

    Raises:
        ValueError: If chunk settings are invalid.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")

    if chunk_overlap < 0:
        raise ValueError("chunk_overlap cannot be negative")

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    cleaned_text = text.strip()

    if not cleaned_text:
        return []

    chunks: list[str] = []
    start_index = 0

    while start_index < len(cleaned_text):
        end_index = min(start_index + chunk_size, len(cleaned_text))

        chunk = cleaned_text[start_index:end_index].strip()

        if chunk:
            chunks.append(chunk)

        if end_index == len(cleaned_text):
            break

        start_index = end_index - chunk_overlap

    return chunks


def chunk_loaded_document(
    document: LoadedDocument,
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    """
    Convert one LoadedDocument into multiple TextChunk objects.

    Args:
        document: LoadedDocument object from the document reader.
        chunk_size: Maximum number of characters per chunk.
        chunk_overlap: Number of overlapping characters.

    Returns:
        A list of TextChunk objects.
    """
    chunk_texts = split_text_into_chunks(
        text=document.content,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    text_chunks: list[TextChunk] = []

    for index, chunk_text in enumerate(chunk_texts, start=1):
        chunk_id = f"{document.file_name}::{document.source_label}::chunk-{index}"

        text_chunks.append(
            TextChunk(
                chunk_id=chunk_id,
                file_path=document.file_path,
                file_name=document.file_name,
                file_extension=document.file_extension,
                source_label=document.source_label,
                chunk_index=index,
                content=chunk_text,
            )
        )

    return text_chunks


def chunk_loaded_documents(
    documents: list[LoadedDocument],
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> list[TextChunk]:
    """
    Convert multiple LoadedDocument objects into TextChunk objects.

    Args:
        documents: List of loaded document sections.
        chunk_size: Maximum number of characters per chunk.
        chunk_overlap: Number of overlapping characters.

    Returns:
        A flat list of all generated text chunks.
    """
    all_chunks: list[TextChunk] = []

    for document in documents:
        document_chunks = chunk_loaded_document(
            document=document,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )

        all_chunks.extend(document_chunks)

    return all_chunks