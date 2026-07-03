from __future__ import annotations

from pathlib import Path
from typing import Any, Callable
import importlib
import inspect
import json

from app.document_creation_menu import run_document_creation_menu


DEFAULT_DATA_DIR = Path("data")
DEFAULT_INDEX_PATH = Path("storage/knowledge_index.json")


def main() -> None:
    """
    Main entry point for Inside Buddy.

    Connected features:
    - Phase 1: Index a folder
    - Phase 1: Index a single file
    - Phase 1: Search after indexing
    - Phase 4: Document creation

    Important:
    This file avoids directly importing project classes such as DocumentReader
    or KnowledgeIndex because your current modules do not expose those exact
    class names.
    """

    print("Inside Buddy is starting...")

    while True:
        print("\nChoose mode:")
        print("1. Index a folder")
        print("2. Index a single file")
        print("3. Document creation")
        print("4. Exit")

        choice = input("\nEnter choice 1, 2, 3, or 4: ").strip()

        if choice == "1":
            folder_path = input(f"Enter folder path to index [{DEFAULT_DATA_DIR}]: ").strip()
            selected_folder = Path(folder_path) if folder_path else DEFAULT_DATA_DIR
            index_folder(selected_folder)

        elif choice == "2":
            file_path = input("Enter file path to index: ").strip()

            if not file_path:
                print("File path cannot be empty.")
                continue

            index_single_file(Path(file_path))

        elif choice == "3":
            run_document_creation_menu()

        elif choice == "4":
            print("Goodbye.")
            break

        else:
            print("Invalid choice. Please enter 1, 2, 3, or 4.")


def index_folder(folder_path: Path) -> None:
    """
    Index a folder using the existing knowledge_index module.

    This function calls your existing Phase 1 code dynamically.
    """

    if not folder_path.exists():
        print(f"Folder does not exist: {folder_path}")
        return

    if not folder_path.is_dir():
        print(f"Path is not a folder: {folder_path}")
        return

    try:
        summary = call_knowledge_index_for_folder(folder_path)
        print_index_summary(summary)
        run_search_loop()

    except Exception as error:
        print(f"Indexing failed: {error}")


def index_single_file(file_path: Path) -> None:
    """
    Index a single file using the existing knowledge_index module.

    This function calls your existing Phase 1 code dynamically.
    """

    if not file_path.exists():
        print(f"File does not exist: {file_path}")
        return

    if not file_path.is_file():
        print(f"Path is not a file: {file_path}")
        return

    try:
        summary = call_knowledge_index_for_file(file_path)
        print_index_summary(summary)
        run_search_loop()

    except Exception as error:
        print(f"Indexing failed: {error}")


def call_knowledge_index_for_folder(folder_path: Path) -> Any:
    """
    Find and call the correct folder-indexing function or class method.

    It tries common function names first, then common class method names.
    """

    knowledge_index_module = importlib.import_module("app.knowledge_index")

    function_names = [
        "build_from_folder",
        "build_knowledge_index_from_folder",
        "build_knowledge_index",
        "create_knowledge_index",
        "index_folder",
        "build_index_from_folder",
        "build_index",
    ]

    result = call_possible_module_functions(
        module=knowledge_index_module,
        function_names=function_names,
        path_value=folder_path,
        source_type="folder",
    )

    if result.was_called:
        return result.value

    method_names = [
        "build_from_folder",
        "index_folder",
        "add_folder",
        "build_index_from_folder",
        "build_index",
    ]

    result = call_possible_class_methods(
        module=knowledge_index_module,
        method_names=method_names,
        path_value=folder_path,
        source_type="folder",
    )

    if result.was_called:
        return result.value

    raise RuntimeError(
        "No supported folder indexing function was found in app/knowledge_index.py."
    )


def call_knowledge_index_for_file(file_path: Path) -> Any:
    """
    Find and call the correct single-file indexing function or class method.
    """

    knowledge_index_module = importlib.import_module("app.knowledge_index")

    function_names = [
        "build_from_file",
        "build_knowledge_index_from_file",
        "build_knowledge_index",
        "create_knowledge_index",
        "index_file",
        "build_index_from_file",
        "build_index",
    ]

    result = call_possible_module_functions(
        module=knowledge_index_module,
        function_names=function_names,
        path_value=file_path,
        source_type="file",
    )

    if result.was_called:
        return result.value

    method_names = [
        "build_from_file",
        "index_file",
        "add_file",
        "build_index_from_file",
        "build_index",
    ]

    result = call_possible_class_methods(
        module=knowledge_index_module,
        method_names=method_names,
        path_value=file_path,
        source_type="file",
    )

    if result.was_called:
        return result.value

    raise RuntimeError(
        "No supported file indexing function was found in app/knowledge_index.py."
    )


class CallResult:
    """
    Small helper object used to know whether a dynamic call succeeded.
    """

    def __init__(self, was_called: bool, value: Any = None) -> None:
        self.was_called = was_called
        self.value = value


