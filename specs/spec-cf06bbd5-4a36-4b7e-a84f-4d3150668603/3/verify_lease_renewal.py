import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import (
    Checker, claim_with_sigt, cli_login, create_user, fresh_home,
    ready_task, task_events, unique,
)


def lease_of(events):
    renewed = [e for e in events if "renew" in str(e.get("event_type", ""))]
    return renewed


def main():
    checker = Checker()
    try:
        alias = unique("t5rn")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5lease"))

        events = task_events(token, task_id)
        claimed = [e for e in events if e.get("event_type") == "task.claimed"]
        checker.expect(bool(claimed), "initial claim recorded", [e.get("event_type") for e in events])

        first, data = claim_with_sigt(task_id, sigt)
        checker.expect(first == 200 and (data or {}).get("ok"), "first sigt re-claim succeeds", first)
        first_expiry = ((data or {}).get("result") or {}).get("package", {}).get("lease_expires_at") \
            or ((data or {}).get("result") or {}).get("lease_expires_at")

        second, data2 = claim_with_sigt(task_id, sigt)
        checker.expect(second == 200 and (data2 or {}).get("ok"), "second sigt re-claim succeeds", second)
        second_expiry = ((data2 or {}).get("result") or {}).get("package", {}).get("lease_expires_at") \
            or ((data2 or {}).get("result") or {}).get("lease_expires_at")

        events = task_events(token, task_id)
        renewed = lease_of(events)
        checker.expect(bool(renewed), "lease.renewed event recorded", [e.get("event_type") for e in events])
        if first_expiry and second_expiry:
            checker.expect(second_expiry > first_expiry, "lease expiry extended",
                           {"first": first_expiry, "second": second_expiry})
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
