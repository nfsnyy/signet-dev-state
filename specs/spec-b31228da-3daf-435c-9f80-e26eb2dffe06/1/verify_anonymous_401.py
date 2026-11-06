import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, request, base_url

PLACEHOLDER = re.compile(r"\{[^}]+\}")


def main():
    checker = Checker()
    try:
        catalog = json.loads((Path(__file__).resolve().parent / "api-catalog.json").read_text(encoding="utf-8"))
        base = base_url()
        checked = 0
        failures = []
        for operation in catalog["operations"]:
            verb = operation["verb"]
            path = PLACEHOLDER.sub("probe", operation["path"])
            if operation["method"] == "GET":
                status, _, _ = request("GET", path)
            else:
                status, _, _ = request("POST", path, body={"__probe__": True})
            checked += 1
            if verb == "health":
                checker.expect(status == 200, "health must stay public (200)", status)
            elif status != 401:
                failures.append({"verb": verb, "status": status})
        checker.expect(not failures, "anonymous requests must be 401", failures)

        import urllib.request
        import urllib.error
        req = urllib.request.Request(base + "/", method="GET")
        try:
            urllib.request.urlopen(req, timeout=10)
            status, location = 200, ""
        except urllib.error.HTTPError as error:
            status, location = error.code, error.headers.get("Location", "")
        except Exception as error:
            status, location = -1, str(error)
        checker.expect(status in (302, 301, 303, 307, 308), "GET / anonymous must redirect", status)
        if status in (302, 301, 303, 307, 308):
            checker.expect("login" in location, "redirect target is /login", location)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit(checked=checked)


if __name__ == "__main__":
    sys.exit(main())
