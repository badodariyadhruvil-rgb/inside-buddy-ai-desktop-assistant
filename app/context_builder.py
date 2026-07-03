from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List


@dataclass(frozen=True)
class Citation:
    """
    A Citation stores readable source information for one selected chunk.

    Example display:
        sample.docx — Full document — Chunk 1 — Score 2
    """

    source: str
    file_name: str
    source_label: str
    chunk_index: Any
    score: Any = None

    def display(self) -> str:
        """
        Convert citation details into a human-readable source line.
        """

        parts = []

        if self.file_name:
            parts.append(str(self.file_name))
        elif self.source:
            parts.append(str(self.source))
        else:
            parts.append("Unknown source")

        if self.source_label:
            parts.append(str(self.source_label))

        if self.chunk_index not in {None, ""}:
            parts.append(f"Chunk {self.chunk_index}")

        if self.score not in {None, ""}:
            parts.append(f"Score {self.score}")

        return " — ".join(parts)


class ContextBuilder:
    """
    ContextBuilder prepares selected search results for RAG.

    RAG means Retrieval-Augmented Generation.

    Beginner meaning:
        First retrieve useful chunks,
        then create a clean context block,
        then answer the question using that context.
    """

    def __init__(
        self,
        max_context_chunks: int = 3,
        max_total_characters: int = 3500,
    ):
        """
        Initialize the ContextBuilder.

        Args:
            max_context_chunks:
                Maximum number of chunks to include in the context.

            max_total_characters:
                Maximum total context length.
        """

        self.max_context_chunks = max_context_chunks
        self.max_total_characters = max_total_characters

    def build_context(self, search_results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Build a context package from search results.

        Returns:
            {
                "context": "...",
                "citations": [...],
                "selected_results": [...]
            }
        """

        selected_results = search_results[: self.max_context_chunks]
        context_blocks = []
        citations = []
        used_characters = 0

        for source_number, result in enumerate(selected_results, start=1):
            text = self._get_text(result)

            if not text:
                continue

            citation = self._build_citation(result)
            citation_text = citation.display()

            block = f"[Source {source_number}: {citation_text}]\n{text}"

            remaining_characters = self.max_total_characters - used_characters

            if remaining_characters <= 0:
                break

            if len(block) > remaining_characters:
                block = block[:remaining_characters].rstrip() + "..."

            context_blocks.append(block)
            citations.append(citation)
            used_characters += len(block)

        return {
            "context": "\n\n".join(context_blocks),
            "citations": citations,
            "selected_results": selected_results,
        }

    def _build_citation(self, result: Dict[str, Any]) -> Citation:
        """
        Build a Citation object from a search result dictionary.
        """

        metadata = result.get("metadata", {}) or {}

        source = (
            result.get("source")
            or result.get("file_path")
            or result.get("document")
            or metadata.get("source")
            or metadata.get("file_path")
            or ""
        )

        file_name = (
            result.get("file_name")
            or result.get("filename")
            or metadata.get("file_name")
            or metadata.get("filename")
            or self._file_name_from_source(source)
        )

        source_label = (
            result.get("source_label")
            or metadata.get("source_label")
            or ""
        )

        chunk_index = (
            result.get("chunk_index")
            or metadata.get("chunk_index")
            or ""
        )

        score = result.get("score") or metadata.get("score") or ""

        return Citation(
            source=str(source),
            file_name=str(file_name),
            source_label=str(source_label),
            chunk_index=chunk_index,
            score=score,
        )

    def _file_name_from_source(self, source: str) -> str:
        """
        Extract file name from a path.
        """

        if not source:
            return ""

        return Path(str(source)).name

    def _get_text(self, result: Dict[str, Any]) -> str:
        """
        Safely extract text from a search result dictionary.
        """

        text = (
            result.get("text")
            or result.get("content")
            or result.get("chunk")
            or result.get("section_text")
            or result.get("page_content")
            or ""
        )

        return str(text).strip()