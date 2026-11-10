import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import (
    Checker, cli_login, create_user, done_task, fresh_home, repo_root, run_cli, unique,
)


def main():
    checker = Checker()
    try:
        alias = unique("t6cl")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        done_id = done_task(token, unique("t6cldone"))

        root = Path(tempfile.mkdtemp(prefix="signet-t6-git-"))
        bare = root / "origin.git"
        clone = root / "clone"
        subprocess.run(["git", "init", "--bare", str(bare)], capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "clone", str(bare), str(clone)], capture_output=True, timeout=30, check=False)
        for command in (["git", "config", "user.name", "t6"], ["git", "config", "user.email", "t6@example.invalid"]):
            subprocess.run(command, cwd=clone, capture_output=True, timeout=30, check=False)
        probe = clone / "probe.txt"
        probe.write_text("t6 ship fixture\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=clone, capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "commit", "-m", "seed"], cwd=clone, capture_output=True, timeout=30, check=False)
        subprocess.run(["git", "push", "origin", "main"], cwd=clone, capture_output=True, timeout=30, check=False)

        probe2 = clone / "shipped.txt"
        probe2.write_text("uncommitted work\n", encoding="utf-8")

        result = run_cli("aidev-operator.py", [
            "ship", "--repo", "x", "--task-id", done_id,
        ], env_extra={"SIGNET_PLATFORM_REPO": str(clone), "SIGNET_BASE_URL": __import__("os").environ.get("SIGNET_BASE_URL", "")}, timeout=60)
        checker.expect(result.returncode == 0, "cli ship executes",
                       (result.stdout or result.stderr or "")[-250:])

        log = subprocess.run(["git", "--git-dir", str(bare), "log", "--oneline", "-3"],
                             capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False)
        checker.expect("uncommitted work" in subprocess.run(
            ["git", "--git-dir", str(bare), "show", "HEAD:shipped.txt"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30, check=False).stdout,
            "pushed commit contains the uncommitted file", log.stdout or "")
        checker.expect(done_id[:12] in (log.stdout or "") or "task-" in (log.stdout or ""),
                       "commit message references the task", log.stdout or "")

        result = run_cli("aidev-operator.py", [
            "ship", "--repo", "x", "--task-id", done_id,
        ], env_extra={"SIGNET_PLATFORM_REPO": str(clone)}, timeout=60)
        checker.expect(result.returncode == 0, "second ship with clean tree is idempotent noop",
                       (result.stdout or result.stderr or "")[-200:])
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