def call_possible_module_functions(
    module: Any,
    function_names: list[str],
    path_value: Path,
    source_type: str,
) -> CallResult:
    """
    Try calling possible functions from a module.
    """

    for function_name in function_names:
        function = getattr(module, function_name, None)

        if not callable(function):
            continue

        try:
            return CallResult(
                was_called=True,
                value=call_function_flexibly(
                    function=function,
                    path_value=path_value,
                    source_type=source_type,
                ),
            )
        except TypeError:
            continue

    return CallResult(was_called=False)


def call_possible_class_methods(
    module: Any,
    method_names: list[str],
    path_value: Path,
    source_type: str,
) -> CallResult:
    """
    Try creating a class from a module and calling possible indexing methods.

    It ignores result/dataclass-like classes such as KnowledgeIndexResult.
    """

    for attribute_name in dir(module):
        attribute = getattr(module, attribute_name)

        if not inspect.isclass(attribute):
            continue

        if attribute_name.endswith("Result"):
            continue

        instance = create_class_instance_safely(attribute)

        if instance is None:
            continue

        for method_name in method_names:
            method = getattr(instance, method_name, None)

            if not callable(method):
                continue

            try:
                return CallResult(
                    was_called=True,
                    value=call_function_flexibly(
                        function=method,
                        path_value=path_value,
                        source_type=source_type,
                    ),
                )
            except TypeError:
                continue

    return CallResult(was_called=False)


def create_class_instance_safely(class_object: type) -> Any | None:
    """
    Create an instance of a class using common constructor styles.
    """

    constructor_attempts = [
        {"index_path": DEFAULT_INDEX_PATH},
        {"storage_path": DEFAULT_INDEX_PATH},
        {"output_path": DEFAULT_INDEX_PATH},
        {},
    ]

    for keyword_arguments in constructor_attempts:
        try:
            return class_object(**keyword_arguments)
        except TypeError:
            continue

    try:
        return class_object(DEFAULT_INDEX_PATH)
    except TypeError:
        return None


def call_function_flexibly(
    function: Callable[..., Any],
    path_value: Path,
    source_type: str,
) -> Any:
    """
    Call a function while supporting different parameter names.

    Supported common parameters:
    - folder_path
    - file_path
    - source_path
    - path
    - data_dir
    - input_path
    - index_path
    - output_path
    - source_type
    """

    signature = inspect.signature(function)
    parameters = signature.parameters

    keyword_arguments: dict[str, Any] = {}

    for parameter_name in parameters:
        if parameter_name in {"folder_path", "directory_path", "data_dir"}:
            keyword_arguments[parameter_name] = path_value

        elif parameter_name in {"file_path", "document_path"}:
            keyword_arguments[parameter_name] = path_value

        elif parameter_name in {"source_path", "path", "input_path"}:
            keyword_arguments[parameter_name] = path_value

        elif parameter_name in {"index_path", "storage_path", "output_path"}:
            keyword_arguments[parameter_name] = DEFAULT_INDEX_PATH

        elif parameter_name == "source_type":
            keyword_arguments[parameter_name] = source_type

        elif parameter_name == "recursive":
            keyword_arguments[parameter_name] = True

    if keyword_arguments:
        return function(**keyword_arguments)

    try:
        return function(path_value, DEFAULT_INDEX_PATH)
    except TypeError:
        return function(path_value)


def print_index_summary(summary: Any) -> None:
    """
    Print indexing result in a readable format.
    """

    print("\nIndex Summary")
    print("----------------------------------------")

    if summary is None:
        print("Indexing completed.")
        print("----------------------------------------")
        return

    if isinstance(summary, dict):
        for key, value in summary.items():
            label = str(key).replace("_", " ").capitalize()
            print(f"{label}: {value}")

    elif hasattr(summary, "__dict__"):
        for key, value in vars(summary).items():
            label = str(key).replace("_", " ").capitalize()
            print(f"{label}: {value}")

    else:
        print(summary)

    print("----------------------------------------")


def run_search_loop() -> None:
    """
    Search the indexed knowledge base.

    First it tries your existing app/search_engine.py code.
    If that cannot be called, it falls back to a simple JSON text search.
    """

    while True:
        query = input("\nEnter search query, or type 'exit': ").strip()

        if query.lower() == "exit":
            break

        if not query:
            print("Search query cannot be empty.")
            continue

        try:
            results = call_search_engine(query)
            print_search_results(results)

        except Exception:
            fallback_results = fallback_json_search(query)
            print_search_results(fallback_results)


