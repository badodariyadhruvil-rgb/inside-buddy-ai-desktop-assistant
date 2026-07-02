from app.document_reader import read_document


def test_read_text_file(tmp_path):
    file_path = tmp_path / "sample.txt"
    file_path.write_text("Inside Buddy test file", encoding="utf-8")

    documents = read_document(str(file_path))

    assert len(documents) == 1
    assert documents[0].file_name == "sample.txt"
    assert "Inside Buddy" in documents[0].content
