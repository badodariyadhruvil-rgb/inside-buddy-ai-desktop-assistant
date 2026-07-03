from app.context_builder import ContextBuilder


def test_context_builder_builds_context_with_source_information():
    search_results = [
        {
            "text": "Inside Buddy can read local files.",
            "source": "data/sample.txt",
            "metadata": {
                "file_name": "sample.txt",
                "source_label": "Full file",
                "chunk_index": 1,
                "score": 2,
            },
        }
    ]

    builder = ContextBuilder(max_context_chunks=1)

    result = builder.build_context(search_results)

    assert "Inside Buddy can read local files." in result["context"]
    assert "[Source 1:" in result["context"]
    assert "sample.txt" in result["context"]
    assert len(result["citations"]) == 1


def test_context_builder_limits_number_of_chunks():
    search_results = [
        {
            "text": "Chunk one.",
            "source": "one.txt",
        },
        {
            "text": "Chunk two.",
            "source": "two.txt",
        },
    ]

    builder = ContextBuilder(max_context_chunks=1)

    result = builder.build_context(search_results)

    assert "Chunk one." in result["context"]
    assert "Chunk two." not in result["context"]
    assert len(result["selected_results"]) == 1


def test_context_builder_limits_total_context_characters():
    search_results = [
        {
            "text": "A" * 1000,
            "source": "long.txt",
        }
    ]

    builder = ContextBuilder(
        max_context_chunks=1,
        max_total_characters=100,
    )

    result = builder.build_context(search_results)

    assert len(result["context"]) <= 103
    assert "..." in result["context"]