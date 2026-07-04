from pathlib import Path
import sys


PROJECT_ROOT = Path(__file__).resolve().parents[1]

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from app.super_phase_2_knowledge_expert import (  # noqa: E402
    SuperPhase2KnowledgeExpert,
    ask_local_knowledge,
    index_local_knowledge,
)


def test_indexes_supported_files_recursively(tmp_path: Path) -> None:
    docs = tmp_path / "docs"
    nested = docs / "nested"
    nested.mkdir(parents=True)

    (docs / "overview.md").write_text(
        "Inside Buddy can read local documents.",
        encoding="utf-8",
    )

    (nested / "rag.txt").write_text(
        "RAG answers cite the source document.",
        encoding="utf-8",
    )

    (docs / "image.png").write_bytes(b"not indexed")

    expert = SuperPhase2KnowledgeExpert(index_path=tmp_path / "index.json")
    documents = expert.index_paths([docs])

    assert len(documents) == 2
    assert {document.title for document in documents} == {"overview.md", "rag.txt"}


def test_search_returns_relevant_source_snippet(tmp_path: Path) -> None:
    source = tmp_path / "notes.md"

    source.write_text(
        "Phase 1 builds the local knowledge base.\n"
        "Phase 2 answers questions using RAG and source citations.\n"
        "Phase 3 manages files safely.\n",
        encoding="utf-8",
    )

    expert = SuperPhase2KnowledgeExpert(index_path=tmp_path / "index.json")
    expert.index_paths([source])

    results = expert.search("How does phase 2 answer questions?", top_k=3)

    assert results
    assert results[0].path == str(source.resolve())
    assert "Phase 2 answers questions" in results[0].text
    assert "phase" in results[0].matched_terms


def test_answer_is_grounded_and_contains_sources(tmp_path: Path) -> None:
    source = tmp_path / "assistant.txt"

    source.write_text(
        "Inside Buddy voice assistant supports speech to text and text to speech.",
        encoding="utf-8",
    )

    expert = SuperPhase2KnowledgeExpert(index_path=tmp_path / "index.json")
    expert.index_paths([source])

    answer = expert.answer("What does the voice assistant support?")
    markdown = answer.to_markdown()

    assert "speech to text" in markdown
    assert str(source.resolve()) in markdown
    assert answer.confidence in {"medium", "high"}


def test_save_and_load_index(tmp_path: Path) -> None:
    source = tmp_path / "memory.md"

    source.write_text(
        "Memory stores user preferences and recent commands.",
        encoding="utf-8",
    )

    index_path = tmp_path / "storage" / "knowledge.json"

    first_expert = SuperPhase2KnowledgeExpert(index_path=index_path)
    first_expert.index_paths([source])
    first_expert.save_index()

    second_expert = SuperPhase2KnowledgeExpert(index_path=index_path)
    loaded_documents = second_expert.load_index()

    assert len(loaded_documents) == 1
    assert loaded_documents[0].title == "memory.md"


def test_no_match_returns_low_confidence_answer(tmp_path: Path) -> None:
    source = tmp_path / "notes.txt"

    source.write_text(
        "This file only talks about apples and bananas.",
        encoding="utf-8",
    )

    expert = SuperPhase2KnowledgeExpert(index_path=tmp_path / "index.json")
    expert.index_paths([source])

    answer = expert.answer("Explain robot localization")

    assert answer.confidence == "low"
    assert not answer.snippets
    assert "could not find" in answer.answer.lower()


def test_convenience_functions_index_and_ask(tmp_path: Path) -> None:
    source = tmp_path / "automation.md"

    source.write_text(
        "Computer automation can open approved applications safely.",
        encoding="utf-8",
    )

    index_path = tmp_path / "index.json"

    saved_path = index_local_knowledge([source], index_path=index_path)
    answer = ask_local_knowledge(
        "What can computer automation open?",
        index_path=saved_path,
    )

    assert saved_path.exists()
    assert "approved applications" in answer.to_markdown()
