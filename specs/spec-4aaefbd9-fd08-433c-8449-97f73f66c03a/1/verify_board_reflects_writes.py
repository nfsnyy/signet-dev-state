import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, cli_login, create_user, fresh_home, login_cookie, request, unique


def board_ids(cookie):
    status, _, data = request("GET", "/api/tasks", cookie=cookie)
    if status != 200:
        raise RuntimeError(f"board fetch failed: {status}")
    result = (data or {}).get("result") or data or {}
    items = result if isinstance(result, list) else result.get("tasks") or []
    return items


def main():
    checker = Checker()
    try:
        alias = unique("t4rw")
        create_user(alias)
        cookie = login_cookie(alias)
        token = cli_login(alias, fresh_home())

        task_id = None
        status, _, data = request("POST", "/api/tasks", bearer=token, body={
            "workspace": "ws-" + unique("t4board"),
            "title": "t4 board reflects probe",
            "requirement": "t4-fixture",
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "init-task via API", status)
        if (data or {}).get("ok"):
            task_id = data["result"]["task_id"]

        items = board_ids(cookie)
        entry = next((i for i in items if i.get("task_id") == task_id), None)
        checker.expect(entry is not None, "new task appears on board", task_id)
        if entry:
            checker.expect(entry.get("state") == "Draft", "new task is Draft", entry.get("state"))
            checker.expect("requirement" in entry, "board entry carries requirement", sorted(entry.keys()))
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
