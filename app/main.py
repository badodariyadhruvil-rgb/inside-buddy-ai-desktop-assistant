from app.document_reader import read_text_file


def start_assistant() -> None:
    """
    Start the Inside Buddy assistant.

    For this milestone, the assistant reads a sample text file.
    Later, this startup flow will connect document reading, indexing,
    search, RAG, memory, voice, and automation.
    """
    print("Inside Buddy is starting...")

    sample_file_path = "data/sample.txt"
    file_content = read_text_file(sample_file_path)

    print("\nFile content:")
    print("-" * 40)
    print(file_content)
    print("-" * 40)


if __name__ == "__main__":
    start_assistant()