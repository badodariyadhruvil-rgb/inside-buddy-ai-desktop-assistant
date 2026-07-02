from app.knowledge_index import build_knowledge_index, load_chunks_from_json


def test_build_and_load_knowledge_index(tmp_path):
    data_folder = tmp_path / "data"
    data_folder.mkdir()

    note_file = data_folder / "note.txt"
    note_file.write_text("Inside Buddy can build an index.", encoding="utf-8")

    index_path = tmp_path / "storage" / "knowledge_index.json"

    result = build_knowledge_index(
        source_path=str(data_folder),
        source_type="folder",
        output_path=str(index_path),
        chunk_size=100,
        chunk_overlap=20,
    )

    chunks = load_chunks_from_json(str(index_path))

    assert result.total_chunks == len(chunks)
    assert len(chunks) >= 1
