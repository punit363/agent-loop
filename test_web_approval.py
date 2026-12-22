import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest
from backend import provider
from test_provider import completion, tool_call


class WebApprovalTests(unittest.TestCase):
    def test_approve_and_reject(self):
        for approved in (True, False):
            with self.subTest(approved=approved), patch.object(
                provider.client.chat.completions, "create", side_effect=[
                    completion(tool_call("code", '{"code":"print(30)"}', name="run_python")),
                    completion(content="Finished"),
                ],
            ), patch.object(provider, "run_python", return_value={"output": "30", "exit_code": 0}) as execute:
                app = AppTest.from_file("frontend/app.py").run()
                next(button for button in app.button if button.label == "Run Python in Daytona").click().run()
                job = app.session_state["approval_job"]
                self.assertEqual(job["prompt"], "Use run_python to calculate and print the sum of [10, 15, 5].")
                pending = job["pending"] or job["requests"].get(timeout=2)
                job["pending"] = pending
                execute.assert_not_called()
                app.run()
                self.assertFalse(app.exception)
                app.button_group[0].set_value("Dark").run()
                self.assertFalse(app.exception)
                self.assertIs(app.session_state["approval_job"], job)
                self.assertIs(job["pending"], pending)
                execute.assert_not_called()
                label = "Approve and run" if approved else "Reject"
                next(button for button in app.button if button.label == label).click().run()
                job["thread"].join(timeout=2)
                app.run()
                self.assertFalse(app.exception)
                self.assertEqual(app.session_state["runs"][0]["answer"], "Finished")
                if approved:
                    execute.assert_called_once_with("print(30)")
                else:
                    execute.assert_not_called()
                app.run()
                self.assertEqual(execute.call_count, int(approved))
