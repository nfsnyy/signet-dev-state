import re
import subprocess
import sys
import os
from pathlib import Path

SENSITIVE_NAMES = ("server-secret", "users.json")
HARDCODED_KEY = re.compile(r"""(?i)(secret|hmac[_-]?key|private[_-]?key)\s*[:=]\s*["'][0-9a-f]{32,}["']""")


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    problems = []
    listing = subprocess.run(
        ["git", "ls-files"], cwd=repo, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=30, check=False,
    )
    if listing.returncode != 0:
        print(__import__("json").dumps({"ok": False, "problems": ["git ls-files failed: " + (listing.stderr or "")[-200:]]}, ensure_ascii=True))
        return 1
    tracked = [line.strip() for line in (listing.stdout or "").splitlines() if line.strip()]
    for path in tracked:
        lowered = path.lower()
        for name in SENSITIVE_NAMES:
            if lowered.endswith(name):
                problems.append(f"sensitive file is git-tracked: {path}")
    for path in tracked:
        if not path.endswith((".py", ".md", ".txt", ".json", ".toml", ".cfg", ".yaml", ".yml")):
            continue
        full = repo / path
        if not full.is_file():
            continue
        try:
            text = full.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if HARDCODED_KEY.search(line):
                problems.append(f"{path}:{lineno}: hardcoded key material")
    outcome = {"ok": not problems}
    if problems:
        outcome["problems"] = problems
    else:
        outcome["tracked_files"] = len(tracked)
    print(__import__("json").dumps(outcome, ensure_ascii=True))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
