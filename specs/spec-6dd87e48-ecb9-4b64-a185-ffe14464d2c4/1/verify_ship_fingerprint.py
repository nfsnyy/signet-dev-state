import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, cli_login, create_user, done_task, fresh_home,
    latest_verify_fingerprint, request, task_events, unique,
)


def ship(task_id, token, fingerprint):
    return request("POST", f"/api/tasks/{task_id}/ship", bearer=token,
                   body={"commit_hash": "fp1", "workspace_fingerprint": fingerprint})


def main():
    checker = Checker()
    try:
        alias = unique("t6fp")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        done_id = done_task(token, unique("t6fpdone"))
        events = task_events(token, done_id)
        fingerprint = latest_verify_fingerprint(events)
        checker.expect(bool(fingerprint), "fingerprint recorded by verify", None)
        if not fingerprint:
            raise RuntimeError("no fingerprint recorded; cannot continue")

        wrong = ("0" if fingerprint[0] != "0" else "1") + fingerprint[1:]
        status, _, data = ship(done_id, token, wrong)
        checker.expect(status == 409, "mismatched fingerprint gives 409", status)
        if status == 409 and isinstance(data, dict):
            checker.expect(bool((data.get("error") or {}).get("code")), "409 carries platform error code", data)

        status, _, _ = ship(done_id, token, fingerprint)
        checker.expect(status == 200, "matching fingerprint accepted", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
