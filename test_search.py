import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.tools import find_in_files, search_file


class SearchTests(unittest.TestCase):
    def test_limit_across_files_and_truncation(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "first.txt").write_text("match one\nno\n", encoding="utf-8")
            (root / "second.txt").write_text("match two\nmatch three\n", encoding="utf-8")
            result = find_in_files(root, "match", ["first.txt", "second.txt"], 2)
            self.assertEqual(result["finds"], [
                {"file": "first.txt", "query_result": [(1, "match one")]},
                {"file": "second.txt", "query_result": [(1, "match two")]},
            ])
            self.assertIn("may exist", result["truncated"])
            complete = find_in_files(root, "match", ["first.txt", "second.txt"], 4)
            self.assertIn("All files were searched", complete["truncated"])

    def test_partial_results_for_missing_and_non_utf8_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "first.txt").write_text("match first\n", encoding="utf-8")
            (root / "bad.txt").write_bytes(b"\xff")
            (root / "last.txt").write_text("match last\n", encoding="utf-8")
            for bad in (Path("missing.txt"), Path("bad.txt")):
                with self.subTest(file=bad):
                    result = find_in_files(root, "match", ["first.txt", bad, "last.txt"], 5)
                    self.assertEqual([item["file"] for item in result["finds"]], ["first.txt", "last.txt"])
                    self.assertEqual(result["errors"][0]["file"], str(bad))
                    self.assertTrue(result["errors"][0]["error"])
                    self.assertIn("errors", result["truncated"])
                    json.dumps(result)

    def test_outside_path_is_blocked_and_limit_survives_errors(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "workspace"
            root.mkdir()
            (root.parent / "outside.txt").write_text("match secret\n", encoding="utf-8")
            (root / "first.txt").write_text("match first\n", encoding="utf-8")
            (root / "last.txt").write_text("match last\nmatch extra\n", encoding="utf-8")
            result = find_in_files(root, "match", ["first.txt", "../outside.txt", "last.txt"], 2)
            self.assertEqual(sum(len(item["query_result"]) for item in result["finds"]), 2)
            self.assertEqual(result["errors"][0]["file"], "../outside.txt")
            self.assertIn("outside the workspace", result["errors"][0]["error"])
            self.assertIn("Match limit reached", result["truncated"])
            self.assertNotIn("match secret", str(result))

    def test_invalid_workspace_is_a_request_error(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "file.txt").write_text("match\n", encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                find_in_files(root / "missing", "match", ["file.txt"], 5)
            with self.assertRaises(NotADirectoryError):
                find_in_files(root / "file.txt", "match", [], 5)

    def test_invalid_limits_rejected_even_without_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "file.txt").write_text("match\n", encoding="utf-8")
            for limit in (0, -1, 1.5, True, "2"):
                with self.subTest(limit=limit):
                    with self.assertRaises(ValueError):
                        search_file(root, "file.txt", "match", limit)
                    with self.assertRaises(ValueError):
                        find_in_files(root, "match", [], limit)


if __name__ == "__main__":
    unittest.main()
