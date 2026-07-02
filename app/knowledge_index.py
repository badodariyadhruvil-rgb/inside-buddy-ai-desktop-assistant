import json
from dataclasses import asdict, dataclass
from pathlib import Path

from app.document_reader import FailedDocument, read_folder, read_single_file
from app.text_chunker import TextChunk, chunk_loaded_documents


@dataclass
class KnowledgeIndexResult:
    index_path: str
    source_path: str
    source_type: str
    total_files_scanned: int
    total_supported_files: int
    total_unsupported_files: int
    total_loaded_sections: int
    total_failed_documents: int
    total_chunks: int
    failed_documents: list[FailedDocument]


def save_chunks_to_json(chunks: list[TextChunk], output_path: str) -> None:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    chunk_dicts = [asdict(chunk) for chunk in chunks]

    with path.open("w", encoding="utf-8") as file:
        json.dump(chunk_dicts, file, indent=2, ensure_ascii=False)


def load_chunks_from_json(index_path: str) -> list[TextChunk]:
    path = Path(index_path)

    if not path.exists():
        raise FileNotFoundError(f"Knowledge index not found: {index_path}")

    with path.open("r", encoding="utf-8") as file:
        chunk_dicts = json.load(file)

    return [TextChunk(**chunk_dict) for chunk_dict in chunk_dicts]


def build_knowledge_index(
    source_path: str,
    source_type: str,
    output_path: str,
    chunk_size: int,
    chunk_overlap: int,
) -> KnowledgeIndexResult:
    if source_type == "folder":
        read_result = read_folder(source_path)
    elif source_type == "file":
        read_result = read_single_file(source_path)
    else:
        raise ValueError("source_type must be either 'folder' or 'file'")

    chunks = chunk_loaded_documents(
        documents=read_result.loaded_documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )

    save_chunks_to_json(chunks=chunks, output_path=output_path)

    return KnowledgeIndexResult(
        index_path=output_path,
        source_path=source_path,
        source_type=source_type,
        total_files_scanned=read_result.total_files_scanned,
        total_supported_files=read_result.supported_files_found,
        total_unsupported_files=read_result.unsupported_files_ignored,
        total_loaded_sections=len(read_result.loaded_documents),
        total_failed_documents=len(read_result.failed_documents),
        total_chunks=len(chunks),
        failed_documents=read_result.failed_documents,
    )
