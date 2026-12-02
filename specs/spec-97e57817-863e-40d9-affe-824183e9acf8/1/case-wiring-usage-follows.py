"""AC-04（must，基线与修后均须绿）：test_verify_async_wiring.py 使用面随行——
allowed_env 按宿主 OS 取集后 T16 接线全链路端到端绿。

子进程跑集成层单测 tests.test_verify_async_wiring（真实 HTTP CLI 走 verify
--execute：本机执行用例 → 上传 → 服务端落账 Verified）——其冻结合同的
allowed_env 即本案改写面（基线=内联 Windows 9 项；修后=按 os.name 取
STANDARD_ENV_WINDOWS/STANDARD_ENV_LINUX）。本宿主为 Windows：两态均取
Windows 集，用例回调 /api/health 链路必须全绿；Linux 宿主执行时本案自动
走 Linux 集（同一断言面，无需改案）。

声明 timeout_seconds=300（起草轮基线实测 98s，宽松化；T33 上限声明先例）。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t34_common import fixture_fail, platform_root, report  # noqa: E402


def main():
    started = time.monotonic()
    case = "case-wiring-usage-follows"
    failures = []
    try:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_verify_async_wiring", "-v"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=280, check=False, cwd=str(platform_root()))
    except subprocess.TimeoutExpired:
        return fixture_fail("wiring 单测执行超时（280s）", started, case)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具 wiring 单测执行失败：{error!r}", started, case)

    tail = ((result.stderr or "") + "\n" + (result.stdout or ""))[-500:]
    if not bool(result.returncode == 0):
        failures.append(f"wiring 单测退出码非 0：{result.returncode}；尾部：{tail!r}")
    if not bool("OK" in (result.stderr or "")):
        failures.append(f"wiring 单测未见 OK 结算：尾部：{tail!r}")

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
