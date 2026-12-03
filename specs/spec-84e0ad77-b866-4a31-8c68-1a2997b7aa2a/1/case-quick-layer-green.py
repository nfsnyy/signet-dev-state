"""AC-08（must，现行即绿守护）：快速层整层绿。

子进程 python -m tests.run quick（cwd=平台仓）整层执行退出码 0、末行 JSON
verdict ok:true、count=34 钉值对账——写端点解析改造（AC-01~AC-05）后既有 34 案
零回退，尤其 workspace 通道消费面按裁定-1 双轨口径的适配。整层执行类
（T24/T26/T33/T34/T35 先例，单探针不可按案拆）声明 timeout_seconds=600。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import fixture_fail, platform_root, report  # noqa: E402


def main():
    started = time.monotonic()
    case = "case-quick-layer-green"
    failures = []
    try:
        result = subprocess.run(
            [sys.executable, "-m", "tests.run", "quick"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=560, check=False, cwd=str(platform_root()))
    except subprocess.TimeoutExpired:
        return fixture_fail("快速层整层执行超时（560s）", started, case)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具快速层执行失败：{error!r}", started, case)

    last_line = ""
    for line in (result.stdout or "").splitlines():
        if line.strip():
            last_line = line.strip()
    try:
        document = json.loads(last_line)
    except ValueError:
        return fixture_fail(f"快速层末行 verdict 不可解析：rc={result.returncode} "
                            f"stdout_tail={last_line[-300:]} stderr_tail={(result.stderr or '')[-300:]}",
                            started, case)
    if not bool(result.returncode == 0):
        # unittest TextTestRunner 的失败明细走 stderr，末行 JSON verdict 走 stdout——
        # 两流都要扫（T34 run2 曾因此漏捕失败明细）。
        fail_lines = [line for line in ((result.stderr or "") + "\n" + (result.stdout or "")).splitlines()
                      if line.startswith(("FAIL:", "ERROR:"))]
        failures.append(f"快速层退出码非 0：{result.returncode}；失败用例：{fail_lines or '（无 FAIL 行）'}")
    if not bool(document.get("ok") is True):
        failures.append(f"快速层 verdict ok 非 true：{last_line[:400]}")
    if not bool(document.get("count") == 34):
        failures.append(f"快速层计数钉非 34：{document.get('count')}")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
