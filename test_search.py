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
