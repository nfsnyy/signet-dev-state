import hashlib
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import (
    Checker,
    claim_task,
    cli_login,
    create_user,
    freeze_task,
    fresh_home,
    init_task,
    request,
    run_cli,
    state_repo,
    unique,
)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    checker = Checker()
    try:
        hints = state_repo() / "hints.md"
        checker.expect(hints.is_file(), "state repo root has hints.md", str(hints))
        expected = sha(hints) if hints.is_file() else None

        alias = unique("t5hints")
        create_user(alias)
        token = cli_login(alias, fresh_home())

        ws1 = Path(tempfile.mkdtemp(prefix="signet-t5-h1-"))
        status, _, data = request("POST", "/api/tasks", bearer=token, body={
            "workspace": str(ws1),
            "title": "hints injection fixture",
            "requirement": "t5-fixture",
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "init-task with workspace ok", data)
        got1 = ws1 / "hints.md"
        checker.expect(got1.is_file(), "init-task workspace carries hints.md",
                       sorted(p.name for p in ws1.iterdir()) if ws1.is_dir() else None)
        if got1.is_file() and expected:
            checker.expect(sha(got1) == expected, "init-task hints.md sha256 matches state repo")

        task_id = init_task(token, unique("t5h2"))
        freeze_task(token, task_id)
        sigt = claim_task(task_id, token)
        ws2 = Path(tempfile.mkdtemp(prefix="signet-t5-h2-"))
        result = run_cli("aidev-agent.py", ["claim", "--handoff", sigt, "--workspace", str(ws2)])
        checker.expect(result.returncode == 0, "claim --handoff succeeds",
                       (result.stdout or result.stderr or "")[-160:])
        got2 = ws2 / "hints.md"
        checker.expect(got2.is_file(), "handoff workspace carries hints.md",
                       sorted(p.name for p in ws2.iterdir()) if ws2.is_dir() else None)
        if got2.is_file() and expected:
            checker.expect(sha(got2) == expected, "handoff hints.md sha256 matches state repo")
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
