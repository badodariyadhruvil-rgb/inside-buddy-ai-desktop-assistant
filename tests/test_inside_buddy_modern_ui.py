from scripts.inside_buddy_modern_ui import (
    build_assistant_reply,
    detect_action_request,
    extract_possible_file_names,
)


def test_extract_possible_file_names_from_message():
    message = "Delete old_notes.txt and research_summary.pdf please"
    result = extract_possible_file_names(message)

    assert "old_notes.txt" in result
    assert "research_summary.pdf" in result


def test_detect_delete_action_request():
    action = detect_action_request("Delete old_notes.txt")

    assert action is not None
    assert action.action_name == "Delete files"
    assert action.risk_level == "High"
    assert "old_notes.txt" in action.items


def test_search_only_mode_returns_citations():
    reply = build_assistant_reply(
        user_message="Search source citations",
        mode="Search Only",
    )

    assert reply.action_request is None
    assert len(reply.citations) >= 1
    assert reply.citations[0].title.endswith(".md")


def test_document_studio_mode_returns_document_reply():
    reply = build_assistant_reply(
        user_message="Create a report",
        mode="Document Studio",
    )

    assert "Document Studio" in reply.text
    assert len(reply.citations) == 1


def test_safe_action_reply_contains_action_card_data():
    reply = build_assistant_reply(
        user_message="Delete duplicate_notes.txt",
        mode="Chat",
    )

    assert reply.action_request is not None
    assert reply.action_request.action_name == "Delete files"


def test_search_selected_folder_finds_text_file(tmp_path):
    from scripts.inside_buddy_modern_ui import search_selected_folder

    folder = tmp_path / "docs"
    folder.mkdir()

    file_path = folder / "passport_notes.txt"
    file_path.write_text(
        "Passport document\\nDate of Expiry: 15/08/2030\\n",
        encoding="utf-8",
    )

    hits = search_selected_folder(
        question="what is the expiration date of my passport",
        folder_path=folder,
    )

    assert len(hits) >= 1
    assert hits[0].title == "passport_notes.txt"


def test_extract_candidate_expiry_date_from_folder_hit(tmp_path):
    from scripts.inside_buddy_modern_ui import (
        extract_candidate_expiry_date,
        search_selected_folder,
    )

    folder = tmp_path / "docs"
    folder.mkdir()

    file_path = folder / "passport_notes.txt"
    file_path.write_text(
        "Passport document\\nDate of Expiry: 15/08/2030\\n",
        encoding="utf-8",
    )

    hits = search_selected_folder(
        question="what is the expiration date of my passport",
        folder_path=folder,
    )

    candidate = extract_candidate_expiry_date(
        question="what is the expiration date of my passport",
        hits=hits,
    )

    assert candidate == "15/08/2030"
