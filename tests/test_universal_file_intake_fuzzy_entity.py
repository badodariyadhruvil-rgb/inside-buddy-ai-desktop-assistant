from app.universal_file_intake import (
    ExtractedChunk,
    answer_question_from_chunks,
    detect_question_entity,
)


def test_detect_question_entity_understands_passport_typos_and_case():
    assert detect_question_entity("passport expiry date") == "passport"
    assert detect_question_entity("Passport expiry date") == "passport"
    assert detect_question_entity("PASSPORT expiry date") == "passport"
    assert detect_question_entity("passpoer expiry date") == "passport"
    assert detect_question_entity("pasport expiry date") == "passport"


def test_single_passport_file_with_typo_question_finds_expiry():
    chunks = [
        ExtractedChunk(
            source_path="/tmp/Passport.pdf",
            source_name="Passport.pdf",
            file_type="pdf",
            chunk_index=0,
            text="Passport document. Date of Expiry: 15/08/2030.",
            page_number=1,
        ),
        ExtractedChunk(
            source_path="/tmp/10th marksheet.pdf",
            source_name="10th marksheet.pdf",
            file_type="pdf",
            chunk_index=0,
            text="School result. Exam date: 01-05-2023.",
            page_number=2,
        ),
    ]

    answer = answer_question_from_chunks(
        question="can you tell me my passpoer expresion date?",
        chunks=chunks,
    )

    assert "15/08/2030" in answer.answer
    assert "01-05-2023" not in answer.answer


def test_multiple_passport_files_asks_user_to_choose():
    chunks = [
        ExtractedChunk(
            source_path="/tmp/Old Passport.pdf",
            source_name="Old Passport.pdf",
            file_type="pdf",
            chunk_index=0,
            text="Passport document. Date of Expiry: 01/01/2020.",
            page_number=1,
        ),
        ExtractedChunk(
            source_path="/tmp/New Passport.pdf",
            source_name="New Passport.pdf",
            file_type="pdf",
            chunk_index=0,
            text="Passport document. Date of Expiry: 15/08/2030.",
            page_number=1,
        ),
    ]

    answer = answer_question_from_chunks(
        question="what is my passport expiry date?",
        chunks=chunks,
    )

    assert "I found 2 passport-related files" in answer.answer
    assert "Old Passport.pdf" in answer.answer
    assert "New Passport.pdf" in answer.answer
    assert "15/08/2030" not in answer.answer.splitlines()[0]


def test_multiple_passport_files_allows_user_to_choose_specific_file():
    chunks = [
        ExtractedChunk(
            source_path="/tmp/Old Passport.pdf",
            source_name="Old Passport.pdf",
            file_type="pdf",
            chunk_index=0,
            text="Passport document. Date of Expiry: 01/01/2020.",
            page_number=1,
        ),
        ExtractedChunk(
            source_path="/tmp/New Passport.pdf",
            source_name="New Passport.pdf",
            file_type="pdf",
            chunk_index=0,
            text="Passport document. Date of Expiry: 15/08/2030.",
            page_number=1,
        ),
    ]

    answer = answer_question_from_chunks(
        question="use New Passport.pdf and tell me the expiry date",
        chunks=chunks,
    )

    assert "15/08/2030" in answer.answer
    assert "01/01/2020" not in answer.answer
