"""case-t7-frozen：T7 冻结四用例原样拷贝跑全绿（REQ-4 机器护栏之二）。

T7 契约（spec-adcae170-8686-405a-928a-20d5dc154c67 v2）的四个机测用例
原样拷贝为本契约资产（bytes 一致，sha256 与 T7 冻结件相同），以子进程
逐个执行：全部 exit 0 且 stdout 含 "\"ok\": true" 才通过——
新版式接线后 T7 已验收行为不得回退。
"""
import json
import subprocess
import sys
from pathlib import Path

T7_CASES = [
    "case-caption-coverage.py",
    "case-render-fields.py",
    "case-api-stable.py",
    "case-timeline-render.py",
]


def main():
    asset_dir = Path(__file__).resolve().parent
    failures = []
    results = {}
    for script in T7_CASES:
        target = asset_dir / script
        if not target.is_file():
            failures.append(f"缺资产 {script}")
            continue
        try:
            completed = subprocess.run(
                [sys.executable, script], cwd=str(asset_dir),
                capture_output=True, text=True, encoding="utf-8",
                errors="replace", timeout=60, check=False)
        except subprocess.TimeoutExpired:
            failures.append(f"{script} 超时（60s）")
            results[script] = "timeout"
            continue
        ok = (completed.returncode == 0
              and '"ok": true' in completed.stdout)
        results[script] = "pass" if ok else (
            f"exit={completed.returncode} "
            f"stdout={completed.stdout[:200]!r} stderr={completed.stderr[:200]!r}")
        if not ok:
            failures.append(f"{script} 未通过：{results[script]}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures, "results": results},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "results": results}, ensure_ascii=False))


if __name__ == "__main__":
    main()
