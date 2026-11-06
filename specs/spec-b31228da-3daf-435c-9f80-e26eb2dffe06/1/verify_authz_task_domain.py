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
        alias = unique("t2td")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_a = init_task(token, unique("mxa"))
        task_b = init_task(token, unique("mxb"))
        freeze_task(token, task_a)
        freeze_task(token, task_b)
        sigt_a = claim_task(task_a, token)

        failures = []
        probes = [
            ("GET", f"/api/tasks/{task_b}/status"),
            ("GET", f"/api/tasks/{task_b}/events"),
            ("POST", f"/api/tasks/{task_b}/claims"),
            ("POST", f"/api/tasks/{task_b}/blocks"),
        ]
        for method, path in probes:
            body = {} if method == "POST" else None
            status, _, _ = request(method, path, sigt=sigt_a, body=body)
            if status != 403:
                failures.append({"path": path, "status": status})
        checker.expect(not failures, "task A sigt on task B endpoints must be 403", failures)

        status, _, _ = request("GET", f"/api/tasks/{task_a}/status", sigt=sigt_a)
        checker.expect(status == 200, "sigt on its own task stays allowed", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
