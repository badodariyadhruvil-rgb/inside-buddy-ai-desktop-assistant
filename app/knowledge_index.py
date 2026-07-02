import json
from dataclasses import asdict, dataclass
from pathlib import Path

from app.document_reader import FailedDocument, read_folder
from app.text_chunker import TextChunk, chunk_loaded_documents


@dataclass
class KnowledgeIndexResult:
    """
    Represents the result of building a local JSON knowledge index.

    Attributes:
        index_path: Path where the JSON index was saved.
        total_loaded_sections: Number of successfully loaded document sections.
        total_failed_documents: Number of documents that failed during reading.
        total_chunks: Number of text chunks saved into the index.
        failed_documents: Details of failed documents.
    """
    index_path: str
    total_loaded_sections: int
    total_failed_documents: int
    total_chunks: int
    failed_documents: list[FailedDocument]


def save_chunks_to_json(
    chunks: list[TextChunk],
    output_path: str,
) -> None:
    """
    Save text chunks into a JSON file.
    """
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    chunk_dicts = [asdict(chunk) for chunk in chunks]

    with path.open("w", encoding="utf-8") as file:
        json.dump(chunk_dicts, file, indent=2, ensure_ascii=False)


def load_chunks_from_json(index_path: str) -> list[TextChunk]:
    """
    Load text chunks from a JSON index file.
    """
    path = Path(index_path)

    if not path.exists():
        raise FileNotFoundError(f"Knowledge index not found: {index_path}")

    with path.open("r", encoding="utf-8") as file:
        chunk_dicts = json.load(file)

    return [TextChunk(**chunk_dict) for chunk_dict in chunk_dicts]


def build_knowledge_index(
    folder_path: str,
    output_path: str = "storage/knowledge_index.json",
    chunk_size: int = 800,
    chunk_overlap: int = 150,
) -> KnowledgeIndexResult:
    """
    Build a local JSON knowledge index from all supported files in a folder.

    Steps:
    1. Read all supported documents from the folder.
    2. Split loaded document content into chunks.
    3. Save chunks into a JSON file.
    4. Return a summary of the indexing process.
    """
    folder_result = read_folder(folder_path)

    chunks = chunk_loaded_documents(
        documents=folder_result.loaded_documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    save_chunks_to_json(
        chunks=chunks,
        output_path=output_path,
    )

    return KnowledgeIndexResult(
        index_path=output_path,
        total_loaded_sections=len(folder_result.loaded_documents),
        total_failed_documents=len(folder_result.failed_documents),
        total_chunks=len(chunks),
        failed_documents=folder_result.failed_documents,
    )
