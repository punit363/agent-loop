import json
import unittest
from pathlib import Path
from unittest.mock import patch

from backend import provider
from test_provider import completion, tool_call


class ApprovalTests(unittest.TestCase):
    def test_callback_approves_exact_code(self):
        with patch.object(provider.client.chat.completions, "create", side_effect=[
            completion(tool_call("code-1", '{"code":"print(30)"}', name="run_python")),
            completion(content="30"),
        ]), patch.object(provider, "run_python", return_value={"output": "30", "exit_code": 0}) as execute:
            decisions = []

            def approve(code):
                decisions.append(code)
                execute.assert_not_called()
                return True

            self.assertEqual(provider.ask_llm("Run", Path("."), approve_code=approve), "30")
            self.assertEqual(decisions, ["print(30)"])
            execute.assert_called_once_with("print(30)")

    def test_rejected_code_returns_matching_result_without_execution(self):
        with patch.object(provider.client.chat.completions, "create", side_effect=[
            completion(tool_call("code-1", '{"code":"print(30)"}', name="run_python")),
            completion(content="Rejected"),
        ]) as create, patch.object(provider, "run_python") as execute:
            provider.ask_llm("Run", Path("."), approve_code=lambda code: False)
            execute.assert_not_called()
            result = create.call_args.kwargs["messages"][-1]
            self.assertEqual(result["tool_call_id"], "code-1")
            self.assertIn("rejected", result["content"])
