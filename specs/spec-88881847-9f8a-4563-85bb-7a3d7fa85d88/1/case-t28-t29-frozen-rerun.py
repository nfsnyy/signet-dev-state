"""AC-04a（must）：T28 六案 + T29 两案冻结件原样复跑全绿（动态回归锚）。

探针：经 SIGNET_STATE_REPO 定位 T28 v1 / T29 v1 冻结件，逐案
1) 案文件 sha256 与冻结 contract assets 钉值对账（复跑对象=冻结件本身）；
2) 子进程原样复跑（cwd=冻结目录，透传 SIGNET_* 三件套，被测实例/世界由该案
   自建），解析末行 verdict：ok:true 且 stage=assert（§2.4：stage=fixture 型
   一律按假绿剔除）；退出码 0。
现行即绿守护案：T28=claim/sigt 安全模型（#72 的前置任务），T29=首个撞门
verify 的任务——两锚冻结面均零 implementer 断言（AC-03 静态锚机器证明），
本案改动（implementer 判定来源）对其行为零影响，预期基线与修复后均绿。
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

RERUNS = (
    ("T28", Path("specs/spec-6548ed80-72f0-465d-832a-e20db31f9c04/1"), [
        "case-claim-human-only.py",
        "case-sigt-no-lease.py",
        "case-sigt-reissue-derived.py",
        "case-sigt-overreach.py",
        "case-handoff-delegation-regression.py",
        "case-skill-anchor-sync.py",
    ]),
    ("T29", Path("specs/spec-ecba6dd6-cc3b-40fc-a849-81491f6fac3c/1"), [
        "case-guide-portability.py",
        "case-t25-ac09-rerun.py",
    ]),
)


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
    case = "case-t28-t29-frozen-rerun"
    failures = []
    state_repo = Path(os.environ["SIGNET_STATE_REPO"])
    reran = []
    try:
        for name, relative, case_files in RERUNS:
            spec_dir = state_repo / relative
            contract_path = spec_dir / "contract.json"
            if not bool(contract_path.is_file()):
                failures.append(f"{name} 冻结 contract 不在场：{contract_path}")
                continue
            pinned_assets = json.loads(contract_path.read_text(encoding="utf-8")).get("assets") or {}
            for case_file in case_files:
                case_path = spec_dir / case_file
                label = f"{name}/{case_file}"
                if not bool(case_path.is_file()):
                    failures.append(f"{label} 不在场")
                    continue
                pinned = pinned_assets.get(case_file)
                actual = hashlib.sha256(case_path.read_bytes()).hexdigest()
                if not bool(pinned) or not bool(actual == pinned):
                    failures.append(f"{label} sha256 与冻结钉值不符："
                                    f"pinned={pinned} actual={actual}")
                    continue
                env = dict(os.environ)
                env["PYTHONUTF8"] = "1"
                result = subprocess.run(
                    [sys.executable, str(case_path)], cwd=str(spec_dir), env=env,
                    capture_output=True, text=True, encoding="utf-8",
                    errors="replace", timeout=480)
                verdict = last_verdict(result.stdout)
                if verdict is None:
                    failures.append(f"{label} 末行 verdict 不可解析："
                                    f"exit={result.returncode} {(result.stdout or '')[-200:]}")
                    continue
                if not bool(verdict.get("ok")):
                    failures.append(f"{label} 复跑红：{verdict.get('failures')}")
                if not bool(verdict.get("stage") in (None, "assert")):
                    failures.append(f"{label} stage=fixture 型假绿：{verdict.get('stage')}")
                if not bool(result.returncode == 0):
                    failures.append(f"{label} 退出码 {result.returncode}")
                reran.append(f"{label} {verdict.get('elapsed_seconds')}s")
        print("RERAN:", json.dumps(reran, ensure_ascii=False))
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started, case)
    return report(not failures, failures, started, case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": "case-t28-t29-frozen-rerun"},
                         ensure_ascii=False))
        sys.exit(1)
