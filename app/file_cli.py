from app.file_manager import FileManager


def main() -> None:
    """
    Small command-line interface for testing Phase 3 file search.
    """

    print("Inside Buddy - File Search")
    print("----------------------------------------")

    folder_path = input("Enter folder path to search: ").strip()
    query = input("Enter file name search text, or press Enter to skip: ").strip()
    extension = input("Enter extension filter like pdf, txt, py, or press Enter to skip: ").strip()

    recursive_input = input("Search subfolders too? yes/no [yes]: ").strip().lower()
    recursive = recursive_input != "no"

    file_manager = FileManager()

    try:
        results = file_manager.search_files(
            folder_path=folder_path,
            query=query,
            extension=extension or None,
            recursive=recursive,
        )
    except (FileNotFoundError, NotADirectoryError) as error:
        print(f"Error: {error}")
        return

    print()
    print("Search Results")
    print("----------------------------------------")
    print(f"Files found: {len(results)}")
    print("----------------------------------------")

    if not results:
        print("No matching files found.")
        return

    for index, result in enumerate(results, start=1):
        print(f"{index}. {result.name}")
        print(f"   Path: {result.path}")
        print(f"   Extension: {result.extension or 'No extension'}")
        print(f"   Size: {result.size_bytes} bytes")
        print(f"   Modified: {result.modified_at}")
        print()


if __name__ == "__main__":
    main()