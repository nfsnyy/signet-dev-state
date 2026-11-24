"""AC-08 回归：内置项目五段报告与既有 local close --ship（add/commit/push）保持。"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = os.environ["SIGNET_PLATFORM_REPO"]
sys.path.insert(0, PLATFORM)
from case_t18_common import Checker, report_doc  # noqa: E402
from aidev.domain import validate_report  # noqa: E402
from signet_client import local_git_ship  # noqa: E402


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=30)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    try:
        validate_report(report_doc("omit"))
    except Exception as error:  # noqa: BLE001
        checker.expect(False, "内置项目既有五段报告不得被新 code 要求误伤", str(error))
    with tempfile.TemporaryDirectory(prefix="aidev-t18-builtin-") as temporary:
        root = Path(temporary)
        remote = root / "remote.git"
        work = root / "work"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(remote)], capture_output=True, check=True)
        subprocess.run(["git", "clone", str(remote), str(work)], capture_output=True, check=True)
        git(work, "symbolic-ref", "HEAD", "refs/heads/main")
        git(work, "config", "user.name", "t18-regression")
        git(work, "config", "user.email", "t18-regression@example.invalid")
        (work / "tracked.txt").write_text("base\n", encoding="utf-8")
        git(work, "add", "tracked.txt")
        git(work, "commit", "-m", "base")
        git(work, "push", "origin", "main")
        (work / "new-file.txt").write_text("legacy ship collects this\n", encoding="utf-8")
        previous = os.environ.get("SIGNET_PLATFORM_REPO")
        os.environ["SIGNET_PLATFORM_REPO"] = str(work)
        try:
            result = local_git_ship("task-t18-regression")
        except Exception as error:  # noqa: BLE001
            checker.expect(False, "内置项目 local_git_ship 回归", str(error))
            result = {}
        finally:
            if previous is not None:
                os.environ["SIGNET_PLATFORM_REPO"] = previous
        head = git(work, "rev-parse", "HEAD").stdout.strip()
        remote_head = git(remote, "rev-parse", "refs/heads/main").stdout.strip()
        checker.expect(result.get("committed") is True and result.get("pushed") is True,
                       "内置项目旧 ship 仍 add/commit/push", result)
        checker.expect(bool(head) and head == remote_head and result.get("commit_hash") == head,
                       "内置项目旧 ship 本地与远端 commit 一致", {"head": head, "remote": remote_head})
        names = git(remote, "ls-tree", "-r", "--name-only", head).stdout.splitlines()
        checker.expect("new-file.txt" in names, "内置项目旧 add -A 行为作为兼容锚保持", names)
    print(json.dumps({"ok": not checker.failures, "failures": checker.failures}, ensure_ascii=False))
    return 1 if checker.failures else 0


if __name__ == "__main__":
    sys.exit(main())
