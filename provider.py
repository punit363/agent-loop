import os
import json
import openai

from dotenv import load_dotenv
from openai import OpenAI
from tools import add_numbers, list_files, read_file, search_file

load_dotenv()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1", api_key=os.environ["OPENROUTER_API_KEY"]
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
]


def ask_llm(prompt, workspace_path) -> str:
    messages = [
        {"role": "user", "content": prompt},
    ]

    MAX_TURNS = 5

    for _ in range(MAX_TURNS):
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
                            workspace_path, arguments["target"], arguments["query"],arguments["match_limit"]
                        )
                        output = json.dumps(result)
                    case _:
                        raise ValueError(f"Unkown tool : {tool_call.function.name}")

            except (ValueError, KeyError, TypeError, OSError) as error:
                output = f"Tool error: {error}"

            # add the result of the tool call to the message
            messages.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": output}
            )

    return "STOPPED : maximum model turns reached"
