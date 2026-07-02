from app.search_engine import search_chunks
from app.text_chunker import TextChunk


def test_search_chunks_finds_matching_content():
    chunk = TextChunk(
        chunk_id="test::chunk-1",
        file_path="data/test.md",
        file_name="test.md",
        file_extension=".md",
        source_label="Full file",
        chunk_index=1,
        content="ROS2 is useful for robotics projects.",
    )

    results = search_chunks([chunk], "robotics", top_k=5)

    assert len(results) == 1
    assert results[0].score > 0
