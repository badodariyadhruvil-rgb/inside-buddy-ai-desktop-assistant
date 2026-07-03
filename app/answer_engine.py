import json
import re
from typing import Any, Dict, List, Optional

from app.context_builder import ContextBuilder
from app.llm_client import LLMClient


class AnswerEngine:
    """
    AnswerEngine converts search results into a readable answer.

    This version supports:
    - clean extractive answers
    - better citations
    - RAG context building
    - optional Groq LLM generation
    - fallback when Groq fails
    - API status and usage information
    """

    def __init__(
        self,
        max_context_chunks: int = 3,
        max_chunk_characters: int = 700,
        max_context_characters: int = 3500,
        use_llm: bool = False,
        llm_client: Optional[LLMClient] = None,
    ):
        """
        Initialize the AnswerEngine.

        Args:
            max_context_chunks:
                Maximum number of chunks to use for answering.

            max_chunk_characters:
                Maximum number of characters per chunk in local extractive mode.

            max_context_characters:
                Maximum total characters used for the LLM context.

            use_llm:
                If True, Inside Buddy tries to use Groq.
                If Groq fails, it safely falls back to local extractive answers.

            llm_client:
                Optional LLM client, mainly useful for testing.
        """

        self.max_context_chunks = max_context_chunks
        self.max_chunk_characters = max_chunk_characters
        self.use_llm = use_llm

        self.context_builder = ContextBuilder(
            max_context_chunks=max_context_chunks,
            max_total_characters=max_context_characters,
        )

        self.llm_client = llm_client or LLMClient()

    def answer_question(
        self,
        question: str,
        search_results: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        """
        Create an answer from search results.

        Returns a dictionary containing:
            - question
            - answer
            - sources
            - citations
            - used_chunks
            - context
            - answer_mode
            - llm_status
            - llm_error
            - llm_usage
            - llm_rate_limits
        """

        if not question or not question.strip():
            return {
                "question": question,
                "answer": "Please enter a valid question.",
                "sources": [],
                "citations": [],
                "used_chunks": [],
                "context": "",
                "answer_mode": "none",
                "llm_status": "",
                "llm_error": "",
                "llm_usage": {},
                "llm_rate_limits": {},
            }

        if not search_results:
            return {
                "question": question,
                "answer": "I could not find relevant information in the indexed documents.",
                "sources": [],
                "citations": [],
                "used_chunks": [],
                "context": "",
                "answer_mode": "none",
                "llm_status": "",
                "llm_error": "",
                "llm_usage": {},
                "llm_rate_limits": {},
            }

        context_package = self.context_builder.build_context(search_results)

        selected_chunks = context_package["selected_results"]
        context = context_package["context"]
        citation_objects = context_package["citations"]

        sources = self._extract_sources(selected_chunks)
        citations = [citation.display() for citation in citation_objects]

        llm_answer = None

        if self.use_llm:
            llm_answer = self.llm_client.generate_answer(
                question=question,
                context=context,
            )

        if llm_answer:
            answer_text = llm_answer
            answer_mode = "llm"
        else:
            answer_text = self._build_clean_answer(selected_chunks)
            answer_mode = "extractive"

        return {
            "question": question,
            "answer": answer_text,
            "sources": sources,
            "citations": citations,
            "used_chunks": selected_chunks,
            "context": context,
            "answer_mode": answer_mode,
            "llm_status": self.llm_client.last_status_message,
            "llm_error": self.llm_client.last_error,
            "llm_usage": self.llm_client.last_usage_status,
            "llm_rate_limits": self.llm_client.last_rate_limit_headers,
        }

    def _build_clean_answer(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Build a readable local answer without using Groq.

        This is extractive mode:
            It only uses text from indexed document chunks.
        """

        cleaned_parts = []

        for chunk in chunks[: self.max_context_chunks]:
            raw_text = self._get_chunk_text(chunk)
            cleaned_text = self._clean_text(raw_text)

            if cleaned_text and cleaned_text not in cleaned_parts:
                cleaned_parts.append(cleaned_text)

        if not cleaned_parts:
            return "I found matching results, but they did not contain readable text."

        answer_intro = "Based on the indexed documents, I found this information:\n\n"

        formatted_parts = []

        for index, text in enumerate(cleaned_parts, start=1):
            shortened_text = self._limit_text_length(text)
            formatted_parts.append(f"{index}. {shortened_text}")

        return answer_intro + "\n\n".join(formatted_parts)

    def _clean_text(self, text: str) -> str:
        """
        Clean raw text before showing it in extractive answer mode.
        """

        if not text:
            return ""

        text = str(text).strip()

        json_text = self._try_convert_json_to_sentence(text)

        if json_text:
            return json_text

        text = self._remove_markdown_formatting(text)
        text = self._normalize_whitespace(text)

        return text

    def _try_convert_json_to_sentence(self, text: str) -> str:
        """
        Convert simple JSON objects into readable sentences.
        """

        try:
            parsed_json = json.loads(text)
        except json.JSONDecodeError:
            return ""

        if not isinstance(parsed_json, dict):
            return ""

        readable_parts = []

        for key, value in parsed_json.items():
            readable_key = str(key).replace("_", " ")
            readable_parts.append(f"{readable_key} is {value}")

        return ". ".join(readable_parts) + "."

    def _remove_markdown_formatting(self, text: str) -> str:
        """
        Remove basic Markdown formatting.
        """

        lines = text.splitlines()
        cleaned_lines = []

        for line in lines:
            line = line.strip()

            line = re.sub(r"^#{1,6}\s*", "", line)
            line = re.sub(r"^[-*+]\s+", "", line)
            line = re.sub(r"^\d+\.\s+", "", line)

            line = line.replace("**", "")
            line = line.replace("__", "")
            line = line.replace("*", "")

            if line:
                cleaned_lines.append(line)

        return " ".join(cleaned_lines)

    def _normalize_whitespace(self, text: str) -> str:
        """
        Replace repeated spaces, tabs, and newlines with a single space.
        """

        return re.sub(r"\s+", " ", text).strip()

    def _limit_text_length(self, text: str) -> str:
        """
        Shorten very long chunks so terminal output stays readable.
        """

        if len(text) <= self.max_chunk_characters:
            return text

        shortened_text = text[: self.max_chunk_characters].rstrip()
        return shortened_text + "..."

    def _extract_sources(self, chunks: List[Dict[str, Any]]) -> List[str]:
        """
        Extract unique source paths from chunks.
        """

        sources = []

        for chunk in chunks:
            source = self._get_chunk_source(chunk)

            if source not in sources:
                sources.append(source)

        return sources

    def _get_chunk_text(self, chunk: Dict[str, Any]) -> str:
        """
        Safely extract readable text from a chunk dictionary.
        """

        text = (
            chunk.get("text")
            or chunk.get("content")
            or chunk.get("chunk")
            or chunk.get("section_text")
            or chunk.get("page_content")
            or ""
        )

        return str(text).strip()

    def _get_chunk_source(self, chunk: Dict[str, Any]) -> str:
        """
        Safely extract source file information from a chunk dictionary.
        """

        metadata = chunk.get("metadata", {}) or {}

        source = (
            chunk.get("source")
            or chunk.get("file_path")
            or chunk.get("filename")
            or chunk.get("document")
            or metadata.get("source")
            or metadata.get("file_path")
            or metadata.get("filename")
            or "Unknown source"
        )

        return str(source)