from dataclasses import dataclass

from app.text_chunker import TextChunk


@dataclass
class SearchResult:
    """
    Represents one search result from the knowledge index.

    Attributes:
        chunk: The matched text chunk.
        score: Number of query terms matched in the chunk.
    """
    chunk: TextChunk
    score: int


def normalize_text(text: str) -> str:
    """
    Normalize text for simple keyword matching.

    Args:
        text: Input text.

    Returns:
        Lowercase stripped text.
    """
    return text.lower().strip()


def split_query_into_terms(query: str) -> list[str]:
    """
    Split a search query into individual searchable terms.

    Args:
        query: User search query.

    Returns:
        A list of lowercase query terms.
    """
    normalized_query = normalize_text(query)

    return [
        term
        for term in normalized_query.split()
        if term
    ]


def score_chunk(
    chunk: TextChunk,
    query_terms: list[str],
) -> int:
    """
    Score a chunk based on how many query terms appear in it.

    Args:
        chunk: TextChunk object.
        query_terms: Search terms from the query.

    Returns:
        Match score.
    """
    searchable_text = normalize_text(
        " ".join(
            [
                chunk.content,
                chunk.file_name,
                chunk.file_extension,
                chunk.source_label,
            ]
        )
    )

    score = 0

    for term in query_terms:
        if term in searchable_text:
            score += 1

    return score


def search_chunks(
    chunks: list[TextChunk],
    query: str,
    top_k: int = 5,
) -> list[SearchResult]:
    """
    Search text chunks using simple keyword scoring.

    Args:
        chunks: List of TextChunk objects.
        query: User search query.
        top_k: Maximum number of results to return.

    Returns:
        Search results sorted by score, highest first.
    """
    if top_k <= 0:
        raise ValueError("top_k must be greater than 0")

    query_terms = split_query_into_terms(query)

    if not query_terms:
        return []

    results: list[SearchResult] = []

    for chunk in chunks:
        score = score_chunk(
            chunk=chunk,
            query_terms=query_terms,
        )

        if score > 0:
            results.append(
                SearchResult(
                    chunk=chunk,
                    score=score,
                )
            )

    return sorted(
        results,
        key=lambda result: result.score,
        reverse=True,
    )[:top_k]