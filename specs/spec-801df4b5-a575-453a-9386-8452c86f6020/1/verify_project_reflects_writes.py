import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_common import Checker, cli_login, create_user, fresh_home, login_cookie, request, unique


def read_project(cookie):
    status, _, data = request("GET", "/api/project", cookie=cookie)
    if status != 200:
        raise RuntimeError(f"GET /api/project failed: {status}")
    return (data or {}).get("result") or data or {}


def main():
    checker = Checker()
    try:
        alias = unique("t3rw")
        create_user(alias)
        cookie = login_cookie(alias)
        token = cli_login(alias, fresh_home())

        before = read_project(cookie)
        counts_before = before.get("task_counts") or {}
        total_before = sum(counts_before.values())
        commit_before = before.get("commit")
        pending_before = {item.get("task_id") if isinstance(item, dict) else item
                          for item in (before.get("pending_verification") or [])}

        status, _, data = request("POST", "/api/tasks", bearer=token, body={
            "workspace": "ws-" + unique("t3reflect"),
            "title": "t3 reflects-writes probe",
            "requirement": "t2-auth-fixture",
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "init-task via API", status)
        task_id = ((data or {}).get("result") or {}).get("task_id")

        after = read_project(cookie)
        counts_after = after.get("task_counts") or {}
        total_after = sum(counts_after.values())
        checker.expect(total_after == total_before + 1, "task total +1 after init-task",
                       {"before": total_before, "after": total_after})
        checker.expect(after.get("commit") != commit_before, "commit identifier changed",
                       {"before": commit_before, "after": after.get("commit")})
        if task_id:
            pending_after = {item.get("task_id") if isinstance(item, dict) else item
                             for item in (after.get("pending_verification") or [])}
            checker.expect(task_id not in pending_after, "new Draft task must not appear in pending_verification",
                           sorted(pending_after))
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
