import json
import os
import sys
import urllib.error
import urllib.request


def main():
    base = os.environ.get("SIGNET_BASE_URL")
    if not base:
        print(json.dumps({"ok": False, "reason": "SIGNET_BASE_URL is required (start the service under test first)"}, ensure_ascii=True))
        return 1
    try:
        with urllib.request.urlopen(base.rstrip("/") + "/api/health", timeout=5) as response:
            status = response.status
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        print(json.dumps({"ok": False, "reason": f"HTTP {error.code}"}, ensure_ascii=True))
        return 1
    except urllib.error.URLError as error:
        print(json.dumps({"ok": False, "reason": f"unreachable: {error.reason}"}, ensure_ascii=True))
        return 1
    try:
        document = json.loads(body)
    except Exception:
        print(json.dumps({"ok": False, "reason": "response is not JSON"}, ensure_ascii=True))
        return 1
    if status != 200 or document.get("status") != "ok":
        print(json.dumps({"ok": False, "reason": f"unexpected status={status} body={document}"}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "status": status}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
