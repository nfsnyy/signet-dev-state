"""case-diff-scope：AC-07 重构 diff 范围护栏（must，现行即绿——基线时空 diff 通过；
T20 同名案的 T21 目标领域版）。

结构探针：
  1. SIGNET_PLATFORM_REPO 必须是包含 BASELINE_COMMIT（b521de1，T20 ship 后）的
     Git 工作副本；
  2. 相对基线 commit 的已跟踪变更（git diff --name-only）加未跟踪文件
     （git status --porcelain 解析）之并集，必须全部落在允许范围内：
     aidev/projects.py、aidev/projects/**、signet_client.py、signet_client/**；
  3. 三个入口脚本（aidev-agent.py / aidev-operator.py / aidev-admin.py）、
     aidev/web/**、aidev/service*、tests/、skills/ 与规范文档等一律不得出现——
     T20 已交付模块零触碰，且本任务不得夹带任何领域外改动；
  4. 兼容面落点保留：aidev/projects.py 与 signet_client.py 不得被删除——除非
     同名包目录（aidev/projects/ 或 signet_client/）已建立（包化迁移形态，
     公开导入面由 case-structure-projects / case-structure-client 钉住）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t21_common import (  # noqa: E402
    ALLOWED_FILES, ALLOWED_PREFIXES, BASELINE_COMMIT, ENTRY_SCRIPTS,
    git_lines, platform_root, report,
)


def allowed(path):
    return path.startswith(ALLOWED_PREFIXES) or path in ALLOWED_FILES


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
    touched_entries = sorted(path for path in changed if path in ENTRY_SCRIPTS)
    if not bool(not touched_entries):
        failures.append(f"CLI 入口薄壳被改动: {touched_entries}")
    deleted = git_lines(
        ["diff", "--name-only", "--diff-filter=D", BASELINE_COMMIT, "--",
         "aidev/projects.py", "signet_client.py"],
        cwd=str(root))
    if not bool(deleted.returncode == 0):
        failures.append(f"git diff --diff-filter=D 失败: {deleted.stderr[-200:]}")
    else:
        for gone in [line.strip() for line in deleted.stdout.splitlines() if line.strip()]:
            package_init = gone[:-3] + "/__init__.py" if gone.endswith(".py") else None
            if package_init and (root / package_init).is_file():
                continue  # 包化迁移形态：同名包已建立，公开落点由结构案钉住
            failures.append(f"兼容面落点被删除且未包化: {gone}")

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
