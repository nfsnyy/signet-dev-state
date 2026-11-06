import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_common import Checker, create_user, login_cookie, request, unique

PATHS = ("/api/project", "/api/requirements", "/api/requirements/iteration-3-platform")


def main():
    checker = Checker()
    try:
        for path in PATHS:
            status, _, _ = request("GET", path)
            checker.expect(status == 401, f"anonymous GET {path} must be 401", status)

        alias = unique("t3gd")
        create_user(alias)
        cookie = login_cookie(alias)
        for path in PATHS:
            status, _, _ = request("GET", path, cookie=cookie)
            checker.expect(status == 200, f"GET {path} with cookie", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
