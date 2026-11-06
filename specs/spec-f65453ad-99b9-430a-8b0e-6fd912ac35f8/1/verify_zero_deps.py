import json
import os
import re
import sys
from pathlib import Path

IMPORT_LINE = re.compile(r"^\s*(?:from\s+(\.?[A-Za-z_][\w\.]*)\s+import|import\s+([A-Za-z_][\w\.]*))")


def main():
    if not hasattr(sys, "stdlib_module_names"):
        print(json.dumps({"ok": False, "reason": "python 3.10+ required (stdlib_module_names)"}, ensure_ascii=True))
        return 1
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    stdlib = sys.stdlib_module_names
    violations = []
    scanned = 0
    package = repo / "aidev"
    if not package.is_dir():
        print(json.dumps({"ok": False, "reason": "aidev/ package missing"}, ensure_ascii=True))
        return 1
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(package)
        if "web" in relative.parts:
            continue
        scanned += 1
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            match = IMPORT_LINE.match(line)
            if not match:
                continue
            module = match.group(1) or match.group(2)
            if module.startswith("."):
                continue
            top = module.split(".")[0]
            if top == "aidev" or top in stdlib:
                continue
            violations.append(f"aidev/{relative.as_posix()}:{lineno} third-party import '{top}'")
    if violations:
        print(json.dumps({"ok": False, "scanned": scanned, "violations": violations}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "scanned": scanned}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
