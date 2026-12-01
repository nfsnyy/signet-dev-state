"""AC-06（must）：快速层整层绿（回归守护，T24/T26 整层执行类先例）。

子进程 `python -m tests.run quick`（cwd=SIGNET_PLATFORM_REPO 平台仓）整层执行，
断言退出码 0 且末行 JSON ok:true、count 与钉值一致（34，AC-05 同钉对账）。
声明 timeout_seconds=600（整层执行类单探针不可按案拆，§2.2/T24 先例；
T26 实测 96-98s，负载抖动宽松化）。
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import fixture_fail, platform_root, report  # noqa: E402

CASE = "case-quick-layer-green"
QUICK_LAYER_PIN = 34
INNER_TIMEOUT = 560


def main():
    started = time.monotonic()
    failures = []
    root = platform_root()
    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, "-m", "tests.run", "quick"],
            cwd=str(root), capture_output=True, text=True, encoding="utf-8",
            errors="replace", timeout=INNER_TIMEOUT, check=False, env=env)
    except subprocess.TimeoutExpired:
        return fixture_fail(f"快速层整层执行超 {INNER_TIMEOUT}s（环境异常）", started, CASE)
    if not bool(result.returncode == 0):
        tail = "\n".join(((result.stdout or "") + "\n" + (result.stderr or "")).splitlines()[-15:])
        failures.append(f"快速层退出码应 0，实际 {result.returncode}；尾部：{tail[-800:]}")
    document = None
    for line in reversed((result.stdout or "").strip().splitlines()):
        try:
            document = json.loads(line)
        except ValueError:
            continue
        break
    if not bool(isinstance(document, dict) and document.get("ok") is True):
        failures.append(f"快速层末行 verdict 非 ok:true：{(result.stdout or '').strip().splitlines()[-1:]}")
    elif not bool(document.get("count") == QUICK_LAYER_PIN):
        failures.append(f"快速层计数应 {QUICK_LAYER_PIN}，实际 {document.get('count')}")
    print(f"QUICK-LAYER exit={result.returncode} verdict={document}", flush=True)
    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": CASE}, ensure_ascii=False))
        sys.exit(1)
