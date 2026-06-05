import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


class TestInstallHooks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        )
        self.tmp.close()
        self.settings_path = Path(self.tmp.name)

    def tearDown(self):
        if self.settings_path.exists():
            self.settings_path.unlink()

    def _read(self):
        return json.loads(self.settings_path.read_text(encoding="utf-8"))

    # hook_writer path must contain the MARKER string from install_hooks
    # so idempotent dedup logic can find its own hooks
    HOOK_WRITER = "C:/fake/red_yellow_green/hook_writer.py"

    def test_install_into_empty_file(self):
        from install_hooks import install_hooks
        self.settings_path.write_text("{}", encoding="utf-8")
        install_hooks(str(self.settings_path), self.HOOK_WRITER)
        data = self._read()
        self.assertIn("hooks", data)
        self.assertIn("PreToolUse", data["hooks"])
        self.assertIn("Notification", data["hooks"])
        self.assertIn("Stop", data["hooks"])

    def test_preserves_existing_unrelated_keys(self):
        from install_hooks import install_hooks
        self.settings_path.write_text(
            json.dumps({"env": {"FOO": "bar"}, "includeCoAuthoredBy": False}),
            encoding="utf-8",
        )
        install_hooks(str(self.settings_path), self.HOOK_WRITER)
        data = self._read()
        self.assertEqual(data["env"]["FOO"], "bar")
        self.assertFalse(data["includeCoAuthoredBy"])
        self.assertIn("hooks", data)

    def test_idempotent(self):
        from install_hooks import install_hooks
        self.settings_path.write_text("{}", encoding="utf-8")
        install_hooks(str(self.settings_path), self.HOOK_WRITER)
        first = self._read()
        install_hooks(str(self.settings_path), self.HOOK_WRITER)
        second = self._read()
        self.assertEqual(first, second)

    def test_preserves_existing_user_hooks(self):
        from install_hooks import install_hooks
        existing = {
            "hooks": {
                "PreToolUse": [
                    {"matcher": "Bash", "hooks": [
                        {"type": "command", "command": "echo user-hook"}
                    ]}
                ]
            }
        }
        self.settings_path.write_text(json.dumps(existing), encoding="utf-8")
        install_hooks(str(self.settings_path), self.HOOK_WRITER)
        data = self._read()
        commands = [
            h["command"]
            for entry in data["hooks"]["PreToolUse"]
            for h in entry["hooks"]
        ]
        self.assertTrue(any("echo user-hook" in c for c in commands))
        self.assertTrue(any("hook_writer.py" in c for c in commands))


if __name__ == "__main__":
    unittest.main()
