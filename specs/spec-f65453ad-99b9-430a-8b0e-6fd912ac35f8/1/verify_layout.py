import json
import os
import sys
from pathlib import Path


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    required_dirs = ["aidev", "tests", "skills"]
    required_files = ["aidev-agent.py", "aidev-operator.py", "README.md"]
    problems = []
    for name in required_dirs:
        if not (repo / name).is_dir():
            problems.append(f"missing directory: {name}")
    for name in required_files:
        if not (repo / name).is_file():
            problems.append(f"missing file: {name}")
    if (repo / "iteration-1").exists():
        problems.append("iteration-1/ must be gone (repository root is the package root)")
    checked = len(required_dirs) + len(required_files) + 1
    if problems:
        print(json.dumps({"ok": False, "checked": checked, "problems": problems}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "checked": checked}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
