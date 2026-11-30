"""AC-02：T25 冻结案 case-portability-hygiene 原样复跑转绿（REQ-8，口径不弱化）。

探针：
1. 经 SIGNET_STATE_REPO 定位 T25 冻结件
   specs/spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf/1/case-portability-hygiene.py，
   并按 T25 冻结 contract assets 钉值校验该案文件 sha256——复跑对象=冻结件本身，
   防复跑对象漂移或被替换。
2. 子进程原样复跑（透传 SIGNET_STATE_REPO/SIGNET_PLATFORM_REPO，被测实例由该案
   自建），解析末行 verdict：要求 ok:true 且 stage=assert（§2.4：stage=fixture
   型一律按假绿剔除，不计入通过）。
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t29_common import Checker, fixture_fail, orchestration_state_repo  # noqa: E402

T25_SPEC_DIR = Path("specs") / "spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf" / "1"
T25_CASE_NAME = "case-portability-hygiene.py"


def main():
    started = time.monotonic()
    checker = Checker()
    try:
        state_repo = orchestration_state_repo()
        case_path = state_repo / T25_SPEC_DIR / T25_CASE_NAME
        contract_path = state_repo / T25_SPEC_DIR / "contract.json"
        checker.expect(bool(case_path.is_file()), "T25 冻结案文件在场", actual=str(case_path))
        checker.expect(bool(contract_path.is_file()), "T25 冻结 contract 在场",
                       actual=str(contract_path))
        if checker.failures:
            return checker.emit(started, "case-t25-ac09-rerun")
        pinned = json.loads(contract_path.read_text(encoding="utf-8"))["assets"].get(T25_CASE_NAME)
        actual = hashlib.sha256(case_path.read_bytes()).hexdigest()
        checker.expect(bool(pinned) and bool(actual == pinned),
                       "复跑对象=T25 冻结件（sha256 与 T25 冻结 assets 钉值一致）",
                       actual={"pinned": pinned, "actual": actual})
        if checker.failures:
            return checker.emit(started, "case-t25-ac09-rerun")
        env = dict(os.environ)
        env["PYTHONUTF8"] = "1"
        result = subprocess.run([sys.executable, str(case_path)],
                                cwd=str(case_path.parent), env=env,
                                capture_output=True, text=True,
                                encoding="utf-8", errors="replace", timeout=300)
        verdict = None
        for line in (result.stdout or "").splitlines():
            line = line.strip()
            if line.startswith("{"):
                try:
                    verdict = json.loads(line)
                except ValueError:
                    pass
        checker.expect(bool(verdict is not None), "T25 案末行 verdict 可解析",
                       actual=(result.stdout or "")[-300:])
        if verdict is not None:
            checker.expect(bool(verdict.get("ok")) and bool(verdict.get("stage") == "assert"),
                           "T25 案复跑转绿（ok:true 且 stage=assert）",
                           actual={"exit": result.returncode, "ok": verdict.get("ok"),
                                   "stage": verdict.get("stage"),
                                   "failures": verdict.get("failures")})
            checker.expect(bool(result.returncode == 0), "T25 案退出码 0",
                           actual=result.returncode)
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-t25-ac09-rerun")


if __name__ == "__main__":
    sys.exit(main())
