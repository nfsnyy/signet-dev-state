"""AC-01（#64）探针组 c：T28 冻结案 case-sigt-reissue-derived 原样复跑。

包装案范式（hints :192）：本地冻结副本逐字节 sha256 对账锁死复跑对象（防漂移/
防替换），子进程原样复跑 T28 v1（spec-6548ed80-72f0-465d-832a-e20db31f9c04/1）
冻结案，解析末行 verdict 要求 ok:true+stage=assert——断言口径不弱于冻结面的程序
化保证。该案含探针 6（CLI 子进程 sigt-reissue 硬拒 --actor，exit 2 +
unrecognized arguments），#64 双角色合并注册后 agent CLI 须仍识别 sigt-reissue
且 argparse 面零回退。基线即绿（现行码已过 T28 门）；本案为行为等价守护案，
run2（修后）必须保持绿。
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import fixture_fail, platform_root, report  # noqa: E402

FROZEN_DIR = Path(__file__).resolve().parent / "assets" / "t28-frozen"
FROZEN_CASE = FROZEN_DIR / "case-sigt-reissue-derived.py"
PIN_SHA256 = {
    "case_t28_common.py": "780df6ec06c57f64c5925eab9a40f2d419075744b2053df0f843be8cd6fcd5c3",
    "case-sigt-reissue-derived.py": "df3bf223fc28293e18eb51cca610c68b00dcc0ccb26ff9e61542841858da71d2",
}


def main():
    started = time.monotonic()
    case = "case-t28-sigt-reissue-rerun"
    failures = []

    for name, pinned in PIN_SHA256.items():
        path = FROZEN_DIR / name
        if not bool(path.is_file()):
            return fixture_fail(f"冻结副本缺席：{path}", started, case)
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if not bool(actual == pinned):
            return fixture_fail(
                f"冻结副本 sha256 与 T28 v1 钉值不符（防漂移锁拒绝复跑）：{name} "
                f"actual={actual}", started, case)

    env = dict(os.environ)
    env["SIGNET_PLATFORM_REPO"] = str(platform_root())
    env["PYTHONUTF8"] = "1"
    try:
        result = subprocess.run(
            [sys.executable, str(FROZEN_CASE)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=300, check=False, env=env, cwd=str(FROZEN_DIR))
    except subprocess.TimeoutExpired:
        return fixture_fail("T28 冻结案子进程超时（300s）", started, case)

    last_line = ""
    for line in (result.stdout or "").splitlines():
        if line.strip():
            last_line = line.strip()
    try:
        verdict = json.loads(last_line)
    except ValueError:
        return fixture_fail(
            f"冻结案末行 verdict 不可解析：rc={result.returncode} stdout_tail={last_line[-200:]} "
            f"stderr_tail={(result.stderr or '')[-200:]}", started, case)
    if not bool(result.returncode == 0):
        failures.append(f"冻结案退出码非 0：{result.returncode}")
    if not bool(verdict.get("ok") is True):
        failures.append(f"冻结案 verdict ok 非 true：{verdict}")
    if not bool(verdict.get("stage") == "assert"):
        failures.append(f"冻结案 stage 非 assert（§2.4 纪律）：{verdict.get('stage')}")

    return report(not failures, failures, started, case=case,
                  frozen_case="case-sigt-reissue-derived", frozen_spec="spec-6548ed80/1")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
