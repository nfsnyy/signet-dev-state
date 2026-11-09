import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, base_url, repo_root
from urllib.request import urlopen
from urllib.error import URLError


def main():
    checker = Checker()
    try:
        catalog = json.loads((repo_root() / "api-catalog.json").read_text(encoding="utf-8"))
        ship = next((op for op in catalog.get("operations", []) if op.get("verb") == "ship"), None)
        checker.expect(ship is not None, "catalog contains ship verb", None)
        if ship:
            for key in ("verb", "audience", "method", "path", "request", "response"):
                checker.expect(bool(ship.get(key)), f"ship has {key}", None)
            checker.expect(ship.get("audience") == "operator", "ship audience is operator", ship.get("audience"))
            checker.expect(ship.get("method") == "POST", "ship method is POST", ship.get("method"))
            checker.expect(ship.get("path") == "/api/tasks/{task_id}/ship", "ship path", ship.get("path"))

        try:
            with urlopen(base_url() + "/openapi.json", timeout=10) as resp:
                document = json.loads(resp.read().decode("utf-8"))
        except URLError as error:
            raise RuntimeError(f"openapi unreachable: {error}")
        path_entry = (document.get("paths") or {}).get("/api/tasks/{task_id}/ship") or {}
        checker.expect("post" in path_entry, "openapi declares POST ship endpoint", sorted(path_entry.keys()))
    except (RuntimeError, ValueError, OSError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
