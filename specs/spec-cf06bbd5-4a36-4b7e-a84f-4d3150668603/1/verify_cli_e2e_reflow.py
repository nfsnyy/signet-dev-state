import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, cli_login, create_user, fresh_home, ready_task, run_cli, task_events, unique


def main():
    checker = Checker()
    try:
        alias = unique("t5e2e")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5flow"))

        workspace = Path(tempfile.mkdtemp(prefix="signet-t5-e2e-"))
        result = run_cli("aidev-agent.py", ["claim", "--handoff", sigt, "--workspace", str(workspace)])
        checker.expect(result.returncode == 0, "cli claim lands workspace", (result.stdout or "")[-120:])

        report = workspace / "report.json"
        report.write_text(json.dumps({
            "implemented": "t5 e2e fixture",
            "ran": "cli claim + submit",
            "skipped": "n/a",
            "deviations": [],
            "collaboration_requests": [],
        }, ensure_ascii=True), encoding="utf-8")
        evidence = workspace / "evidence.txt"
        evidence.write_text("t5 e2e fixture evidence\n", encoding="utf-8")

        result = run_cli("aidev-agent.py", ["submit", "--workspace", str(workspace),
                                            "--report", str(report), "--evidence", str(evidence)])
        checker.expect(result.returncode == 0, "cli submit from workspace",
                       (result.stdout or result.stderr or "")[-200:])

        events = task_events(token, task_id)
        submitted = [e for e in events if e.get("event_type") == "task.submitted"]
        checker.expect(bool(submitted), "task.submitted recorded", [e.get("event_type") for e in events])
        if submitted:
            checker.expect(submitted[-1].get("actor") == alias, "submit attributed to token actor",
                           submitted[-1].get("actor"))
        status, _, detail = __import__("t5_common").request("GET", f"/api/tasks/{task_id}", bearer=token)
        state = ((detail or {}).get("result") or detail or {}).get("state")
        checker.expect(state == "Implemented", "task state Implemented after cli submit", state)
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
