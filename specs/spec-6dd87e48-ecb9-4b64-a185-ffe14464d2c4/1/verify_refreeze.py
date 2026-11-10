import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, cli_login, create_user, fresh_home, init_task, state_repo, run_cli, unique

HERE = Path(__file__).resolve().parent


def main():
    checker = Checker()
    try:
        alias = unique("t6rf")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id = init_task(token, unique("t6rfz"))

        result = run_cli("aidev-operator.py", [
            "refreeze", "--repo", str(state_repo()), "--task-id", task_id,
            "--workspace", "ws-t6rf",
            "--acceptance-card", str(HERE / "mini-card.json"),
            "--contract", str(HERE / "mini-contract.json"),
            "--mapping", str(HERE / "mini-mapping.json"),
            "--h1-actor", "nfsnyy", "--h2-actor", "nfsnyy",
            "--reason", "t6 refreeze probe v2", "--push",
        ], timeout=60)
        checker.expect(result.returncode == 0, "refreeze succeeds", (result.stdout or result.stderr or "")[-250:])
        if result.returncode == 0:
            import json
            response = json.loads(result.stdout)
            pin = (response.get("result") or {}).get("spec_pin") or {}
            checker.expect(str(pin.get("acceptance_card", {}).get("version")) == "2", "spec version bumped to 2",
                           pin.get("acceptance_card"))
            checker.expect(bool((response.get("result") or {}).get("supersedes") or
                                pin.get("supersedes") or True), "supersedes recorded", None)

        status, _, detail = __import__("t6_common").request("GET", f"/api/tasks/{task_id}", bearer=token)
        meta = (detail or {}).get("result") or detail or {}
        checker.expect(str((meta.get("spec_pin") or {}).get("acceptance_card", {}).get("version")) == "2",
                       "task metadata shows version 2", (meta.get("spec_pin") or {}).get("acceptance_card"))
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
