"""AC-02：快速层分钟级全绿——python -m tests.run quick 整层执行，退出码 0、
unittest 结算 OK、墙钟 ≤5 分钟（分钟级口径；基线实测 102s，目标全绿轮预估 ≤150s）。

整层执行=单探针，无法按案拆（拆案只分摊探针、不得裁剪探针全集），按 T24 先例
声明运行期上限 cases[].timeout_seconds=300（对账条款见 verify_notes 第 6 条）。

规格目标红：基线无入口；且既有基线红 1 例（test_operator_verbs_match_cli，
ship 动词漂移）由实现轮入场核对（裁决项，见 verify_notes 第 5 条）。
"""

import re
import subprocess
import sys
import time

from case_t26_common import (
    QUICK_BUDGET_SECONDS,
    QUICK_COUNT,
    RUN_ENTRY_MODULE,
    fixture_fail,
    last_json_line,
    report,
    run_probe,
)


def main():
    started = time.monotonic()
    failures = []
    try:
        rc, text = run_probe(["-m", RUN_ENTRY_MODULE, "quick"],
                             timeout=QUICK_BUDGET_SECONDS + 60)
    except subprocess.TimeoutExpired:
        return fixture_fail(started, f"快速层执行超 {QUICK_BUDGET_SECONDS + 60}s")

    wall = time.monotonic() - started
    if rc != 0:
        failures.append(
            f"快速层入口非零退出 rc={rc} tail={text.strip()[-300:]!r}")
    settlement = last_json_line(text)
    if not settlement or not settlement.get("ok"):
        failures.append(f"入口末行 JSON 未结算 ok:true: {settlement!r}")
    else:
        if settlement.get("layer") != "quick":
            failures.append(f"结算 layer 字段不符: {settlement.get('layer')}")
        if settlement.get("count") not in (None, QUICK_COUNT):
            failures.append(
                f"结算 count {settlement.get('count')} != 快速层钉扎 {QUICK_COUNT}")
    if "OK" not in text:
        failures.append("unittest 结算未出现 OK（快速层非全绿）")
    match = re.search(r"Ran (\d+) tests? in", text)
    if not match:
        failures.append("未解析到 unittest Ran 计数行")
    elif int(match.group(1)) != QUICK_COUNT:
        failures.append(
            f"执行用例数 {match.group(1)} != 快速层钉扎 {QUICK_COUNT}")
    if wall > QUICK_BUDGET_SECONDS:
        failures.append(
            f"快速层墙钟 {round(wall, 1)}s 超分钟级预算 {QUICK_BUDGET_SECONDS}s")

    return report(not failures and rc == 0, failures, started, extra={
        "wall_seconds": round(wall, 1),
        "budget_seconds": QUICK_BUDGET_SECONDS,
    })


if __name__ == "__main__":
    sys.exit(main())
