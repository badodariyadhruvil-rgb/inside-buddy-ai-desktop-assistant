from scripts.inside_buddy_modern_ui import build_reply_from_intake_index
from app.universal_file_intake import intake_files


def test_modern_ui_builds_answer_from_intake_index(tmp_path):
    file_path = tmp_path / "passport_notes.txt"
    index_path = tmp_path / "ui_index.json"

    file_path.write_text(
        "Passport Information\nDate of Expiry: 15/08/2030\n",
        encoding="utf-8",
    )

    intake_files(
        paths=[file_path],
        index_path=index_path,
    )

    reply = build_reply_from_intake_index(
        user_message="what is the expiration date of my passport?",
        index_path=index_path,
    )

    assert "15/08/2030" in reply.text
    assert len(reply.citations) >= 1
    assert reply.citations[0].title.startswith("passport_notes.txt")
