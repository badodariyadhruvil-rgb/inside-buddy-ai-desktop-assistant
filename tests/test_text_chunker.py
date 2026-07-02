import pytest

from app.text_chunker import split_text_into_chunks


def test_split_text_into_chunks_creates_chunks():
    text = "A" * 1000
    chunks = split_text_into_chunks(text, chunk_size=300, chunk_overlap=50)

    assert len(chunks) > 1
    assert all(len(chunk) <= 300 for chunk in chunks)


def test_split_text_rejects_invalid_overlap():
    with pytest.raises(ValueError):
        split_text_into_chunks("hello", chunk_size=100, chunk_overlap=100)
