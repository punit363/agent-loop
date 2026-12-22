import json
import os
import unittest
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from httpx2 import Request
from openai import APIError

with patch.dict(os.environ, {"OPENROUTER_API_KEY": "test-key"}):
    from backend import provider


def tool_call(call_id, arguments, name="add_numbers"):
    return SimpleNamespace(
        id=call_id,
        function=SimpleNamespace(name=name, arguments=arguments),
    )


def completion(*calls, content=None):
    message = SimpleNamespace(
        content=content,
        tool_calls=calls,
        model_dump=lambda **_: {
            "role": "assistant",
            "tool_calls": [
                {"id": call.id, "type": "function", "function": vars(call.function)}
                for call in calls
            ],
        },
    )
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


class ProviderTests(unittest.TestCase):
    def test_loop_returns_tool_results_and_keeps_tools_available(self):
        responses = iter([
            completion(tool_call("first", '{"a":17,"b":25}')),
            completion(tool_call("second", '{"a":42,"b":10}')),
            completion(content="52"),
        ])
        requests = []

        def respond(**request):
            requests.append(deepcopy(request))
            return next(responses)

        with patch.object(provider.client.chat.completions, "create", side_effect=respond):
            with redirect_stdout(StringIO()):
                self.assertEqual(provider.ask_llm("Add 17, 25, and then 10", Path(".")), "52")

        self.assertEqual(len(requests), 3)
        for request in requests:
            self.assertEqual(request["tools"], provider.TOOLS)
        for request, call_id, result in zip(requests[1:], ("first", "second"), ("42.0", "52.0")):
            self.assertEqual(request["messages"][-2]["tool_calls"][0]["id"], call_id)
            self.assertEqual(
                request["messages"][-1],
                {"role": "tool", "tool_call_id": call_id, "content": result},
            )

    def test_invalid_arguments_return_an_error_with_the_call_id(self):
        responses = [
            completion(tool_call("invalid", '{"a":true,"b":5}')),
            completion(content="Please provide numbers."),
        ]
        with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
            with redirect_stdout(StringIO()):
                self.assertEqual(provider.ask_llm("Add these values", Path(".")), "Please provide numbers.")

        result = create.call_args.kwargs["messages"][-1]
        self.assertEqual(result["role"], "tool")
        self.assertEqual(result["tool_call_id"], "invalid")
        self.assertTrue(result["content"].startswith("Tool error:"))

    def test_loop_stops_after_five_model_turns(self):
        with patch.object(
            provider.client.chat.completions,
            "create",
            return_value=completion(tool_call("again", '{"a":1,"b":2}')),
        ) as create:
            with redirect_stdout(StringIO()):
                self.assertIn("maximum model turns reached", provider.ask_llm("Keep adding", Path(".")))
        self.assertEqual(create.call_count, 5)

    def test_list_files_returns_selected_workspace_as_json(self):
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "example.txt").write_text("example")
            (workspace / "folder").mkdir()
            responses = [
                completion(tool_call("listing", "{}", name="list_files")),
                completion(content="Listed files."),
            ]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    self.assertEqual(provider.ask_llm("List files", workspace), "Listed files.")
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["tool_call_id"], "listing")
            self.assertEqual(json.loads(result["content"]), {
                "files": ["example.txt"], "directories": ["folder"]
            })

    def test_list_files_error_is_returned_to_model(self):
        responses = [
            completion(tool_call("listing", "{}", name="list_files")),
            completion(content="Unable to list workspace."),
        ]
        with TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing"
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    provider.ask_llm("List files", missing)
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["tool_call_id"], "listing")
            self.assertTrue(result["content"].startswith("Tool error:"))

    def test_read_file_returns_contents_to_model(self):
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "example.txt").write_text("hello from workspace", encoding="utf-8")
            responses = [
                completion(tool_call("read-1", '{"target":"example.txt"}', name="read_file")),
                completion(content="Read file."),
            ]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    self.assertEqual(provider.ask_llm("Read file", workspace), "Read file.")
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result, {
                "role": "tool", "tool_call_id": "read-1", "content": "hello from workspace"
            })
            tool_schema = next(
                tool["function"]["parameters"] for tool in provider.TOOLS
                if tool["function"]["name"] == "read_file"
            )
            self.assertEqual(tool_schema["properties"]["target"]["type"], "string")
            self.assertIn("target", tool_schema["required"])

    def test_read_file_rejects_path_outside_workspace(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "workspace"
            workspace.mkdir()
            (root / "outside.txt").write_text("private fixture", encoding="utf-8")
            responses = [
                completion(tool_call("read-2", '{"target":"../outside.txt"}', name="read_file")),
                completion(content="Unable to read file."),
            ]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    self.assertEqual(provider.ask_llm("Read file", workspace), "Unable to read file.")
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["tool_call_id"], "read-2")
            self.assertIn("outside the workspace", result["content"])
            self.assertNotIn("private fixture", result["content"])

    def test_search_file_returns_matches_to_model(self):
        with TemporaryDirectory() as tmp:
            workspace = Path(tmp)
            (workspace / "example.txt").write_text("alpha\nbeta alpha\nALPHA\n", encoding="utf-8")
            responses = [
                completion(tool_call("search-1", '{"target":"example.txt","query":"alpha","match_limit":5}', name="search_file")),
                completion(content="Found matches."),
            ]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    self.assertEqual(provider.ask_llm("Search file", workspace), "Found matches.")
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["role"], "tool")
            self.assertEqual(result["tool_call_id"], "search-1")
            self.assertEqual(json.loads(result["content"]), [[1, "alpha"], [2, "beta alpha"]])

    def test_search_file_rejects_path_outside_workspace(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            workspace = root / "workspace"
            workspace.mkdir()
            (root / "outside.txt").write_text("private fixture", encoding="utf-8")
            responses = [
                completion(tool_call("search-2", '{"target":"../outside.txt","query":"private","match_limit":5}', name="search_file")),
                completion(content="Unable to search file."),
            ]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
                with redirect_stdout(StringIO()):
                    self.assertEqual(provider.ask_llm("Search file", workspace), "Unable to search file.")
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["tool_call_id"], "search-2")
            self.assertIn("outside the workspace", result["content"])
            self.assertNotIn("private fixture", result["content"])

    def test_provider_error_returns_clear_message(self):
        error = APIError(
            "Simulated failure", request=Request("POST", "https://example.invalid"), body=None
        )
        with patch.object(provider.client.chat.completions, "create", side_effect=error) as create:
            self.assertEqual(provider.ask_llm("Hello", Path(".")), "Model request failed: APIError")
        create.assert_called_once()
