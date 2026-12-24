import argparse

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent

parser = argparse.ArgumentParser(description="Run agent in a specific workspace.")
parser.add_argument(
    "--workspace",
    type=str,
    default=".",
    help="Name of the workspace to use (default: .)",
)

args = parser.parse_args()

# Path() converts the workspace argument into a path object.
# expanduser() replaces ~ with the user's home directory.
# resolve() makes the path absolute and resolves symlinks and "."/".." segments.
workspace_path = Path(args.workspace).expanduser().resolve()

if not Path(workspace_path).is_dir():
    raise FileNotFoundError(f"This workspace does not exist: {workspace_path}")

print(f"Workspace: {workspace_path}")

from backend.provider import ask_llm
from backend.helper import ask_yes_no


def approve_file_change(target, diff, content):
    print(f"Proposed change to {target}:\n{diff}")
    return ask_yes_no("Accept this file change?")

prompt = input("You: ")
answer = ask_llm(prompt, workspace_path, approve_file_change=approve_file_change)

print("Agent: ", answer)
