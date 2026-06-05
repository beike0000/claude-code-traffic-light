"""CLI called by Claude Code hooks to record the current status.

Usage: python hook_writer.py <running|waiting|done> [--event NAME] [--tool NAME]

Always exits 0 - must never block Claude Code.
"""
import argparse
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

VALID_STATUSES = {"running", "waiting", "done"}
DEFAULT_STATUS_FILE = Path(__file__).parent / "status.json"


def _status_file() -> Path:
    return Path(os.environ.get("RYG_STATUS_FILE", DEFAULT_STATUS_FILE))


def write_status(status: str, event: str = "", tool: str = "") -> None:
    if status not in VALID_STATUSES:
        raise ValueError(f"Invalid status: {status!r}. Must be one of {VALID_STATUSES}.")
    payload = {
        "status": status,
        "timestamp": datetime.now().isoformat(timespec="milliseconds"),
        "event": event,
        "tool": tool,
    }
    target = _status_file()
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=str(target.parent), prefix=".status_", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False)
        os.replace(tmp_path, target)
    except Exception:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("status", choices=sorted(VALID_STATUSES))
    parser.add_argument("--event", default="")
    parser.add_argument("--tool", default="")
    args = parser.parse_args()
    try:
        write_status(args.status, event=args.event, tool=args.tool)
    except Exception as e:
        print(f"[hook_writer] error: {e}", file=sys.stderr)
    sys.exit(0)


if __name__ == "__main__":
    main()
