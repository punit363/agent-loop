import json
import openai

from openai import OpenAI
from .tools import (
    add_numbers,
    list_files,
    read_file,
    search_file,
    edit_file,
    generate_diff,
    validate_workspace,
)
from .sandbox import run_python
from .config import get_api_key
from daytona import DaytonaError
from .helper import ask_yes_no

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=get_api_key("OPENROUTER_API_KEY"),
    timeout=40.0,
    max_retries=0,
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "add_numbers",
            "description": "Add two numbers and return the sum",
            "parameters": {
                "type": "object",
                "properties": {
                    "a": {"type": "number"},
                    "b": {"type": "number"},
                },
                "required": ["a", "b"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_files",
            "description": "list all files and folders in a directory",
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "read a files in a workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "File path relative to the selected workspace.",
                    },
                },
                "required": ["target"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_file",
            "description": "search a query in a file in workspace",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "File path relative to the selected workspace.",
                    },
                    "query": {
                        "type": "string",
                        "description": "A query to search in target file in workspace",
                    },
                    "match_limit": {
                        "type": "integer",
                        "minimum": 1,
                        "description": "The maximum no of lines matching query you want from a file",
                    },
                },
                "required": ["target", "query", "match_limit"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_python",
            "description": "executes python code in sandbox environment",
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "Python code you want to run",
                    }
                },
                "required": ["code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "edit_file",
            "description": "replaces content in a target file with new content",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {
                        "type": "string",
                        "description": "File path relative to the selected workspace.",
                    },
                    "content": {
                        "type": "string",
                        "description": "New content for the file",
                    },
                },
                "required": ["target", "content"],
            },
        },
    },
]


def ask_llm(
    prompt, workspace_path, on_event=None, approve_code=None, approve_file_change=None
) -> str:
    messages = [
        {"role": "user", "content": prompt},
    ]

    MAX_TURNS = 5

    for turn in range(MAX_TURNS):
        if on_event:
            on_event({"type": "model", "turn": turn + 1})
        try:
            response = client.chat.completions.create(
                model="recursive/flint-v1.1:free", messages=messages, tools=TOOLS
            )
        except openai.APIError as error:
            return f"Model request failed: {type(error).__name__}"

        assistant_message = response.choices[0].message

        if not assistant_message.tool_calls:
            return assistant_message.content or "No text response by LLM"

        # since there is a requested tool call from llm we append the llm message to maintain context sequence
        messages.append(assistant_message.model_dump(exclude_none=True))

        for tool_call in assistant_message.tool_calls:
            if on_event:
                on_event({"type": "tool_started", "name": tool_call.function.name})
            try:
                output = ""
                match tool_call.function.name:
                    case "add_numbers":
                        arguments = json.loads(tool_call.function.arguments)
                        print(f"Running tool: {tool_call.function.name}")
                        result = add_numbers(arguments["a"], arguments["b"])
                        output = str(result)
                    case "list_files":
                        arguments = json.loads(tool_call.function.arguments)
                        print(f"Running tool: {tool_call.function.name}")
                        result = list_files(workspace_path)
                        output = json.dumps(result)  # object to json formatter string
                    case "read_file":
                        arguments = json.loads(tool_call.function.arguments)
                        print(f"Running tool: {tool_call.function.name}")
                        result = read_file(workspace_path, arguments["target"])
                        output = str(result)
                    case "search_file":
                        arguments = json.loads(tool_call.function.arguments)
                        print(f"Running tool: {tool_call.function.name}")
                        result = search_file(
                            workspace_path,
                            arguments["target"],
                            arguments["query"],
                            arguments["match_limit"],
                        )
                        output = json.dumps(result)
                    case "run_python":
                        arguments = json.loads(tool_call.function.arguments)
                        print(
                            f"Agents wants approval to run the following python code: \n {arguments["code"]}"
                        )
                        execute = (
                            approve_code(arguments["code"])
                            if approve_code is not None
                            else ask_yes_no("Do accept this code execution?")
                        )
                        if execute:
                            print(f"Running tool: {tool_call.function.name}")
                            result = run_python(arguments["code"])
                            output = json.dumps(result)
                        else:
                            print(f"User rejected code execution.")
                            output = "User rejected code execution"
                    case "edit_file":
                        arguments = json.loads(tool_call.function.arguments)
                        if approve_file_change is None:
                            output = "File editing is unavailable without an approval callback"
                        else:
                            target = arguments["target"]
                            content = arguments["content"]
                            target_path = validate_workspace(workspace_path, target)
                            if not target_path.is_file():
                                raise FileNotFoundError("Target is not a file")
                            original = target_path.read_bytes()
                            target_diff = generate_diff(original.decode("utf-8"), content)
                            if approve_file_change(target, target_diff, content):
                                edit_file(workspace_path, target, content, target_path, original)
                                output = "File successfully edited"
                            else:
                                output = "User rejected file change"
                    case _:
                        raise ValueError(f"Unkown tool : {tool_call.function.name}")

            except (ValueError, KeyError, TypeError, OSError, DaytonaError) as error:
                output = f"Tool error: {error}"

            if on_event:
                on_event(
                    {
                        "type": "tool_finished",
                        "name": tool_call.function.name,
                        "error": output.startswith("Tool error:"),
                        "output": output,
                    }
                )

            # add the result of the tool call to the message
            messages.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": output}
            )

    return "STOPPED : maximum model turns reached"
