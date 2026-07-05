from pathlib import Path

from app.universal_file_intake import (
    answer_question_from_chunks,
    extract_file,
    extract_search_terms,
    intake_files,
    load_index,
    search_chunks,
)


def test_extract_search_terms_adds_expiry_synonyms():
    terms = extract_search_terms("what is the expiration date of my passport?")

    assert "expiration" in terms
    assert "expiry" in terms
    assert "valid" in terms


def test_extract_text_file_success(tmp_path):
    file_path = tmp_path / "passport_notes.txt"
    file_path.write_text(
        "Passport Information\nDate of Expiry: 15/08/2030\n",
        encoding="utf-8",
    )

    result = extract_file(file_path)

    assert result.success is True
    assert "Passport Information" in result.text
    assert len(result.chunks) >= 1


def test_intake_files_saves_index(tmp_path):
    file_path = tmp_path / "passport_notes.txt"
    index_path = tmp_path / "index.json"

    file_path.write_text(
        "Passport Information\nDate of Expiry: 15/08/2030\n",
        encoding="utf-8",
    )

    results, chunks = intake_files(
        paths=[file_path],
        index_path=index_path,
    )

    loaded_chunks = load_index(index_path)

    assert len(results) == 1
    assert results[0].success is True
    assert len(chunks) >= 1
    assert len(loaded_chunks) == len(chunks)


def test_search_chunks_finds_passport_expiry(tmp_path):
    file_path = tmp_path / "passport_notes.txt"
    file_path.write_text(
        "Passport Information\nDate of Expiry: 15/08/2030\n",
        encoding="utf-8",
    )

    result = extract_file(file_path)
    hits = search_chunks(
        question="what is the expiration date of my passport?",
        chunks=result.chunks,
    )

    assert len(hits) >= 1
    assert hits[0].source_name == "passport_notes.txt"


def test_answer_question_extracts_expiry_date(tmp_path):
    file_path = tmp_path / "passport_notes.txt"
    file_path.write_text(
        "Passport Information\nDate of Expiry: 15/08/2030\n",
        encoding="utf-8",
    )

    result = extract_file(file_path)

    answer = answer_question_from_chunks(
        question="what is the expiration date of my passport?",
        chunks=result.chunks,
    )

    assert "15/08/2030" in answer.answer
    assert len(answer.hits) >= 1


def test_unsupported_file_is_reported(tmp_path):
    file_path = tmp_path / "video.mp4"
    file_path.write_bytes(b"not a real video")

    result = extract_file(file_path)

    assert result.success is False
    assert "Unsupported" in result.error
