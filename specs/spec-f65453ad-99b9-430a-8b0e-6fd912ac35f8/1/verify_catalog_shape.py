import json
import sys
from pathlib import Path

REQUIRED_KEYS = ("verb", "audience", "method", "path", "request", "response")
VALID_AUDIENCES = {"agent", "operator", "both"}
VALID_METHODS = {"GET", "POST"}


def main():
    catalog_file = Path(__file__).resolve().parent / "api-catalog.json"
    try:
        catalog = json.loads(catalog_file.read_text(encoding="utf-8"))
    except Exception as error:
        print(json.dumps({"ok": False, "reason": f"catalog unreadable: {error}"}, ensure_ascii=True))
        return 1
    problems = []
    for key in ("catalog_id", "version", "operations"):
        if key not in catalog:
            problems.append(f"missing top-level key: {key}")
    operations = catalog.get("operations")
    if not isinstance(operations, list) or not operations:
        problems.append("operations must be a non-empty list")
    else:
        seen_verbs = set()
        for index, operation in enumerate(operations):
            label = operation.get("verb", f"#{index}") if isinstance(operation, dict) else f"#{index}"
            if not isinstance(operation, dict):
                problems.append(f"operation {label}: not an object")
                continue
            for key in REQUIRED_KEYS:
                value = operation.get(key)
                if not isinstance(value, str) or not value.strip():
                    problems.append(f"operation {label}: key '{key}' missing or empty")
            verb = operation.get("verb", "")
            if verb in seen_verbs:
                problems.append(f"duplicate verb: {verb}")
            seen_verbs.add(verb)
            if operation.get("audience") not in VALID_AUDIENCES:
                problems.append(f"operation {label}: invalid audience")
            if operation.get("method") not in VALID_METHODS:
                problems.append(f"operation {label}: invalid method")
            if not str(operation.get("path", "")).startswith("/"):
                problems.append(f"operation {label}: path must start with '/'")
    if problems:
        print(json.dumps({"ok": False, "problems": problems}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "operations": len(operations)}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
