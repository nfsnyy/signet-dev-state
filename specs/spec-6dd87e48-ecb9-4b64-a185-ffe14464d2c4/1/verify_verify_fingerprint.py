import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, cli_login, create_user, done_task, fresh_home, task_events, unique


def main():
    checker = Checker()
    try:
        alias = unique("t6vf")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        done_id = done_task(token, unique("t6vfdone"))
        events = task_events(token, done_id)
        initial = next((e for e in reversed(events)
                        if str(e.get("event_type", "")).startswith("verification.")), None)
        checker.expect(initial is not None, "verification event exists", [e.get("event_type") for e in events][-4:])
        if initial:
            payload = initial.get("payload") or {}
            checker.expect(bool(payload.get("workspace_fingerprint")), "verification payload has workspace_fingerprint",
                           sorted(payload.keys()))
            checker.expect(len(str(payload.get("workspace_fingerprint", ""))) == 64, "fingerprint is sha256", None)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
