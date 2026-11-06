import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

PROBE_BODY = b'{"__signet_probe__": true}'
PLACEHOLDER = re.compile(r"\{[^}]+\}")


def main():
    base = os.environ.get("SIGNET_BASE_URL")
    if not base:
        print(json.dumps({"ok": False, "reason": "SIGNET_BASE_URL is required (start the service under test first)"}, ensure_ascii=True))
        return 1
    catalog = json.loads((Path(__file__).resolve().parent / "api-catalog.json").read_text(encoding="utf-8"))
    failures = []
    checked = 0
    for operation in catalog["operations"]:
        verb = operation["verb"]
        path = PLACEHOLDER.sub("probe", operation["path"])
        url = base.rstrip("/") + path
        request = urllib.request.Request(url)
        if operation["method"] == "POST":
            request = urllib.request.Request(
                url, data=PROBE_BODY, headers={"Content-Type": "application/json"}, method="POST"
            )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                status = response.status
                body = response.read()
        except urllib.error.HTTPError as error:
            status = error.code
            body = error.read()
        except urllib.error.URLError as error:
            failures.append({"verb": verb, "issue": f"unreachable: {error.reason}"})
            checked += 1
            continue
        checked += 1
        if status == 404:
            failures.append({"verb": verb, "issue": "route not wired (404)"})
            continue
        try:
            json.loads(body.decode("utf-8"))
        except Exception:
            failures.append({"verb": verb, "issue": f"non-JSON response (status {status})"})
    if failures:
        print(json.dumps({"ok": False, "checked": checked, "failures": failures}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "checked": checked}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
