import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, repo_root


def cli_verbs(root):
    result = subprocess.run(
        [sys.executable, str(root / "aidev-operator.py"), "--help"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, cwd=root,
    )
    if result.returncode != 0:
        raise RuntimeError("operator --help failed: " + (result.stderr or "")[-300:])
    verbs = set()
    for group in re.findall(r"\{([a-zA-Z0-9_,\- ]+)\}", result.stdout or ""):
        for verb in group.split(","):
            verb = verb.strip()
            if verb:
                verbs.add(verb)
    return verbs


def main():
    checker = Checker()
    root = repo_root()
    catalog = json.loads((root / "api-catalog.json").read_text(encoding="utf-8"))
    operator_verbs = {op.get("verb") for op in catalog.get("operations", []) if op.get("audience") == "operator"}
    checker.expect(bool(operator_verbs), "catalog has operator verbs", None)
    available = cli_verbs(root)
    checker.expect(bool(available), "parsed CLI verb set is empty", None)
    missing = sorted(operator_verbs - available)
    checker.expect(not missing, "catalog operator verbs missing from CLI", missing)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
