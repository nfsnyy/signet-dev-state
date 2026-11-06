import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, create_user, request, unique, PASSWORD


def main():
    checker = Checker()
    try:
        alias = unique("t2lf")
        create_user(alias)

        status, _, _ = request("POST", "/api/login", body={"user": alias, "password": "wrong-pass"})
        checker.expect(status == 401, "wrong password gives 401", status)

        status, headers, data = request("POST", "/api/login", body={"user": alias, "password": PASSWORD})
        checker.expect(status == 200, "correct password gives 200", status)
        set_cookie = ""
        for key, value in (headers or {}).items():
            if key.lower() == "set-cookie":
                set_cookie = value
        checker.expect("httponly" in set_cookie.lower(), "session cookie is HttpOnly", set_cookie)
        checker.expect("samesite" in set_cookie.lower(), "session cookie declares SameSite", set_cookie)
        cookie_pair = set_cookie.split(";")[0].strip()
        checker.expect("=" in cookie_pair, "session cookie carries a value", set_cookie)

        status, headers, _ = request("GET", "/")
        checker.expect(status in (302, 301, 303), "GET / without cookie redirects", status)

        status, _, body = request("GET", "/", cookie=cookie_pair)
        checker.expect(status == 200, "GET / with cookie gives 200", status)
        rendered = json_text(body)
        checker.expect(alias in rendered, "overview page shows the logged-in alias", rendered[:120])
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


def json_text(body):
    if isinstance(body, dict):
        if "raw" in body:
            return str(body["raw"])
        return str(body)
    return str(body)


if __name__ == "__main__":
    sys.exit(main())
