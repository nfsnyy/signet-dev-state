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
        alice = unique("t2lz")
        bob = unique("t2lz")
        create_user(alice)
        create_user(bob)
        alice_token = cli_login(alice, fresh_home())
        bob_token = cli_login(bob, fresh_home())
        task_id = init_task(alice_token, unique("mxlz"))
        freeze_task(alice_token, task_id)
        sigt = claim_task(task_id, alice_token)

        status, _, _ = request("POST", f"/api/tasks/{task_id}/blocks", sigt=sigt,
                               body={"reason": "lease holder probe", "evidence": []})
        checker.expect(status == 200, "lease holder verb allowed", status)

        status, _, _ = request("POST", f"/api/tasks/{task_id}/claims", bearer=bob_token, body={})
        checker.expect(status not in (200, 201), "claim by other actor with active lease rejected", status)

        status, _, _ = request("GET", f"/api/tasks/{task_id}/status", bearer=bob_token)
        checker.expect(status == 200, "operator token can still read events/status", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
