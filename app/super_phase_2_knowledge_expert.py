"""
Inside Buddy - Super Phase 2: Knowledge Expert Engine

This module adds a local, source-aware knowledge layer on top of the assistant brain.
It can index folders/files, search relevant passages, and produce a grounded answer
using only local text-like files. It intentionally uses only Python standard library
so it remains fast, offline, private, and easy to test on a MacBook Air M2.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable
import json
import math
import re


SUPPORTED_TEXT_EXTENSIONS = {
    ".txt",
    ".md",
    ".markdown",
    ".csv",
    ".json",
    ".py",
    ".js",
    ".ts",
    ".html",
    ".css",
    ".yaml",
    ".yml",
    ".toml",
    ".ini",
    ".log",
}

DEFAULT_INDEX_PATH = Path("storage/super_phase_2_knowledge_index.json")
MAX_FILE_SIZE_BYTES = 2_000_000

STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "can",
    "for",
    "from",
    "how",
    "i",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "our",
    "should",
    "that",
    "the",
    "this",
    "to",
    "was",
    "we",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
    "you",
    "your",
}


@dataclass(frozen=True)
class KnowledgeDocument:
    """One indexed local document."""

    path: str
    title: str
    source_type: str
    text: str
    line_count: int


@dataclass(frozen=True)
class KnowledgeSnippet:
    """A relevant passage found inside one document."""

    path: str
    title: str
    source_type: str
    score: float
    line_start: int
    line_end: int
    text: str
    matched_terms: list[str]


@dataclass(frozen=True)
class KnowledgeAnswer:
    """The final answer returned by Super Phase 2."""

    question: str
    answer: str
    confidence: str
    snippets: list[KnowledgeSnippet]
    missing_terms: list[str]

    def to_markdown(self) -> str:
        """Render the answer in a clean terminal-friendly Markdown format."""
        lines: list[str] = ["# Inside Buddy Answer", "", self.answer, ""]
        lines.append(f"Confidence: **{self.confidence}**")

        if self.missing_terms:
            lines.extend(
                [
                    "",
                    "Terms I could not strongly match:",
                    ", ".join(self.missing_terms),
                ]
            )

        if self.snippets:
            lines.extend(["", "## Sources"])
            for index, snippet in enumerate(self.snippets, start=1):
                source_line = (
                    f"{index}. `{snippet.path}` "
                    f"(lines {snippet.line_start}-{snippet.line_end}, score {snippet.score:.2f})"
                )
                lines.append(source_line)

                preview = snippet.text.strip().replace("\n", " ")
                if len(preview) > 220:
                    preview = preview[:217].rstrip() + "..."
                lines.append(f"   - {preview}")

        return "\n".join(lines).strip() + "\n"


class SuperPhase2KnowledgeExpert:
    """
    Local source-aware knowledge engine.

    Main responsibilities:
    1. Read supported local files safely.
    2. Build a searchable in-memory index.
    3. Retrieve the best source snippets for a question.
    4. Create a grounded extractive answer with citations.
    """

    def __init__(self, index_path: Path | str = DEFAULT_INDEX_PATH) -> None:
        self.index_path = Path(index_path)
        self.documents: list[KnowledgeDocument] = []

    def index_paths(self, paths: Iterable[Path | str]) -> list[KnowledgeDocument]:
        """
        Index a mixture of files and folders.

        Folders are scanned recursively. Unsupported, oversized, hidden, or unreadable
        files are skipped safely.
        """
        documents: list[KnowledgeDocument] = []
        seen_paths: set[Path] = set()

        for raw_path in paths:
            path = Path(raw_path).expanduser().resolve()

            for file_path in self._iter_supported_files(path):
                resolved_file = file_path.resolve()

                if resolved_file in seen_paths:
                    continue

                seen_paths.add(resolved_file)
                document = self._read_document(resolved_file)

                if document is not None:
                    documents.append(document)

        self.documents = sorted(documents, key=lambda document: document.path.lower())
        return self.documents

    def save_index(self) -> Path:
        """Save the current index as JSON so it can be reused later."""
        self.index_path.parent.mkdir(parents=True, exist_ok=True)

        payload = {
            "version": 1,
            "document_count": len(self.documents),
            "documents": [asdict(document) for document in self.documents],
        }

        self.index_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

        return self.index_path

    def load_index(self) -> list[KnowledgeDocument]:
        """Load a previously saved index from disk."""
        if not self.index_path.exists():
            self.documents = []
            return self.documents

        payload = json.loads(self.index_path.read_text(encoding="utf-8"))
        self.documents = [
            KnowledgeDocument(**item)
            for item in payload.get("documents", [])
        ]

        return self.documents

    def search(self, question: str, top_k: int = 5) -> list[KnowledgeSnippet]:
        """Return the most relevant local snippets for a question."""
        if not self.documents:
            self.load_index()

        query_terms = _important_terms(question)

        if not query_terms:
            return []

        snippets: list[KnowledgeSnippet] = []

        for document in self.documents:
            best_snippet = self._best_snippet_for_document(
                document=document,
                query_terms=query_terms,
                original_question=question,
            )

            if best_snippet is not None:
                snippets.append(best_snippet)

        snippets.sort(key=lambda snippet: (-snippet.score, snippet.path, snippet.line_start))
        return snippets[: max(1, top_k)]

    def answer(self, question: str, top_k: int = 5) -> KnowledgeAnswer:
        """
        Answer a question using only indexed local sources.

        This is intentionally extractive. That means it does not invent facts.
        It finds the best matching source passages and turns them into a readable answer.
        """
        snippets = self.search(question=question, top_k=top_k)
        query_terms = _important_terms(question)

        if not snippets:
            return KnowledgeAnswer(
                question=question,
                answer=(
                    "I could not find a grounded answer in the current Super Phase 2 "
                    "knowledge index. Add or re-index relevant files, then ask again."
                ),
                confidence="low",
                snippets=[],
                missing_terms=query_terms,
            )

        matched_terms = {
            term
            for snippet in snippets
            for term in snippet.matched_terms
        }

        missing_terms = [
            term
            for term in query_terms
            if term not in matched_terms
        ]

        confidence = _confidence_label(
            matched_count=len(matched_terms),
            query_count=len(query_terms),
            best_score=snippets[0].score,
        )

        answer_lines = [
            "Based on the indexed local knowledge, the most relevant information is:",
            "",
        ]

        for index, snippet in enumerate(snippets, start=1):
            clean_text = _clean_snippet_text(snippet.text)

            answer_lines.append(
                f"{index}. {clean_text} "
                f"Source: `{snippet.path}` lines {snippet.line_start}-{snippet.line_end}."
            )

        return KnowledgeAnswer(
            question=question,
            answer="\n".join(answer_lines).strip(),
            confidence=confidence,
            snippets=snippets,
            missing_terms=missing_terms,
        )

    def _iter_supported_files(self, path: Path) -> Iterable[Path]:
        if path.is_file():
            if self._is_supported_file(path):
                yield path
            return

        if not path.exists() or not path.is_dir():
            return

        for child in path.rglob("*"):
            if self._is_supported_file(child):
                yield child

    def _is_supported_file(self, path: Path) -> bool:
        if not path.is_file():
            return False

        if any(part.startswith(".") for part in path.parts):
            return False

        if path.suffix.lower() not in SUPPORTED_TEXT_EXTENSIONS:
            return False

        try:
            if path.stat().st_size > MAX_FILE_SIZE_BYTES:
                return False
        except OSError:
            return False

        return True

    def _read_document(self, path: Path) -> KnowledgeDocument | None:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None

        cleaned_text = text.strip()

        if not cleaned_text:
            return None

        return KnowledgeDocument(
            path=str(path),
            title=path.name,
            source_type=path.suffix.lower().lstrip("."),
            text=cleaned_text,
            line_count=max(1, cleaned_text.count("\n") + 1),
        )

    def _best_snippet_for_document(
        self,
        document: KnowledgeDocument,
        query_terms: list[str],
        original_question: str,
    ) -> KnowledgeSnippet | None:
        lines = document.text.splitlines() or [document.text]
        windows = _line_windows(lines, window_size=5)
        best: KnowledgeSnippet | None = None

        for line_start, line_end, text in windows:
            score, matched_terms = _score_text(
                text=text,
                query_terms=query_terms,
                original_question=original_question,
            )

            if score <= 0:
                continue

            candidate = KnowledgeSnippet(
                path=document.path,
                title=document.title,
                source_type=document.source_type,
                score=score,
                line_start=line_start,
                line_end=line_end,
                text=text.strip(),
                matched_terms=matched_terms,
            )

            if best is None or candidate.score > best.score:
                best = candidate

        return best


def index_local_knowledge(
    paths: Iterable[Path | str],
    index_path: Path | str = DEFAULT_INDEX_PATH,
) -> Path:
    """Convenience function used by scripts and future UI integration."""
    expert = SuperPhase2KnowledgeExpert(index_path=index_path)
    expert.index_paths(paths)
    return expert.save_index()


def ask_local_knowledge(
    question: str,
    index_path: Path | str = DEFAULT_INDEX_PATH,
    top_k: int = 5,
) -> KnowledgeAnswer:
    """Convenience function for asking a question against the saved index."""
    expert = SuperPhase2KnowledgeExpert(index_path=index_path)
    expert.load_index()
    return expert.answer(question=question, top_k=top_k)


def _important_terms(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9_][a-zA-Z0-9_\-]{1,}", text.lower())

    unique_terms: list[str] = []
    seen: set[str] = set()

    for word in words:
        normalized = word.strip("-_")

        if not normalized or normalized in STOP_WORDS:
            continue

        if normalized not in seen:
            seen.add(normalized)
            unique_terms.append(normalized)

    return unique_terms


def _score_text(
    text: str,
    query_terms: list[str],
    original_question: str,
) -> tuple[float, list[str]]:
    normalized_text = text.lower()
    text_terms = _important_terms(normalized_text)

    if not text_terms:
        return 0.0, []

    text_term_counts: dict[str, int] = {}

    for term in text_terms:
        text_term_counts[term] = text_term_counts.get(term, 0) + 1

    matched_terms = [
        term
        for term in query_terms
        if term in text_term_counts
    ]

    if not matched_terms:
        return 0.0, []

    coverage = len(matched_terms) / max(1, len(query_terms))
    frequency = sum(1 + math.log(text_term_counts[term]) for term in matched_terms)

    phrase_bonus = 0.0

    question_phrase = " ".join(query_terms[:4])
    if len(question_phrase) > 5 and question_phrase in normalized_text:
        phrase_bonus += 2.0

    original_question_clean = original_question.lower().strip()
    if original_question_clean and original_question_clean in normalized_text:
        phrase_bonus += 3.0

    score = (coverage * 10.0) + frequency + phrase_bonus

    return round(score, 4), matched_terms


def _line_windows(lines: list[str], window_size: int) -> Iterable[tuple[int, int, str]]:
    if not lines:
        return

    if len(lines) <= window_size:
        yield 1, len(lines), "\n".join(lines)
        return

    step = max(1, window_size - 2)

    for start_index in range(0, len(lines), step):
        end_index = min(len(lines), start_index + window_size)

        yield start_index + 1, end_index, "\n".join(lines[start_index:end_index])

        if end_index == len(lines):
            break


def _clean_snippet_text(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()

    if len(cleaned) > 380:
        cleaned = cleaned[:377].rstrip() + "..."

    return cleaned


def _confidence_label(
    matched_count: int,
    query_count: int,
    best_score: float,
) -> str:
    if query_count == 0:
        return "low"

    coverage = matched_count / query_count

    if coverage >= 0.75 and best_score >= 8:
        return "high"

    if coverage >= 0.4 and best_score >= 4:
        return "medium"

    return "low"
