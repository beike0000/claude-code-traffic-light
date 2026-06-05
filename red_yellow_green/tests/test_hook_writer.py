import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestHookWriter(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.status_file = Path(self.tmpdir) / "status.json"
        os.environ["RYG_STATUS_FILE"] = str(self.status_file)

    def tearDown(self):
        os.environ.pop("RYG_STATUS_FILE", None)
        if self.status_file.exists():
            self.status_file.unlink()
        os.rmdir(self.tmpdir)

    def test_write_status_running(self):
        from hook_writer import write_status
        write_status("running", event="PreToolUse", tool="Bash")
        data = json.loads(self.status_file.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "running")
        self.assertEqual(data["event"], "PreToolUse")
        self.assertEqual(data["tool"], "Bash")
        self.assertIn("timestamp", data)

    def test_write_status_done_no_extras(self):
        from hook_writer import write_status
        write_status("done")
        data = json.loads(self.status_file.read_text(encoding="utf-8"))
        self.assertEqual(data["status"], "done")

    def test_invalid_status_raises(self):
        from hook_writer import write_status
        with self.assertRaises(ValueError):
            write_status("bogus")

    def test_atomic_write_via_temp_file(self):
        from hook_writer import write_status
        write_status("running")
        original = self.status_file.read_text(encoding="utf-8")
        leftovers = [p for p in Path(self.tmpdir).iterdir() if p.name != "status.json"]
        self.assertEqual(leftovers, [])


if __name__ == "__main__":
    unittest.main()
