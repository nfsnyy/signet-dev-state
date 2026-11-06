import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_common import Checker, all_tasks, create_user, login_cookie, request, unique

RID = "iteration-3-platform"


def page_text(body):
    if isinstance(body, dict):
        return str(body.get("raw") or body)
    return str(body)


def main():
    checker = Checker()
    try:
        alias = unique("t3pg")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, overview = request("GET", "/", cookie=cookie)
        checker.expect(status == 200, "GET / with cookie", status)
        text = page_text(overview)
        tasks = all_tasks()
        states = {}
        for meta in tasks.values():
            states[meta.get("state", "?")] = states.get(meta.get("state", "?"), 0) + 1
        for state, count in states.items():
            checker.expect(str(count) in text, f"overview shows count for state {state}", states)

        status, _, listing = request("GET", "/requirements", cookie=cookie)
        checker.expect(status == 200, "GET /requirements with cookie", status)
        checker.expect("iteration-3-platform" in page_text(listing), "requirements page lists the requirement",
                       page_text(listing)[:120])

        status, _, detail_page = request("GET", f"/requirements/{RID}", cookie=cookie)
        checker.expect(status == 200, "GET requirement page with cookie", status)
        detail_text = page_text(detail_page)
        checker.expect("平台产品化" in detail_text or "把已验证的 MVP" in detail_text,
                       "detail page renders requirement body", detail_text[:120])

        for path in ("/", "/requirements", f"/requirements/{RID}"):
            status, headers, _ = request("GET", path)
            checker.expect(status in (302, 301, 303), f"anonymous GET {path} redirects", status)
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
