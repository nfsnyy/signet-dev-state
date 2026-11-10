import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, claim_task, cli_login, create_user, done_task, fresh_home,
    freeze_task, init_task, request, unique,
)

FP = "f" * 64
COMMIT = "abc123"


def ship(task_id, token, fingerprint=FP, commit=COMMIT):
    return request("POST", f"/api/tasks/{task_id}/ship", bearer=token,
                   body={"commit_hash": commit, "workspace_fingerprint": fingerprint})


def main():
    checker = Checker()
    try:
        alias = unique("t6sh")
        create_user(alias)
        token = cli_login(alias, fresh_home())

        draft_id = init_task(token, unique("t6draft"))
        status, _, _ = request("POST", f"/api/tasks/{draft_id}/ship", body={"commit_hash": COMMIT, "workspace_fingerprint": FP})
        checker.expect(status == 401, "anonymous ship must be 401", status)

        ready_id = init_task(token, unique("t6ready"))
        freeze_task(token, ready_id)
        sigt = claim_task(ready_id, token)
        status, _, _ = ship(ready_id, token)
        checker.expect(status == 403, "sigt on ship endpoint must be 403", status)
        status, _, _ = ship(draft_id, token)
        checker.expect(status in (400, 409), "non-Done task ship rejected", status)

        done_id = done_task(token, unique("t6done"))
        status, _, _ = ship(done_id, token)
        checker.expect(status in (400, 409), "ship with wrong fingerprint rejected", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
