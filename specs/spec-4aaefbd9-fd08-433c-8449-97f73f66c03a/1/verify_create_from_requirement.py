import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, create_user, login_cookie, request, unique

RID = "iteration-3-platform"


def main():
    checker = Checker()
    try:
        alias = unique("t4fr")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, data = request("POST", "/api/tasks", cookie=cookie, body={
            "workspace": "ws-" + unique("t4req"),
            "title": "t4 from-requirement task",
            "requirement": RID,
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "create task with requirement", status)
        task_id = ((data or {}).get("result") or {}).get("task_id")

        if task_id:
            status, _, detail = request("GET", f"/api/tasks/{task_id}", cookie=cookie)
            requirement = ((detail or {}).get("result") or detail or {}).get("requirement")
            checker.expect(requirement == RID, "task requirement field matches", requirement)

            status, _, req = request("GET", f"/api/requirements/{RID}", cookie=cookie)
            result = (req or {}).get("result") or req or {}
            tasks = result.get("tasks") or []
            ids = [t.get("task_id") if isinstance(t, dict) else t for t in tasks]
            checker.expect(task_id in ids, "requirement reverse-lookup includes new task", ids[-3:])
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
