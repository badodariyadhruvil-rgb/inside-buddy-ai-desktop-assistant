from app.answer_engine import AnswerEngine


def test_answer_engine_returns_answer_with_sources():
    search_results = [
        {
            "text": "Inside Buddy is a desktop AI assistant that can read local documents.",
            "source": "project_plan.txt",
        },
        {
            "text": "It builds a searchable knowledge base from user-selected files.",
            "source": "knowledge_base.md",
        },
    ]

    engine = AnswerEngine(max_context_chunks=2)

    result = engine.answer_question(
        question="What is Inside Buddy?",
        search_results=search_results,
    )

    assert "Inside Buddy" in result["answer"]
    assert "project_plan.txt" in result["sources"]
    assert "knowledge_base.md" in result["sources"]
    assert len(result["used_chunks"]) == 2
    assert result["answer_mode"] == "extractive"


def test_answer_engine_handles_empty_results():
    engine = AnswerEngine()

    result = engine.answer_question(
        question="What is the project about?",
        search_results=[],
    )

    assert result["answer"] == "I could not find relevant information in the indexed documents."
    assert result["sources"] == []
    assert result["used_chunks"] == []
    assert result["answer_mode"] == "none"


def test_answer_engine_handles_empty_question():
    engine = AnswerEngine()

    result = engine.answer_question(
        question="",
        search_results=[],
    )

    assert result["answer"] == "Please enter a valid question."
    assert result["sources"] == []
    assert result["used_chunks"] == []
    assert result["answer_mode"] == "none"


def test_answer_engine_supports_content_key():
    search_results = [
        {
            "content": "This assistant can search through indexed files.",
            "source": "notes.md",
        }
    ]

    engine = AnswerEngine()

    result = engine.answer_question(
        question="What can the assistant do?",
        search_results=search_results,
    )

    assert "indexed files" in result["answer"]
    assert "notes.md" in result["sources"]


def test_answer_engine_supports_metadata_source():
    search_results = [
        {
            "text": "The knowledge base stores document chunks.",
            "metadata": {
                "source": "kb_design.txt",
            },
        }
    ]

    engine = AnswerEngine()

    result = engine.answer_question(
        question="What does the knowledge base store?",
        search_results=search_results,
    )

    assert "document chunks" in result["answer"]
    assert "kb_design.txt" in result["sources"]


def test_answer_engine_cleans_markdown_formatting():
    search_results = [
        {
            "text": "# Inside Buddy Markdown Test\n\n- reads files\n- searches documents",
            "source": "sample.md",
        }
    ]

    engine = AnswerEngine()

    result = engine.answer_question(
        question="What does the markdown say?",
        search_results=search_results,
    )

    assert "# Inside Buddy" not in result["answer"]
    assert "- reads files" not in result["answer"]
    assert "Inside Buddy Markdown Test" in result["answer"]
    assert "reads files" in result["answer"]
    assert "searches documents" in result["answer"]


def test_answer_engine_converts_simple_json_to_readable_text():
    search_results = [
        {
            "text": '{ "assistant_name": "Inside Buddy", "phase": 1, "feature": "knowledge base" }',
            "source": "settings.json",
        }
    ]

    engine = AnswerEngine()

    result = engine.answer_question(
        question="What is the assistant name?",
        search_results=search_results,
    )

    assert "assistant name is Inside Buddy" in result["answer"]
    assert "phase is 1" in result["answer"]
    assert "feature is knowledge base" in result["answer"]


def test_answer_engine_limits_long_text():
    long_text = "Inside Buddy " * 200

    search_results = [
        {
            "text": long_text,
            "source": "long_note.txt",
        }
    ]

    engine = AnswerEngine(max_chunk_characters=100)

    result = engine.answer_question(
        question="What is Inside Buddy?",
        search_results=search_results,
    )

    assert len(result["answer"]) < len(long_text)
    assert "..." in result["answer"]


def test_answer_engine_returns_citations():
    search_results = [
        {
            "text": "Inside Buddy can answer questions from local documents.",
            "source": "data/sample.txt",
            "metadata": {
                "file_name": "sample.txt",
                "source_label": "Full file",
                "chunk_index": 1,
                "score": 2,
            },
        }
    ]

    engine = AnswerEngine()

    result = engine.answer_question(
        question="What can Inside Buddy do?",
        search_results=search_results,
    )

    assert result["citations"]
    assert "sample.txt" in result["citations"][0]
    assert "Full file" in result["citations"][0]
    assert "Chunk 1" in result["citations"][0]