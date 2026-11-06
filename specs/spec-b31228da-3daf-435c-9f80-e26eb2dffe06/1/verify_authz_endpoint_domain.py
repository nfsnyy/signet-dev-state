import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import (
    Checker, claim_task, cli_login, create_user, fresh_home,
    freeze_task, init_task, request, unique,
)


def main():
    checker = Checker()
    try:
        alias = unique("t2ep")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id = init_task(token, unique("mxep"))
        freeze_task(token, task_id)
        sigt = claim_task(task_id, token)

        probes = [
            ("POST", f"/api/tasks/{task_id}/freeze", {"h1_actor": "nfsnyy"}),
            ("POST", f"/api/tasks/{task_id}/verify", {}),
            ("POST", f"/api/tasks/{task_id}/close", {"decision": "accept"}),
            ("POST", "/api/tasks", {"workspace": "ws-x", "title": "x", "requirement": "r", "owner": "nfsnyy"}),
            ("GET", "/api/inbox", None),
        ]
        failures = []
        for method, path, body in probes:
            status, _, _ = request(method, path, sigt=sigt, body=body)
            if status != 403:
                failures.append({"path": path, "status": status})
        checker.expect(not failures, "sigt on operator endpoints must be 403", failures)

        status, _, _ = request("GET", f"/api/tasks/{task_id}/status", sigt=sigt)
        checker.expect(status == 200, "sigt on its own agent status endpoint is allowed", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
