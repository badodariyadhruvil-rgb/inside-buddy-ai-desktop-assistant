from __future__ import annotations

from app.file_manager import FileManager, TEXT_PREVIEW_EXTENSIONS


def main() -> None:
    """
    Command-line interface for Phase 3 file-management features.
    """

    file_manager = FileManager()

    while True:
        print()
        print("Inside Buddy - File Management")
        print("----------------------------------------")
        print("1. Search files")
        print("2. Preview a text-based file")
        print("3. Rename a file")
        print("4. Copy a file")
        print("5. Move a file")
        print("6. Create a folder")
        print("7. Organize folder by file type")
        print("8. Move file to Trash")
        print("9. Exit")
        print("----------------------------------------")

        choice = input("Enter choice 1-9: ").strip()

        if choice == "1":
            run_file_search(file_manager)
        elif choice == "2":
            run_file_preview(file_manager)
        elif choice == "3":
            run_rename_file(file_manager)
        elif choice == "4":
            run_copy_file(file_manager)
        elif choice == "5":
            run_move_file(file_manager)
        elif choice == "6":
            run_create_folder(file_manager)
        elif choice == "7":
            run_organize_folder(file_manager)
        elif choice == "8":
            run_move_to_trash(file_manager)
        elif choice == "9":
            print("Exiting file management.")
            break
        else:
            print("Invalid choice. Please enter a number from 1 to 9.")


def run_file_search(file_manager: FileManager) -> None:
    """
    Search files inside a folder.
    """

    print()
    print("File Search")
    print("----------------------------------------")

    folder_path = input("Enter folder path to search: ").strip()
    query = input("Enter file name search text, or press Enter to skip: ").strip()
    extension = input(
        "Enter extension filter like pdf, txt, py, or press Enter to skip: "
    ).strip()

    recursive_input = input("Search subfolders too? yes/no [yes]: ").strip().lower()
    recursive = recursive_input != "no"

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
        print(f"   Size: {result.size_human} ({result.size_bytes} bytes)")
        print(f"   Modified: {result.modified_at}")
        print()


def run_file_preview(file_manager: FileManager) -> None:
    """
    Preview a safe text-based file.
    """

    print()
    print("File Preview")
    print("----------------------------------------")
    print("Supported preview types:")
    print(", ".join(sorted(TEXT_PREVIEW_EXTENSIONS)))
    print("----------------------------------------")

    file_path = input("Enter file path to preview: ").strip()
    max_characters_input = input("Maximum characters to preview [1000]: ").strip()

    if max_characters_input:
        try:
            max_characters = int(max_characters_input)
        except ValueError:
            print("Error: Maximum characters must be a number.")
            return
    else:
        max_characters = 1000

    try:
        preview = file_manager.preview_file(
            file_path=file_path,
            max_characters=max_characters,
        )
    except (FileNotFoundError, IsADirectoryError, ValueError) as error:
        print(f"Error: {error}")
        return

    print()
    print("Preview Result")
    print("----------------------------------------")
    print(f"Name: {preview.name}")
    print(f"Path: {preview.path}")
    print(f"Extension: {preview.extension}")
    print(f"Size: {preview.size_human} ({preview.size_bytes} bytes)")
    print(f"Modified: {preview.modified_at}")
    print(f"Characters shown: {len(preview.preview_text)}")
    print(f"Truncated: {'yes' if preview.truncated else 'no'}")
    print("----------------------------------------")
    print(preview.preview_text)
    print("----------------------------------------")


def run_rename_file(file_manager: FileManager) -> None:
    """
    Rename a file with confirmation.
    """

    print()
    print("Rename File")
    print("----------------------------------------")

    file_path = input("Enter file path to rename: ").strip()
    new_name = input("Enter new file name only: ").strip()

    if not confirm_action("Rename this file?"):
        print("Rename cancelled.")
        return

    try:
        result = file_manager.rename_file(
            file_path=file_path,
            new_name=new_name,
            create_backup=True,
        )
    except (FileNotFoundError, IsADirectoryError, FileExistsError, ValueError) as error:
        print(f"Error: {error}")
        return

    print_operation_result(result)


