import os
import json
import openai

from dotenv import load_dotenv
from openai import OpenAI
from tools import add_numbers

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
    }
]


def ask_llm(prompt) -> str:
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
                if tool_call.function.name != "add_numbers":
                    raise ValueError(f"Unkown tool : {tool_call.function.name}")

                arguments = json.loads(tool_call.function.arguments)
                print(f"Running tool: {tool_call.function.name}")
                result = add_numbers(arguments["a"], arguments["b"])
                output = str(result)

            except (ValueError, KeyError, TypeError) as error:
                output = f"Tool error: {error}"

            # add the result of the tool call to the message
            messages.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": output}
            )

    return "STOPPED : maximum model turns reached"
