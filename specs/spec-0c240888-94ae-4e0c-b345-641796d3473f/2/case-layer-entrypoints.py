"""AC-02：按层运行入口服役——python -m tests.run {quick|integration|all}
[--collect-only] 三档收集数钉扎 34/41/75，末行 JSON 结算含 ok/layer/count。

规格目标红：基线无 tests/run.py（红理由=缺失能力本身）。
"""

import subprocess
import sys
import time

from case_t26_common import (
    INTEGRATION_COUNT,
    QUICK_COUNT,
    RUN_ENTRY_MODULE,
    TOTAL_COUNT,
    fixture_fail,
    last_json_line,
    report,
    run_probe,
)


def main():
    started = time.monotonic()
    failures = []
    counts = {}

    for layer, expected in (
        ("quick", QUICK_COUNT),
        ("integration", INTEGRATION_COUNT),
        ("all", TOTAL_COUNT),
    ):
        try:
            rc, text = run_probe(
                ["-m", RUN_ENTRY_MODULE, layer, "--collect-only"], timeout=120)
        except subprocess.TimeoutExpired:
            return fixture_fail(started, f"入口 collect-only 超时: {layer}")
        document = last_json_line(text)
        counts[layer] = (document or {}).get("count")
        if rc != 0 or not document or not document.get("ok"):
            failures.append(
                f"入口 collect-only 未结算 ok:true: layer={layer} rc={rc} "
                f"tail={text.strip()[-200:]!r}")
            continue
        if document.get("layer") != layer:
            failures.append(
                f"入口结算 layer 字段不符: {document.get('layer')} != {layer}")
        if document.get("count") != expected:
            failures.append(
                f"入口收集数 {document.get('count')} != 钉扎 {expected}: {layer}")

    return report(not failures, failures, started, extra={"counts": counts})


if __name__ == "__main__":
    sys.exit(main())
