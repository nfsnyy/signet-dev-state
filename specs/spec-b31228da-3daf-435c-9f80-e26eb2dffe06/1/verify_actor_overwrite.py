import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import (
    Checker, claim_task, cli_login, create_user, fresh_home,
    freeze_task, init_task, request, task_events, unique,
)


def find_latest(events, keyword):
    matched = [event for event in events if keyword in str(event.get("event_type", ""))]
    return matched[-1] if matched else None


def main():
    checker = Checker()
    try:
        alias = unique("t2ow")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id = init_task(token, unique("mxow"))
        freeze_task(token, task_id)
        sigt = claim_task(task_id, token)

        status, _, _ = request("POST", f"/api/tasks/{task_id}/blocks", sigt=sigt,
                               body={"actor": "nfsnyy", "on_behalf_of": "nfsnyy",
                                     "reason": "overwrite probe", "evidence": []})
        checker.expect(status == 200, "sigt block accepted", status)
        events = task_events(token, task_id)
        blocked = find_latest(events, "block")
        checker.expect(blocked is not None, "block event recorded", None)
        if blocked:
            checker.expect(blocked.get("actor") == alias, "sigt block event actor is token actor",
                           blocked.get("actor"))
            checker.expect(blocked.get("on_behalf_of") == alias, "sigt block event on_behalf_of is token actor",
                           blocked.get("on_behalf_of"))

        status, _, _ = request("POST", f"/api/tasks/{task_id}/void", bearer=token,
                               body={"actor": "nfsnyy", "reason": "cancel"})
        checker.expect(status == 200, "operator void accepted", status)
        events = task_events(token, task_id)
        voided = find_latest(events, "void")
        checker.expect(voided is not None, "void event recorded", None)
        if voided:
            checker.expect(voided.get("actor") == alias, "CLI token event actor is the logged-in user",
                           voided.get("actor"))
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
