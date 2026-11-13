"""case-timeout-env：SIGNET_CASE_TIMEOUT 控制每案默认上限（REQ-2，规格目标红）。

缺省 60 秒不变；runner 进程环境 SIGNET_CASE_TIMEOUT=120 时，实际 subprocess.run
timeout 必须为 120。用 mock 只截获最终调用参数，不绕过 run_clean_command 路径。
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


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    from aidev import runner

    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t13-env-") as temporary:
        completed = subprocess.CompletedProcess(["python"], 0, stdout="ok\n", stderr="")
        with mock.patch.object(runner.subprocess, "run", return_value=completed) as invoked:
            with mock.patch.dict(os.environ, {}, clear=False):
                os.environ.pop("SIGNET_CASE_TIMEOUT", None)
                runner.run_clean_command(["python", "-c", "pass"], Path(temporary), {})
                default_timeout = invoked.call_args.kwargs.get("timeout")
                if not bool(default_timeout == 60):
                    failures.append(f"缺省每案上限应 60，实际 subprocess timeout={default_timeout}")
                os.environ["SIGNET_CASE_TIMEOUT"] = "120"
                runner.run_clean_command(["python", "-c", "pass"], Path(temporary), {})
                configured_timeout = invoked.call_args.kwargs.get("timeout")
                if not bool(configured_timeout == 120):
                    failures.append(f"SIGNET_CASE_TIMEOUT=120 应传 120，实际 subprocess timeout={configured_timeout}")
    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
