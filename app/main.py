from app.document_reader import read_document


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant reads supported local documents:
    - text files
    - Markdown files
    - Word files
    - CSV files
    - Excel files

    The PDF reader is already supported in document_reader.py.
    Use only non-sensitive PDF files for testing.
    """
    print("Inside Buddy is starting...")

    sample_files = [
        "data/sample.txt",
        "data/sample.md",
        "data/sample.docx",
        "data/sample.csv",
        "data/sample.xlsx",
    ]

    for sample_file_path in sample_files:
        file_content = read_document(sample_file_path)

        print(f"\nReading file: {sample_file_path}")
        print("-" * 40)
        print(file_content)
        print("-" * 40)


if __name__ == "__main__":
    start_assistant()