import difflib
from pathlib import Path
from typing import TypedDict


def add_numbers(a: float, b: float) -> float:
    if (
        not isinstance(a, (int, float))
        or not isinstance(b, (int, float))
        or isinstance(a, bool)
        or isinstance(b, bool)
    ):
        raise TypeError("a and b must be a number")
    return float(a + b)


def list_files(path: str | Path) -> dict[str, list[str]]:
    workspace = Path(path)
    if not workspace.is_dir():
        raise FileNotFoundError(f"This workspace does not exist: {path}")

    files: list[str] = []
    directories: list[str] = []

    for p in workspace.iterdir():
        if p.is_dir():
            directories.append(p.name)
        elif p.is_file():
            files.append(p.name)

    return {"files": files, "directories": directories}


# Validates workspace and target path to prevent from symlinks and invalid access beyond workspace
def validate_workspace(workspace: str | Path, target: str | Path) -> Path:
    workspace_path = Path(workspace).expanduser().resolve(strict=True)
    if not workspace_path.is_dir():
        raise NotADirectoryError(f"Workspace is not a directory: {workspace_path}")

    relative_target = Path(target)
    if relative_target.is_absolute():
        raise ValueError("Target path must be relative to the workspace")

    target_path = (workspace_path / relative_target).resolve(strict=True)
    try:
        target_path.relative_to(workspace_path)
    except ValueError as error:
        raise ValueError(f"Target is outside the workspace: {target}") from error
    return target_path


def read_file(workspace: str | Path, target: str | Path) -> str:
    target = validate_workspace(workspace, target)

    if not target.is_file():
        raise FileNotFoundError(f"Target file not found: {target}")

    content = target.read_text(encoding="utf-8")

    return content


def search_file(
    workspace: str | Path, target: str | Path, query: str, match_limit: int
) -> list[tuple[int, str]]:
    target_path = validate_workspace(workspace, target)

    if not target_path.is_file():
        raise FileNotFoundError(f"Target file not found: {target}")

    if not isinstance(query, str):
        raise ValueError("Query is not a string")

    if query == "":
        raise ValueError("Empty query detected")

    if (
        not isinstance(match_limit, int)
        or isinstance(match_limit, bool)
        or match_limit <= 0
    ):
        raise ValueError("Match limit must be a positive integer")

    matches = []

    with target_path.open(encoding="utf-8") as file:
        for line_num, line in enumerate(file, start=1):
            if query in line:
                matches.append((line_num, line.rstrip("\r\n")))
                if len(matches) == match_limit:
                    break
    return matches


class SearchMatch(TypedDict):
    file: str
    query_result: list[tuple[int, str]]


class SearchError(TypedDict):
    file: str
    error: str


class MultiFileSearchResult(TypedDict):
    finds: list[SearchMatch]
    errors: list[SearchError]
    truncated: str


def find_in_files(
    workspace: Path | str, query: str, files: list[Path | str], match_limit: int
) -> MultiFileSearchResult:
    if not isinstance(query, str):
        raise ValueError("Query is not a string")
    if query == "":
        raise ValueError("Empty query detected")
    if (
        not isinstance(match_limit, int)
        or isinstance(match_limit, bool)
        or match_limit <= 0
    ):
        raise ValueError("Match limit must be a positive integer")

    # Validate the workspace once before treating target failures as per-file errors.
    workspace_path = validate_workspace(workspace, ".")
    finds: list[SearchMatch] = []
    errors: list[SearchError] = []
    for file in files:
        if match_limit <= 0:
            break
        try:
            query_result = search_file(workspace_path, file, query, match_limit)
        except (OSError, ValueError) as error:
            errors.append({"file": str(file), "error": str(error)})
            continue
        match_limit -= len(query_result)
        finds.append({"file": str(file), "query_result": query_result})

    if match_limit <= 0:
        status = "Match limit reached; more matches may exist."
    elif errors:
        status = "Search completed with errors in some files."
    else:
        status = "All files were searched within the match limit."
    if match_limit <= 0 and errors:
        status += " Some files could not be searched."

    return {"finds": finds, "errors": errors, "truncated": status}


def edit_file(
    workspace: str | Path, target: str | Path, new_content: str,
    expected_path: Path, expected_content: bytes,
) -> None:
    if not isinstance(new_content, str):
        raise ValueError("New content must be a string")
    target_path = validate_workspace(workspace, target)
    if target_path != expected_path or target_path.read_bytes() != expected_content:
        raise ValueError("File changed since the preview; request a new proposal")
    target_path.write_bytes(new_content.encode("utf-8"))


def generate_diff(old_content: str, new_content: str) -> str:
    if not isinstance(new_content, str):
        raise ValueError("New content must be a string")
    lines = difflib.unified_diff(
        old_content.splitlines(keepends=True),
        new_content.splitlines(keepends=True),
        fromfile="current", tofile="proposed",
    )
    return "".join(
        line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
        for line in lines
    )
