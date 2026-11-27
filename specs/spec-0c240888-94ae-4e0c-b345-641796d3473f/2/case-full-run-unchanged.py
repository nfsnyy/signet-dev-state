"""AC-03 must-not：既有全量运行方式不回归——python -m unittest discover -s tests
收集保持 75 案语义不变、与 run all --collect-only 收集一致（等价对账）；冻结件
钉名模块路径 tests.test_operator_skill / tests.test_skill /
tests.test_freeze_submit_gates 原样可解析（零文件迁移护栏）。

规格目标红：基线无 tests/run.py（all 档缺失能力即红；discover 面基线本绿，
集成进同一案是为了 all ≡ discover 等价对账）。
"""

import importlib
import subprocess
import sys
import time
import unittest

from case_t26_common import (
    PINNED_MODULE_PATHS,
    RUN_ENTRY_MODULE,
    TOTAL_COUNT,
    fixture_fail,
    last_json_line,
    report,
    run_probe,
    tests_dir,
)


def suite_count(suite):
    count = 0
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            count += suite_count(item)
        else:
            count += 1
    return count


def main():
    started = time.monotonic()
    failures = []

    try:
        rc, text = run_probe(
            ["-m", RUN_ENTRY_MODULE, "all", "--collect-only"], timeout=120)
    except subprocess.TimeoutExpired:
        return fixture_fail(started, "run all collect-only 超时")
    document = last_json_line(text)
    all_count = (document or {}).get("count")
    if rc != 0 or not document or not document.get("ok"):
        failures.append(
            f"run all collect-only 未结算 ok:true rc={rc} tail={text.strip()[-200:]!r}")
    elif all_count != TOTAL_COUNT:
        failures.append(f"run all 收集 {all_count} != 既有全量 {TOTAL_COUNT}")

    try:
        sys.path.insert(0, str(tests_dir().parent))
        loader = unittest.TestLoader()
        discovered = loader.discover(str(tests_dir()))
    except Exception as error:  # noqa: BLE001
        return fixture_fail(started, f"discover 收集前置失败: {error!r}")
    discover_count = suite_count(discovered)
    if discover_count != TOTAL_COUNT:
        failures.append(
            f"discover 收集 {discover_count} != 既有全量 {TOTAL_COUNT}"
            "（既有全量运行方式语义回归？）")
    if all_count is not None and all_count != discover_count:
        failures.append(
            f"run all 收集 {all_count} != discover 收集 {discover_count}"
            "（入口 all 与既有方式不等价）")

    for dotted in PINNED_MODULE_PATHS:
        try:
            importlib.import_module(dotted)
        except Exception as error:  # noqa: BLE001
            failures.append(f"冻结件钉名模块路径不可解析: {dotted} ({error!r})")

    return report(not failures, failures, started, extra={
        "discover_count": discover_count,
        "run_all_count": all_count,
    })


if __name__ == "__main__":
    sys.exit(main())
