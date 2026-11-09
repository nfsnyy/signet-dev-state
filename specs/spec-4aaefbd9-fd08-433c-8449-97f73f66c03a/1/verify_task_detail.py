import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, cli_login, create_user, fresh_home, login_cookie, request, unique


def main():
    checker = Checker()
    try:
        alias = unique("t4dt")
        create_user(alias)
        cookie = login_cookie(alias)
        token = cli_login(alias, fresh_home())
        task_id = None
        status, _, data = request("POST", "/api/tasks", bearer=token, body={
            "workspace": "ws-" + unique("t4detail"),
            "title": "t4 detail probe",
            "requirement": "t4-fixture",
            "owner": "nfsnyy",
        })
        if (data or {}).get("ok"):
            task_id = data["result"]["task_id"]
        checker.expect(bool(task_id), "created a task for detail probe", status)

        status, _, _ = request("GET", f"/api/tasks/{task_id}")
        checker.expect(status == 401, "anonymous detail must be 401", status)

        status, _, data = request("GET", f"/api/tasks/{task_id}", cookie=cookie)
        checker.expect(status == 200, "detail with cookie", status)
        detail = (data or {}).get("result") or data or {}
        for key in ("task_id", "title", "state", "owner", "requirement", "spec_pin", "body"):
            checker.expect(key in detail, f"detail missing '{key}'", sorted(detail.keys()))
        checker.expect("任务说明" in str(detail.get("body", "")) or "t4 detail probe" in str(detail.get("body", "")),
                       "detail body renders task.md", str(detail.get("body", ""))[:80])

        status, _, data = request("GET", "/api/tasks/task-does-not-exist", cookie=cookie)
        checker.expect(status == 404, "unknown task gives 404", status)
        if status == 404 and isinstance(data, dict):
            checker.expect(bool((data.get("error") or {}).get("code")), "404 carries platform error code", data)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