def call_search_engine(query: str) -> Any:
    """
    Try calling search functionality from app/search_engine.py.
    """

    search_engine_module = importlib.import_module("app.search_engine")

    function_names = [
        "search",
        "search_index",
        "search_knowledge_index",
        "search_documents",
    ]

    for function_name in function_names:
        function = getattr(search_engine_module, function_name, None)

        if callable(function):
            try:
                return call_search_function_flexibly(function, query)
            except TypeError:
                continue

    for attribute_name in dir(search_engine_module):
        attribute = getattr(search_engine_module, attribute_name)

        if not inspect.isclass(attribute):
            continue

        if attribute_name.endswith("Result"):
            continue

        instance = create_search_class_instance_safely(attribute)

        if instance is None:
            continue

        for method_name in function_names:
            method = getattr(instance, method_name, None)

            if callable(method):
                try:
                    return call_search_function_flexibly(method, query)
                except TypeError:
                    continue

    raise RuntimeError("No supported search function found in app/search_engine.py.")


def create_search_class_instance_safely(class_object: type) -> Any | None:
    """
    Create a search class instance using common constructor styles.
    """

    constructor_attempts = [
        {"index_path": DEFAULT_INDEX_PATH},
        {"knowledge_index_path": DEFAULT_INDEX_PATH},
        {"storage_path": DEFAULT_INDEX_PATH},
        {},
    ]

    for keyword_arguments in constructor_attempts:
        try:
            return class_object(**keyword_arguments)
        except TypeError:
            continue

    try:
        return class_object(DEFAULT_INDEX_PATH)
    except TypeError:
        return None


def call_search_function_flexibly(function: Callable[..., Any], query: str) -> Any:
    """
    Call search function with common possible signatures.
    """

    signature = inspect.signature(function)
    parameters = signature.parameters

    keyword_arguments: dict[str, Any] = {}

    for parameter_name in parameters:
        if parameter_name in {"query", "search_query", "question"}:
            keyword_arguments[parameter_name] = query

        elif parameter_name in {"index_path", "knowledge_index_path", "storage_path"}:
            keyword_arguments[parameter_name] = DEFAULT_INDEX_PATH

        elif parameter_name in {"limit", "top_k", "max_results"}:
            keyword_arguments[parameter_name] = 5

    if keyword_arguments:
        return function(**keyword_arguments)

    try:
        return function(query, DEFAULT_INDEX_PATH)
    except TypeError:
        return function(query)


def fallback_json_search(query: str) -> list[dict[str, Any]]:
    """
    Basic fallback search.

    This is used only if app/search_engine.py cannot be called dynamically.
    It scans storage/knowledge_index.json as plain JSON/text.
    """

    if not DEFAULT_INDEX_PATH.exists():
        return []

    query_lower = query.lower()

    try:
        index_data = json.loads(DEFAULT_INDEX_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raw_text = DEFAULT_INDEX_PATH.read_text(encoding="utf-8")

        if query_lower in raw_text.lower():
            return [
                {
                    "source": DEFAULT_INDEX_PATH,
                    "score": "fallback",
                    "text": raw_text[:500],
                }
            ]

        return []

    flattened_items = flatten_json(index_data)

    results = []

    for item in flattened_items:
        text = str(item)

        if query_lower in text.lower():
            results.append(
                {
                    "source": DEFAULT_INDEX_PATH,
                    "score": "fallback",
                    "text": text[:500],
                }
            )

        if len(results) >= 5:
            break

    return results


def flatten_json(value: Any) -> list[Any]:
    """
    Flatten JSON-like data into searchable items.
    """

    if isinstance(value, dict):
        items = []

        for dictionary_value in value.values():
            items.extend(flatten_json(dictionary_value))

        return items

    if isinstance(value, list):
        items = []

        for list_value in value:
            items.extend(flatten_json(list_value))

        return items

    return [value]


def print_search_results(results: Any) -> None:
    """
    Print search results safely.
    """

    if not results:
        print("No matching results found.")
        return

    print("\nSearch Results")
    print("----------------------------------------")

    if isinstance(results, dict):
        results = [results]

    for index, result in enumerate(results, start=1):
        print(f"\nResult {index}")
        print("----------------------------------------")

        source = get_result_value(
            result,
            possible_names=[
                "source",
                "source_path",
                "file_path",
                "document_path",
            ],
            default="Unknown source",
        )

        score = get_result_value(
            result,
            possible_names=[
                "score",
                "similarity",
                "rank",
            ],
            default="N/A",
        )

        text = get_result_value(
            result,
            possible_names=[
                "text",
                "content",
                "chunk_text",
                "page_content",
            ],
            default=str(result),
        )

        print(f"Source: {source}")
        print(f"Score: {score}")
        print(f"Text: {str(text)[:500]}")

    print("----------------------------------------")


def get_result_value(
    result: Any,
    possible_names: list[str],
    default: Any,
) -> Any:
    """
    Extract value from dictionary or object result.
    """

    if isinstance(result, dict):
        for name in possible_names:
            if name in result:
                return result[name]

        return default

    for name in possible_names:
        value = getattr(result, name, None)

        if value is not None:
            return value

    return default


if __name__ == "__main__":
    main()