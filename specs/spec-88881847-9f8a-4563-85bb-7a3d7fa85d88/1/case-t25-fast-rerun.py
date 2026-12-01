"""AC-04b（must）：T25 三快案冻结件原样复跑全绿（动态回归锚·抽样面）。

探针：经 SIGNET_STATE_REPO 定位 T25 v2 冻结件，对缺省 60s 门内的三快案
（bootstrap-downloads / portability-hygiene / accounts-maintenance，起草轮
实测 5.7s/7.8s/8.2s）逐案：案文件 sha256 与冻结 assets 钉值对账 → 子进程
原样复跑 → 末行 verdict ok:true 且 stage=assert、退出码 0。

口径说明（task-draft §4/§5）：T25 其余 10 案为编排世界 setup/整链类（实测
75-200s/案，声明 timeout_seconds 240-360），整轮重跑超单案门且本案改动面
对其零影响已由 AC-03 静态锚机器证明（T25 冻结面零 implementer 断言），
故动态面以三快案抽样承载。
"""
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t30_common import fixture_fail, report  # noqa: E402

T25_SPEC_DIR = Path("specs/spec-36f07fb7-f0d8-48b8-b662-2da03d7087cf/2")
FAST_CASES = [
    "case-bootstrap-downloads.py",
    "case-portability-hygiene.py",
    "case-accounts-maintenance.py",
]


def last_verdict(stdout):
    verdict = None
    for line in (stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                verdict = json.loads(line)
            except ValueError:
                pass
    return verdict


def main():
    started = time.monotonic()
    case = "case-t25-fast-rerun"
    failures = []
    state_repo = Path(os.environ["SIGNET_STATE_REPO"])
    reran = []
    try:
        spec_dir = state_repo / T25_SPEC_DIR
        contract_path = spec_dir / "contract.json"
        if not bool(contract_path.is_file()):
            return fixture_fail(f"T25 v2 冻结 contract 不在场：{contract_path}",
                                started, case)
        pinned_assets = json.loads(contract_path.read_text(encoding="utf-8")).get("assets") or {}
        for case_file in FAST_CASES:
            case_path = spec_dir / case_file
            if not bool(case_path.is_file()):
                failures.append(f"T25/{case_file} 不在场")
                continue
            pinned = pinned_assets.get(case_file)
            actual = hashlib.sha256(case_path.read_bytes()).hexdigest()
            if not bool(pinned) or not bool(actual == pinned):
                failures.append(f"T25/{case_file} sha256 与冻结钉值不符")
                continue
            env = dict(os.environ)
            env["PYTHONUTF8"] = "1"
            result = subprocess.run(
                [sys.executable, str(case_path)], cwd=str(spec_dir), env=env,
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=120)
            verdict = last_verdict(result.stdout)
            if verdict is None:
                failures.append(f"T25/{case_file} 末行 verdict 不可解析："
                                f"exit={result.returncode} {(result.stdout or '')[-200:]}")
                continue
            if not bool(verdict.get("ok")):
                failures.append(f"T25/{case_file} 复跑红：{verdict.get('failures')}")
            if not bool(verdict.get("stage") in (None, "assert")):
                failures.append(f"T25/{case_file} stage=fixture 型假绿：{verdict.get('stage')}")
            if not bool(result.returncode == 0):
                failures.append(f"T25/{case_file} 退出码 {result.returncode}")
            reran.append(f"T25/{case_file} {verdict.get('elapsed_seconds')}s")
        print("RERAN:", json.dumps(reran, ensure_ascii=False))
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started, case)
    return report(not failures, failures, started, case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": "case-t25-fast-rerun"},
                         ensure_ascii=False))
        sys.exit(1)
