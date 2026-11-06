import json
import os
import re
import sys
from pathlib import Path

FORBIDDEN_PREFIXES = (
    "aidev.domain", "aidev.service", "aidev.specs", "aidev.lifecycle",
    "aidev.collaboration", "aidev.vetoes", "aidev.runner", "aidev.gitrepo",
    "aidev.jsonio", "aidev.taskfile", "aidev.errors", "aidev.web", "aidev.cli",
)

IMPORT_LINE = re.compile(
    r"^\s*(?:from\s+([A-Za-z_][\w\.]*)\s+import\s+(.+)$|import\s+([A-Za-z_][\w\.]*)\s*(?:#.*)?$)"
)


def imported_modules(line):
    match = IMPORT_LINE.match(line)
    if not match:
        return []
    if match.group(3):
        return [match.group(3)]
    module = match.group(1)
    names = match.group(2)
    names = names.split("#")[0]
    if "(" in names:
        names = names.replace("(", " ").replace(")", " ")
    result = []
    for item in names.split(","):
        item = item.strip()
        if not item:
            continue
        item = item.split(" as ")[0].strip()
        result.append(f"{module}.{item}")
    return result


def is_forbidden(qualified):
    for prefix in FORBIDDEN_PREFIXES:
        if qualified == prefix or qualified.startswith(prefix + "."):
            return True
    return False


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    violations = []
    for script in ("aidev-agent.py", "aidev-operator.py"):
        path = repo / script
        if not path.is_file():
            violations.append(f"missing CLI: {script}")
            continue
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            for qualified in imported_modules(line):
                if is_forbidden(qualified):
                    violations.append(f"{script}:{lineno} imports forbidden module {qualified}")
    if violations:
        print(json.dumps({"ok": False, "violations": violations}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "checked_files": 2}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
