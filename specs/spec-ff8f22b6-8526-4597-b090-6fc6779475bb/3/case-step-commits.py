"""case-step-commits：AC-08 小步交付与可回退提交链（must，目标形态案——起草期红
为规格目标：基线之上尚无实现提交；实现完成后转绿；T20 同名案的 T21 目标领域版）。

结构探针：
  1. 基线 commit（b521de1）之上必须有多个实现提交（>= 4）——一次性全仓重写只有
     一笔，与"每一步只搬一个内聚领域"互斥；
  2. 每个提交的变更文件都必须落在目标领域内（aidev/projects.py、aidev/projects/**、
     signet_client.py、signet_client/**）——任何一步都不得夹带领域外改动，
     保证逐步可独立回退；
  3. 三个入口脚本、aidev/web/**、aidev/service*、tests/ 不得出现在任何提交里
     （T20 已交付模块与 CLI 薄壳零触碰钉名）。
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

    count = git_lines(["rev-list", "--count", f"{BASELINE_COMMIT}..HEAD"], cwd=str(root))
    if not bool(count.returncode == 0):
        failures.append(f"rev-list 失败: {count.stderr[-200:]}")
        return report(False, failures, started)
    try:
        commits = int(count.stdout.strip())
    except ValueError:
        commits = 0
    if not bool(commits >= 4):
        failures.append(f"基线之上实现提交数 {commits} < 4（小步交付底线，task-draft 钉名 7 步）")

    listing = git_lines(
        ["log", "--format=%H", f"{BASELINE_COMMIT}..HEAD"], cwd=str(root))
    if not bool(listing.returncode == 0):
        failures.append(f"git log 失败: {listing.stderr[-200:]}")
        return report(False, failures, started)

    for commit in [line.strip() for line in listing.stdout.splitlines() if line.strip()]:
        diff = git_lines(["diff", "--name-only", f"{commit}~1..{commit}"], cwd=str(root))
        if not bool(diff.returncode == 0):
            failures.append(f"提交 {commit[:8]} diff 失败")
            continue
        files = [line.strip() for line in diff.stdout.splitlines() if line.strip()]
        outside = [path for path in files if not allowed(path)]
        if not bool(not outside):
            failures.append(f"提交 {commit[:8]} 越出目标领域: {outside[:5]}")
        touched_entries = [p for p in files if p in ENTRY_SCRIPTS]
        if not bool(not touched_entries):
            failures.append(f"提交 {commit[:8]} 改动 CLI 入口薄壳: {touched_entries}")

    print(f"implementation_commits={commits}")
    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
