import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.tools import validate_workspace


class WorkspaceValidationTests(unittest.TestCase):
    def test_workspace_boundaries(self):
        with TemporaryDirectory() as tmp:
            base = Path(tmp).resolve()
            workspace = base / "workspace"
            workspace.mkdir()
            inside = workspace / "inside.txt"
            inside.write_text("inside")
            outside = base / "outside.txt"
            outside.write_text("outside")
            (workspace / "inside-link").symlink_to(inside)
            (workspace / "outside-link").symlink_to(outside)
            (workspace / "outside-dir").symlink_to(base, target_is_directory=True)

            self.assertEqual(validate_workspace(str(workspace), "inside.txt"), inside)
            self.assertEqual(validate_workspace(workspace, "inside-link"), inside)
            for target in (outside, Path("../outside.txt"), Path("outside-link"), Path("outside-dir/outside.txt")):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    validate_workspace(workspace, target)
            with self.assertRaises(FileNotFoundError):
                validate_workspace(workspace, "missing")
            with self.assertRaises(NotADirectoryError):
                validate_workspace(inside, ".")


if __name__ == "__main__":
    unittest.main()
