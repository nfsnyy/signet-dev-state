import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, claim_task, cli_login, create_user, freeze_task, fresh_home,
    init_task, request, run_cli, state_repo, submit_task, task_events, unique,
)


def main():
    checker = Checker()
    try:
        alias = unique("t6cs")
        create_user(alias)
        token = cli_login(alias, fresh_home())

        root = Path(tempfile.mkdtemp(prefix="signet-t6-cs-"))
        bare = root / "origin.git"
        clone = root / "clone"
        subprocess.run(["git", "init", "--bare", str(bare)], capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "clone", str(bare), str(clone)], capture_output=True, timeout=30, check=False)
        for command in (["git", "config", "user.name", "t6"], ["git", "config", "user.email", "t6@example.invalid"]):
            subprocess.run(command, cwd=clone, capture_output=True, timeout=30, check=False)
        (clone / "seed.txt").write_text("seed\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=clone, capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "commit", "-m", "seed"], cwd=clone, capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "push", "origin", "main"], cwd=clone, capture_output=True, timeout=30, check=False)
        (clone / "feature.txt").write_text("work\n", encoding="utf-8")

        task_id = init_task(token, unique("t6cstask"))
        freeze_task(token, task_id)
        sigt = claim_task(task_id, token)
        submit_task(task_id, sigt, report_text="close --ship fixture")

        result = run_cli("aidev-operator.py", [
            "close", "--repo", str(state_repo()), "--task-id", task_id,
            "--decision", "accept", "--actor", "nfsnyy",
            "--reason", "t6 close --ship", "--push", "--ship",
        ], env_extra={"SIGNET_PLATFORM_REPO": str(clone)}, timeout=90)
        checker.expect(result.returncode == 0, "close --ship succeeds",
                       (result.stdout or result.stderr or "")[-250:])

        events = task_events(token, task_id)
        types = [e.get("event_type") for e in events]
        checker.expect("task.closed" in types, "task.closed recorded", types[-4:])
        checker.expect("task.shipped" in types, "task.shipped recorded", types[-4:])

        pushed = subprocess.run(["git", "--git-dir", str(bare), "show", "HEAD:feature.txt"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
        checker.expect("work" in (pushed.stdout or ""), "feature file pushed via close --ship", pushed.stderr or "")
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
