"""case-baseline-count：AC-06 全量 unittest 基线只增不减（must，现行即绿）。

基线快照（基线 commit 7360df10 实机统计）：tests/ 下 17 个测试文件、75 个
测试方法。全量执行归【人工】（AC-09，verify 由验收人直跑并留证），本案以
零执行成本钉住"只增不减"与"测试套件可收集"两条机测红线：

  1. unittest discover 必须成功收集（导入全部测试模块——任何公开导入破坏、
     语法破坏、模块缺失都会在这里暴露）；
  2. 收集到的测试方法数 >= 75 且只增不减；
  3. 钉名的 17 个历史测试文件全部存在且各自至少含 1 个测试方法
     （Web/service 触及领域历史回归清单的文件级底线）。
"""
import sys
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import load_aidev, platform_root, report  # noqa: E402

BASELINE_TOTAL = 75
HISTORICAL_SUITES = [
    "test_clone_maintenance",
    "test_collaboration",
    "test_core_workflow",
    "test_evidence_project_routing",
    "test_execution",
    "test_freeze_submit_gates",
    "test_git_credential_hygiene",
    "test_global_task_location_boundary",
    "test_init_repository",
    "test_lifecycle",
    "test_operator_skill",
    "test_project",
    "test_refreeze",
    "test_skill",
    "test_sync_conflicts",
    "test_verify_async_wiring",
    "test_veto",
]


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    root = platform_root()
    tests_dir = root / "tests"
    if not bool(tests_dir.is_dir()):
        failures.append("tests/ 目录缺失")
        return report(False, failures, started)

    loader = unittest.TestLoader()
    try:
        suite = loader.discover(str(tests_dir), top_level_dir=str(root))
    except Exception as error:  # noqa: BLE001 - 需诊断信息
        failures.append(f"测试套件收集失败: {type(error).__name__}: {error}")
        return report(False, failures, started)

    count = suite.countTestCases()
    if not bool(count >= BASELINE_TOTAL):
        failures.append(f"测试数 {count} < 基线 {BASELINE_TOTAL}（只增不减被违反）")

    for stem in HISTORICAL_SUITES:
        path = tests_dir / f"{stem}.py"
        if not bool(path.is_file()):
            failures.append(f"历史回归套件缺失: tests/{stem}.py")
            continue
        text = path.read_text(encoding="utf-8")
        if not bool(f"def test_" in text):
            failures.append(f"历史回归套件无测试方法: tests/{stem}.py")

    print(f"collected_test_cases={count}")
    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
