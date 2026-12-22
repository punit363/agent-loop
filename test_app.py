import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


class WebAppTests(unittest.TestCase):
    def test_question_activity_history_and_clear(self):
        def answer(prompt, workspace, on_event, approve_code):
            self.assertEqual(workspace, Path(__file__).resolve().parent / "demo_workspace")
            on_event({"type": "model", "turn": 1})
            on_event({"type": "tool_started", "name": "read_file"})
            on_event({"type": "tool_finished", "name": "read_file", "error": False, "output": "sample"})
            return "The cart total is 30."

        app = AppTest.from_file("frontend/app.py").run()
        self.assertFalse(app.exception)
        with patch("frontend.approval.ask_llm", side_effect=answer):
            app.chat_input[0].set_value("What is the total?").run()
            if app.session_state["approval_job"] is not None:
                app.session_state["approval_job"]["thread"].join(timeout=2)
                app.run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["runs"][0]["answer"], "The cart total is 30.")
        self.assertEqual(len(app.session_state["runs"][0]["tools"]), 1)
        app.button_group[0].set_value("Dark").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["appearance"], "Dark")
        self.assertEqual(app.session_state["runs"][0]["answer"], "The cart total is 30.")
        app.radio[0].set_value("README.md").run()
        self.assertEqual(app.session_state["appearance"], "Dark")
        self.assertIn((Path("demo_workspace") / "README.md").read_text().strip(), [code.value for code in app.code])
        app.sidebar.button[0].click().run()
        self.assertEqual(app.session_state["runs"], [])

    def test_provider_failure_is_visible(self):
        app = AppTest.from_file("frontend/app.py").run()
        with patch("frontend.approval.ask_llm", return_value="Model request failed: APIConnectionError"):
            app.chat_input[0].set_value("Explain cart.py").run()
            if app.session_state["approval_job"] is not None:
                app.session_state["approval_job"]["thread"].join(timeout=2)
                app.run()
        self.assertFalse(app.exception)
        self.assertIn("APIConnectionError", app.session_state["runs"][0]["answer"])



if __name__ == "__main__":
    unittest.main()
