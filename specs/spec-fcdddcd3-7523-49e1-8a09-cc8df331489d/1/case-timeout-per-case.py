"""case-timeout-per-case：cases[].timeout_seconds 覆盖 env，缺省回落 env/60（REQ-2，红）。

冻结契约真实走 execute_contract_cases；SIGNET_CASE_TIMEOUT=120 时，带
cases[].timeout_seconds=7 的案传 7，未声明案传 120。cases 判定与证据结构不变。
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest import mock

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from aidev import runner

    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t13-per-case-") as temporary:
        spec = Path(temporary) / "repo" / "specs" / "spec-timeout" / "1"
        spec.mkdir(parents=True)
        contract = {
            "contract_id": "hygiene-timeout-contract",
            "contract_type": "target",
            "operation_set": None,
            "environment": {
                "runner": "python",
                "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP", "SIGNET_CASE_TIMEOUT"],
                "dependency_files": [],
                "endpoints": {},
            },
            "assets": {},
            "cases": [
                {
                    "case_id": "case-override",
                    "timeout_seconds": 7,
                    "command": ["python", "-c", "print('override')"],
                    "fixtures": [],
                    "expect": {"exit_code": 0, "stdout_contains": "override"},
                },
                {
                    "case_id": "case-env-fallback",
                    "command": ["python", "-c", "print('fallback')"],
                    "fixtures": [],
                    "expect": {"exit_code": 0, "stdout_contains": "fallback"},
                },
            ],
        }
        write_json(spec / "contract.json", contract)
        write_json(spec / "mapping.json", {"rows": []})
        metadata = {"spec_id": "spec-timeout", "spec_pin": {"contract": {"version": "1"}, "mapping": {"version": "1"}}}
        observed = {}

        def completed(command, **kwargs):
            observed["override" if "override" in command[-1] else "fallback"] = kwargs.get("timeout")
            output = "override" if "override" in command[-1] else "fallback"
            return subprocess.CompletedProcess(command, 0, stdout=output, stderr="")

        with mock.patch.dict(os.environ, {"SIGNET_CASE_TIMEOUT": "120"}, clear=False):
            with mock.patch.object(runner.subprocess, "run", side_effect=completed):
                results = runner.execute_contract_cases(Path(temporary) / "repo", metadata)
        if not bool(observed.get("override") == 7):
            failures.append(f"cases[].timeout_seconds=7 应覆盖 env=120，实际 {observed.get('override')}")
        if not bool(observed.get("fallback") == 120):
            failures.append(f"未声明单案覆盖应回落 SIGNET_CASE_TIMEOUT=120，实际 {observed.get('fallback')}")
        if not bool(set(results) == {"case-override", "case-env-fallback"}):
            failures.append(f"cases 判定结果集合漂移：{sorted(results)}")
        for case_id, result in results.items():
            if not bool(result["passed"] is True and result["exit_code"] == 0 and result["evidence"]["filename"] == case_id + ".log"):
                failures.append(f"{case_id}: 既有通过判定/证据结构漂移：{result}")
    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