def run_copy_file(file_manager: FileManager) -> None:
    """
    Copy a file with confirmation.
    """

    print()
    print("Copy File")
    print("----------------------------------------")

    source_path = input("Enter source file path: ").strip()
    destination_folder = input("Enter destination folder path: ").strip()
    new_name = input("Enter new file name, or press Enter to keep same name: ").strip()

    if not confirm_action("Copy this file?"):
        print("Copy cancelled.")
        return

    try:
        result = file_manager.copy_file(
            source_path=source_path,
            destination_folder=destination_folder,
            new_name=new_name or None,
            overwrite=False,
        )
    except (
        FileNotFoundError,
        IsADirectoryError,
        NotADirectoryError,
        FileExistsError,
        ValueError,
    ) as error:
        print(f"Error: {error}")
        return

    print_operation_result(result)


def run_move_file(file_manager: FileManager) -> None:
    """
    Move a file with confirmation.
    """

    print()
    print("Move File")
    print("----------------------------------------")

    source_path = input("Enter source file path: ").strip()
    destination_folder = input("Enter destination folder path: ").strip()
    new_name = input("Enter new file name, or press Enter to keep same name: ").strip()

    if not confirm_action("Move this file? A backup will be created first."):
        print("Move cancelled.")
        return

    try:
        result = file_manager.move_file(
            source_path=source_path,
            destination_folder=destination_folder,
            new_name=new_name or None,
            create_backup=True,
        )
    except (
        FileNotFoundError,
        IsADirectoryError,
        NotADirectoryError,
        FileExistsError,
        ValueError,
    ) as error:
        print(f"Error: {error}")
        return

    print_operation_result(result)


def run_create_folder(file_manager: FileManager) -> None:
    """
    Create a folder.
    """

    print()
    print("Create Folder")
    print("----------------------------------------")

    folder_path = input("Enter folder path to create: ").strip()

    if not confirm_action("Create this folder?"):
        print("Create folder cancelled.")
        return

    try:
        result = file_manager.create_folder(folder_path=folder_path)
    except (NotADirectoryError, ValueError) as error:
        print(f"Error: {error}")
        return

    print_operation_result(result)


def run_organize_folder(file_manager: FileManager) -> None:
    """
    Organize a folder by file type.
    """

    print()
    print("Organize Folder by File Type")
    print("----------------------------------------")
    print("This will move top-level files into category folders.")
    print("Hidden files like .DS_Store will be skipped.")
    print("Backups will be created first.")
    print("----------------------------------------")

    folder_path = input("Enter folder path to organize: ").strip()

    if not confirm_action("Organize this folder now?"):
        print("Organize cancelled.")
        return

    try:
        result = file_manager.organize_folder_by_type(
            folder_path=folder_path,
            create_backup=True,
            dry_run=False,
        )
    except (FileNotFoundError, NotADirectoryError, ValueError) as error:
        print(f"Error: {error}")
        return

    print()
    print("Organization Result")
    print("----------------------------------------")
    print(f"Source folder: {result.source_folder}")
    print(f"Files moved: {result.files_moved}")
    print(f"Folders created: {len(result.folders_created)}")
    print(f"Message: {result.message}")
    print("----------------------------------------")

    for action in result.actions:
        print(f"- {action.source_path}")
        print(f"  -> {action.destination_path}")


def run_move_to_trash(file_manager: FileManager) -> None:
    """
    Move a file to Trash with confirmation.
    """

    print()
    print("Move File to Trash")
    print("----------------------------------------")
    print("This will move the file to macOS Trash, not permanently delete it.")
    print("A backup will be created first.")
    print("----------------------------------------")

    file_path = input("Enter file path to move to Trash: ").strip()

    if not confirm_action("Move this file to Trash?"):
        print("Trash operation cancelled.")
        return

    try:
        result = file_manager.move_file_to_trash(
            file_path=file_path,
            create_backup=True,
        )
    except (FileNotFoundError, IsADirectoryError, RuntimeError) as error:
        print(f"Error: {error}")
        return

    print_operation_result(result)


def confirm_action(message: str) -> bool:
    """
    Ask user for confirmation before a risky operation.
    """

    answer = input(f"{message} Type yes to continue: ").strip().lower()

    return answer == "yes"


def print_operation_result(result) -> None:
    """
    Print a file operation result consistently.
    """

    print()
    print("Operation Result")
    print("----------------------------------------")
    print(f"Action: {result.action}")
    print(f"Success: {'yes' if result.success else 'no'}")
    print(f"Source: {result.source_path}")
    print(f"Destination: {result.destination_path}")
    print(f"Backup: {result.backup_path}")
    print(f"Message: {result.message}")
    print("----------------------------------------")


if __name__ == "__main__":
    main()