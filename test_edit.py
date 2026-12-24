import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from backend import provider
from frontend.approval import start_web_run
from test_provider import completion, tool_call


class EditTests(unittest.TestCase):
    def run_edit(self, workspace, target="sample.txt", content="new\n", **kwargs):
        arguments = json.dumps({"target": target, "content": content})
        responses = [completion(tool_call("edit-1", arguments, name="edit_file")), completion(content="Finished")]
        with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create:
            provider.ask_llm("Edit file", workspace, **kwargs)
            return create.call_args.kwargs["messages"][-1]["content"]

    def test_approve_and_reject_with_diff(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "sample.txt"
            path.write_bytes(b"old\n")
            proposals = []
            def approve(target, diff, content):
                proposals.append((target, diff, content))
                return True
            output = self.run_edit(root, approve_file_change=approve)
            self.assertEqual(output, "File successfully edited")
            self.assertEqual(path.read_bytes(), b"new\n")
            self.assertEqual(proposals[0][0], "sample.txt")
            self.assertIn("-old", proposals[0][1])
            self.assertIn("+new", proposals[0][1])
            output = self.run_edit(root, content="other", approve_file_change=lambda *args: False)
            self.assertIn("rejected", output)
            self.assertEqual(path.read_bytes(), b"new\n")

    def test_changed_file_and_retargeted_symlink_are_rejected(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "sample.txt"
            path.write_text("old")
            def change_file(*args):
                path.write_text("someone else")
                return True
            output = self.run_edit(root, approve_file_change=change_file)
            self.assertIn("File changed since the preview", output)
            self.assertEqual(path.read_text(), "someone else")
            other = root / "other.txt"
            other.write_text("old")
            path.unlink()
            path.symlink_to(other)
            def retarget(*args):
                path.unlink()
                path.symlink_to(root / "third.txt")
                return True
            (root / "third.txt").write_text("old")
            output = self.run_edit(root, approve_file_change=retarget)
            self.assertIn("File changed since the preview", output)
            self.assertEqual((root / "third.txt").read_text(), "old")

    def test_unapproved_and_invalid_paths(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            target = root / "sample.txt"
            target.write_text("old")
            outside = root.parent / "outside.txt"
            outside.write_text("private")
            self.assertIn("unavailable", self.run_edit(root))
            self.assertEqual(target.read_text(), "old")
            callback = lambda *args: self.fail("Invalid paths must not be approved")
            self.assertIn("outside the workspace", self.run_edit(root, "../outside.txt", approve_file_change=callback))
            self.assertIn("Tool error", self.run_edit(root, "missing.txt", approve_file_change=callback))
            self.assertEqual(outside.read_text(), "private")

    def test_write_failure_is_returned_to_model(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "sample.txt"
            path.write_text("old")
            with patch.object(Path, "write_bytes", side_effect=PermissionError("write denied")):
                output = self.run_edit(root, approve_file_change=lambda *args: True)
            self.assertIn("write denied", output)
            self.assertEqual(path.read_text(), "old")

    def test_empty_content_is_allowed_and_missing_newline_is_visible(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "sample.txt"
            path.write_text("old")
            seen = []
            output = self.run_edit(root, content="", approve_file_change=lambda target, diff, content: seen.append(diff) or True)
            self.assertEqual(output, "File successfully edited")
            self.assertEqual(path.read_bytes(), b"")
            self.assertIn("No newline at end of file", seen[0])

    def test_web_rejects_edits_without_waiting_for_terminal_input(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "sample.txt"
            path.write_text("old")
            responses = [completion(tool_call("edit", '{"target":"sample.txt","content":"new"}', name="edit_file")), completion(content="Finished")]
            with patch.object(provider.client.chat.completions, "create", side_effect=responses) as create, patch.object(provider, "ask_yes_no") as prompt:
                job = start_web_run("edit", root)
                job["thread"].join(timeout=2)
                self.assertFalse(job["thread"].is_alive())
                self.assertEqual(job["result"].get_nowait(), "Finished")
                self.assertIn("unavailable", create.call_args.kwargs["messages"][-1]["content"])
                prompt.assert_not_called()
                self.assertEqual(path.read_text(), "old")


if __name__ == "__main__":
    unittest.main()
