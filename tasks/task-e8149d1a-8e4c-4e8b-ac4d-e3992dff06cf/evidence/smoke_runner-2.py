"""smoke_runner：T17 起草态直调冒烟——逐案执行冻结用例，收集红/绿与红理由。

环境（由外层 bash 注入）：
  SIGNET_BASE_URL=被测服务自引用（可弃置 8127 实例）
  SIGNET_STATE_REPO=可弃置状态仓克隆
  SIGNET_PLATFORM_REPO=平台仓工作副本根
产出：evidence/smoke-results.json（每案 exit/ok/failures 摘要）。
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

CONTRACT_DIR = Path(__file__).resolve().parent.parent / "contract"
RESULTS = Path(__file__).resolve().parent / "smoke-results.json"

CASES = [
    "case-project-register.py",
    "case-platform-repo-guard.py",
    "case-project-lifecycle.py",
    "case-builtin-project.py",
    "case-isolation.py",
    "case-state-fetch.py",
    "case-state-push.py",
    "case-state-conflict.py",
    "case-cross-project-denial.py",
    "case-credentials-issue.py",
    "case-credentials-revoke.py",
    "case-bootstrap.py",
    "case-bootstrap-clean.py",
    "case-unreachable-repo.py",
    "case-regression-remote.py",
    "case-gates-regression.py",
    "case-self-target-form.py",
    "case-regression-t0t16.py",
    "case-pages-target.py",
]

REGRESSION_GREEN = {
    "case-regression-remote.py",
    "case-gates-regression.py",
    "case-self-target-form.py",
    "case-regression-t0t16.py",
}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    env = dict(os.environ)
    results = []
    for case in CASES:
        started = time.time()
        try:
            proc = subprocess.run(
                [sys.executable, case], cwd=str(CONTRACT_DIR), env=env,
                capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
            )
            stdout = proc.stdout or ""
            last_line = stdout.strip().splitlines()[-1] if stdout.strip() else ""
            try:
                settled = json.loads(last_line)
            except ValueError:
                settled = {"ok": None, "raw_tail": (stdout + "\n" + (proc.stderr or ""))[-400:]}
            entry = {
                "case": case,
                "exit_code": proc.returncode,
                "ok": settled.get("ok"),
                "seconds": round(time.time() - started, 1),
                "failures": (settled.get("failures") or [])[:12],
            }
            if settled.get("ok") is None:
                entry["raw_tail"] = settled.get("raw_tail")
        except subprocess.TimeoutExpired:
            entry = {"case": case, "exit_code": None, "ok": False, "seconds": 120,
                     "failures": ["超时（120s）"]}
        results.append(entry)
        print(f"{case}: exit={entry['exit_code']} ok={entry['ok']} ({entry['seconds']}s) "
              f"failures={len(entry['failures'])}")
    surprises = [
        r["case"] for r in results
        if r["case"] in REGRESSION_GREEN and r["ok"] is not True
    ]
    summary = {
        "total": len(results),
        "green": sum(1 for r in results if r["ok"] is True),
        "red": sum(1 for r in results if r["ok"] is False),
        "unsettled": sum(1 for r in results if r["ok"] is None),
        "regression_surprises": surprises,
        "results": results,
    }
    RESULTS.write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, ensure_ascii=False))
    return 0 if not surprises else 1


if __name__ == "__main__":
    sys.exit(main())
