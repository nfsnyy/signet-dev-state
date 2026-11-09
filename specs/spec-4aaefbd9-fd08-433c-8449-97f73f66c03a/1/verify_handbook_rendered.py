import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, cli_login, create_user, fresh_home, implemented_task, init_task, login_cookie, request, unique

KEYWORDS = ("verify", "close", "SIGNET_PLATFORM_REPO", "SIGNET_BASE_URL")


def page_text(body):
    if isinstance(body, dict):
        return str(body.get("raw") or body)
    return str(body)


def main():
    checker = Checker()
    try:
        alias = unique("t4hb")
        create_user(alias)
        cookie = login_cookie(alias)
        token = cli_login(alias, fresh_home())

        done_id = implemented_task(token, unique("t4impl"))
        status, _, page = request("GET", f"/tasks/{done_id}", cookie=cookie)
        checker.expect(status == 200, "implemented task page renders", status)
        text = page_text(page)
        missing = [k for k in KEYWORDS if k not in text]
        checker.expect(not missing, "implemented page shows acceptance handbook", missing)

        draft_id = init_task(token, unique("t4draft"))
        status, _, page = request("GET", f"/tasks/{draft_id}", cookie=cookie)
        checker.expect(status == 200, "draft task page renders", status)
        text = page_text(page)
        checker.expect("verify --execute" not in text,
                       "draft page does not render implemented-only acceptance command block", None)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
