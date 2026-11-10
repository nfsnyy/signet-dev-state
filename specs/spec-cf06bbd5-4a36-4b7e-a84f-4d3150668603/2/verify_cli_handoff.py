import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, cli_login, create_user, fresh_home, ready_task, run_cli, unique


def main():
    checker = Checker()
    try:
        alias = unique("t5hf")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5cli"))

        bad = "sigt-aGV2aWw-deadbeefdeadbeefdeadbeefdeadbeef"
        dead_base = {"SIGNET_BASE_URL": "http://127.0.0.1:9"}
        result = run_cli("aidev-agent.py", ["claim", "--handoff", bad, "--workspace", str(fresh_home())],
                         env_extra=dead_base)
        checker.expect(result.returncode != 0, "bad token rejected locally (dead base url proves no request)",
                       result.returncode)
        combined = (result.stdout or "") + (result.stderr or "")
        checker.expect("签" in combined or "sigt" in combined or "token" in combined.lower(),
                       "local rejection message mentions the token problem", combined[-120:])

        workspace = Path(tempfile.mkdtemp(prefix="signet-t5-ws-"))
        result = run_cli("aidev-agent.py", ["claim", "--handoff", sigt, "--workspace", str(workspace)])
        checker.expect(result.returncode == 0, "good token claim --handoff succeeds",
                       (result.stdout or result.stderr or "")[-200:])
        if result.returncode == 0:
            checker.expect((workspace / "task.md").is_file(), "task.md landed in workspace", sorted(p.name for p in workspace.iterdir()))
            checker.expect((workspace / ".signet-token").is_file(), ".signet-token written", None)
            contract_dir = workspace / "contract"
            checker.expect(contract_dir.is_dir() and any(contract_dir.iterdir()),
                           "contract assets landed", sorted(p.name for p in contract_dir.iterdir()) if contract_dir.is_dir() else None)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
