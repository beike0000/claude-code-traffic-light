"""Merge Claude Code hooks for red_yellow_green into settings.json.

Idempotent: running twice has the same effect as once.
"""
import json
import os
import sys
import tempfile
from pathlib import Path

DEFAULT_SETTINGS = Path.home() / ".claude" / "settings.json"
DEFAULT_HOOK_WRITER = Path(__file__).parent / "hook_writer.py"

MARKER = "red_yellow_green/hook_writer.py"

EVENT_STATUS = {
    "PreToolUse": "running",
    "PostToolUse": "running",
    "Notification": "waiting",
    "Stop": "done",
}


def _command_for(hook_writer_path: str, status: str) -> str:
    py = sys.executable.replace("\\", "/")
    hw = hook_writer_path.replace("\\", "/")
    return f'"{py}" "{hw}" {status}'


def _hook_entry(command: str, matcher: str = ""):
    entry = {"hooks": [{"type": "command", "command": command}]}
    if matcher:
        entry["matcher"] = matcher
    return entry


def install_hooks(settings_path: str, hook_writer_path: str) -> None:
    sp = Path(settings_path)
    if sp.exists() and sp.read_text(encoding="utf-8").strip():
        data = json.loads(sp.read_text(encoding="utf-8"))
    else:
        data = {}
    hooks = data.setdefault("hooks", {})

    for event, status in EVENT_STATUS.items():
        entries = hooks.setdefault(event, [])
        entries[:] = [
            e for e in entries
            if not any(
                MARKER in h.get("command", "").replace("\\", "/")
                for h in e.get("hooks", [])
            )
        ]
        command = _command_for(hook_writer_path, status)
        matcher = "*" if event in ("PreToolUse", "PostToolUse") else ""
        entries.append(_hook_entry(command, matcher))

    fd, tmp = tempfile.mkstemp(dir=str(sp.parent), prefix=".settings_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, sp)
    except Exception:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def main():
    settings = os.environ.get("RYG_SETTINGS_FILE", str(DEFAULT_SETTINGS))
    hook_writer = str(DEFAULT_HOOK_WRITER)
    install_hooks(settings, hook_writer)
    print(f"Installed hooks into {settings}")
    print(f"Hook target: {hook_writer}")


if __name__ == "__main__":
    main()
