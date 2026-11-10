import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, cli_login, create_user, fresh_home, ready_task, run_cli, unique


def main():
    checker = Checker()
    try:
        alias = unique("t5at")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5auto"))

        workspace = Path(tempfile.mkdtemp(prefix="signet-t5-auto-"))
        result = run_cli("aidev-agent.py", ["claim", "--handoff", sigt, "--workspace", str(workspace)])
        checker.expect(result.returncode == 0, "claim --handoff seeds workspace", (result.stdout or "")[-120:])

        result = run_cli("aidev-agent.py", ["status", "--workspace", str(workspace)])
        checker.expect(result.returncode == 0, "status auto-attaches token from workspace",
                       (result.stdout or result.stderr or "")[-200:])
        if result.returncode == 0:
            import json
            response = json.loads(result.stdout)
            checker.expect(response.get("ok") is True, "status ok", response)
            result_body = response.get("result") or {}
            checker.expect(result_body.get("task_id") == task_id, "status returns the token's task", result_body.get("task_id"))
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
