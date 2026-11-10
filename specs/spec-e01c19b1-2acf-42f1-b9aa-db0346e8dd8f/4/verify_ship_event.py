import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, cli_login, create_user, done_task, fresh_home,
    latest_verify_fingerprint, request, task_events, unique, workspace_fingerprint, repo_root,
)


def ship(task_id, token, fingerprint, commit):
    return request("POST", f"/api/tasks/{task_id}/ship", bearer=token,
                   body={"commit_hash": commit, "workspace_fingerprint": fingerprint})


def main():
    checker = Checker()
    try:
        alias = unique("t6ev")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        done_id = done_task(token, unique("t6evdone"))

        events = task_events(token, done_id)
        fingerprint = latest_verify_fingerprint(events)
        checker.expect(bool(fingerprint), "verify recorded a workspace fingerprint", None)
        if not fingerprint:
            raise RuntimeError("no fingerprint recorded; cannot continue")

        status, _, data = ship(done_id, token, fingerprint, "deadbeef1")
        checker.expect(status == 200 and (data or {}).get("ok"), "ship with correct fingerprint", status)
        events = task_events(token, done_id)
        shipped = [e for e in events if e.get("event_type") == "task.shipped"]
        checker.expect(bool(shipped), "task.shipped recorded", [e.get("event_type") for e in events][-4:])
        if shipped:
            payload = shipped[-1].get("payload") or {}
            checker.expect(payload.get("commit_hash") == "deadbeef1", "shipped payload keeps commit_hash", payload)

        status, _, data = ship(done_id, token, fingerprint, "deadbeef1")
        checker.expect(status == 200, "same-commit reship is idempotent", status)

        status, _, _ = ship(done_id, token, fingerprint, "deadbeef2")
        checker.expect(status in (400, 409), "different commit without new close rejected", status)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
