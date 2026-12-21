from pathlib import Path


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


def search_file(workspace: str | Path, target: str | Path, query: str) -> list:
    target_path = validate_workspace(workspace, target)

    if not target_path.is_file():
        raise FileNotFoundError(f"Target file not found: {target}")

    if not isinstance(query, str):
        raise ValueError("Query is not a string")

    if query == "":
        raise ValueError("Empty query detected")

    file_contents = read_file(workspace, target)

    matches = [
        (line_num, line)
        for line_num, line in enumerate(file_contents.splitlines(), start=1)
        if query in line
    ]  # splitline else it iterates char wise

    return matches
