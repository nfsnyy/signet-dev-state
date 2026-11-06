import hashlib
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    base = os.environ.get("SIGNET_BASE_URL")
    if not base:
        print(json.dumps({"ok": False, "reason": "SIGNET_BASE_URL is required (start the service under test first)"}, ensure_ascii=True))
        return 1
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    problems = []

    frozen_catalog = Path(__file__).resolve().parent / "api-catalog.json"
    shipped_catalog = repo / "api-catalog.json"
    if not shipped_catalog.is_file():
        problems.append("shipped api-catalog.json missing at repository root")
        catalog_pairs = set()
    else:
        if sha256(frozen_catalog) != sha256(shipped_catalog):
            problems.append("shipped api-catalog.json differs from frozen catalog asset")
        catalog = json.loads(frozen_catalog.read_text(encoding="utf-8"))
        catalog_pairs = {(op["method"], op["path"]) for op in catalog["operations"]}

    try:
        with urllib.request.urlopen(base.rstrip("/") + "/openapi.json", timeout=5) as response:
            document = json.loads(response.read().decode("utf-8"))
    except urllib.error.URLError as error:
        print(json.dumps({"ok": False, "reason": f"openapi.json unreachable: {error.reason}"}, ensure_ascii=True))
        return 1

    paths = document.get("paths", {})
    openapi_pairs = set()
    for path, methods in paths.items():
        if not path.startswith("/api"):
            continue
        for method in methods:
            if method in ("get", "post"):
                openapi_pairs.add((method.upper(), path))

    missing_in_openapi = sorted(catalog_pairs - openapi_pairs)
    extra_in_openapi = sorted(openapi_pairs - catalog_pairs)
    if missing_in_openapi:
        problems.append({"missing_in_openapi": missing_in_openapi})
    if extra_in_openapi:
        problems.append({"extra_in_openapi": extra_in_openapi})

    for method, path in catalog_pairs:
        operation = paths.get(path, {}).get(method.lower(), {})
        if not operation.get("responses"):
            problems.append(f"openapi missing responses for {method} {path}")

    if problems:
        print(json.dumps({"ok": False, "problems": problems}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "operations": len(catalog_pairs)}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
