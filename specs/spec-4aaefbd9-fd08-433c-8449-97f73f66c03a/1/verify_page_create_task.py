import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, create_user, login_cookie, request, unique


def main():
    checker = Checker()
    try:
        alias = unique("t4pc")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, data = request("POST", "/api/tasks", cookie=cookie, body={
            "workspace": "ws-" + unique("t4create"),
            "title": "t4 page-created task",
            "requirement": "t4-fixture",
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "page creates task via session", status)
        task_id = ((data or {}).get("result") or {}).get("task_id")

        if task_id:
            status, _, detail = request("GET", f"/api/tasks/{task_id}", cookie=cookie)
            owner = ((detail or {}).get("result") or detail or {}).get("owner")
            checker.expect(owner == alias, "owner is the logged-in user (request body overridden)", owner)

            status, _, events = request("GET", f"/api/tasks/{task_id}/events", cookie=cookie)
            events_list = ((events or {}).get("result") or {}).get("events") or []
            creator = next((e for e in reversed(events_list) if e.get("event_type") == "task.initialized"), None)
            checker.expect(creator is not None and creator.get("actor") == alias,
                           "event attribution is the logged-in user", creator.get("actor") if creator else None)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
