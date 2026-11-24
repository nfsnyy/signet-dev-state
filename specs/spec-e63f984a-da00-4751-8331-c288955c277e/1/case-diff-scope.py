"""case-diff-scope：AC-06 重构 diff 范围护栏（must，现行即绿——基线时空 diff 通过）。

结构探针：
  1. SIGNET_PLATFORM_REPO 必须是包含 BASELINE_COMMIT 的 Git 工作副本；
  2. 相对基线 commit 的已跟踪变更（git diff --name-only）加未跟踪文件
     （git status --porcelain 解析）之并集，必须全部落在允许范围内：
     aidev/web/**、aidev/service.py、aidev/service/**；
  3. projects.py、signet_client.py、tests/、技能与规范文档等一律不得出现——
     REQ-3 明确不纳入本任务，且本任务不得夹带任何其它改动；
  4. 变更不得删除 aidev/web/app.py 本身（create_app 的公开落点必须保留）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import BASELINE_COMMIT, git_lines, platform_root, report  # noqa: E402

ALLOWED_PREFIXES = ("aidev/web/", "aidev/service/")


def allowed(path):
    return path.startswith(ALLOWED_PREFIXES) or path == "aidev/service.py"


def main():
    started = time.monotonic()
    failures = []
    root = platform_root()

    probe = git_lines(["rev-parse", "--git-dir"], cwd=str(root))
    if not bool(probe.returncode == 0):
        failures.append(f"SIGNET_PLATFORM_REPO 不是 Git 工作副本: {probe.stderr[-200:]}")
        return report(False, failures, started)
    has_base = git_lines(["cat-file", "-e", BASELINE_COMMIT + "^{commit}"], cwd=str(root))
    if not bool(has_base.returncode == 0):
        failures.append(f"平台仓缺少基线 commit {BASELINE_COMMIT}")

    changed = set()
    diff = git_lines(["diff", "--name-only", BASELINE_COMMIT, "--", "."], cwd=str(root))
    if not bool(diff.returncode == 0):
        failures.append(f"git diff 失败: {diff.stderr[-200:]}")
    else:
        changed |= {line.strip() for line in diff.stdout.splitlines() if line.strip()}

    status = git_lines(["status", "--porcelain", "--untracked-files=all", "--", "."], cwd=str(root))
    if not bool(status.returncode == 0):
        failures.append(f"git status 失败: {status.stderr[-200:]}")
    else:
        for line in status.stdout.splitlines():
            if not line:
                continue
            entry = line[3:].strip().strip('"')
            if " -> " in entry:
                entry = entry.split(" -> ")[-1].strip().strip('"')
            changed.add(entry)

    outside = sorted(path for path in changed if not allowed(path))
    if not bool(not outside):
        failures.append(f"diff 越出目标领域: {outside[:8]}")
    forbidden = [p for p in changed if p in ("aidev/projects.py", "signet_client.py")]
    if not bool(not forbidden):
        failures.append(f"REQ-3 文件被改动: {forbidden}")
    deleted_app = git_lines(
        ["diff", "--name-only", "--diff-filter=D", BASELINE_COMMIT, "--", "aidev/web/app.py"],
        cwd=str(root))
    if not bool(deleted_app.returncode == 0 and not deleted_app.stdout.strip()):
        failures.append("aidev/web/app.py 不得被删除（create_app 公开落点）")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
