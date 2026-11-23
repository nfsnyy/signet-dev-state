"""T18 v2 候选件终验：可弃置仓真实 refreeze 干跑 + execute_contract_cases 全量实证。

语义与验收一致：单一共享临时资产目录、contract 顺序、净环境（allowed_env 白名单）、
默认 60 秒单案上限（SIGNET_CASE_TIMEOUT 未设置）。run_clean_command 仅包计时，
不改执行语义。
"""
import json
import os
import sys
import time
from pathlib import Path

PLATFORM = os.environ["SIGNET_PLATFORM_REPO"]
sys.path.insert(0, PLATFORM)

from aidev import runner  # noqa: E402
from aidev.domain import task_path  # noqa: E402
from aidev.runner import execute_contract_cases  # noqa: E402
from aidev.specs import refreeze_task  # noqa: E402
from aidev.taskfile import read_task  # noqa: E402

REPO = os.environ["SIGNET_STATE_REPO"]
TASK = "task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4"
ROOT = Path(os.environ["T18_CANDIDATE_DIR"])


def main():
    # 1) 可弃置仓 refreeze 干跑（c1/c2/c3/c4/c6 门链随 refreeze 真实执行）
    result = refreeze_task(
        REPO, TASK, str(ROOT / "ws-dummy"),
        str(ROOT / "acceptance-card.json"), str(ROOT / "contract.json"), str(ROOT / "mapping.json"),
        None, "spec-t18", "nfsnyy",
        "T18 v2：默认 60s 可执行性治理（基线级持久缓存+读面缓存）与共享基线顺序隔离（内容按 task 隔离）",
    )
    print("REFREEZE_OK:", json.dumps(result, ensure_ascii=False)[:300])
    metadata, _body = read_task(task_path(REPO, TASK))
    version = metadata["spec_pin"]["acceptance_card"]["version"]
    print("PINNED_VERSION:", version)
    if version != "2":
        print("UNEXPECTED_VERSION")
        return 1

    # 2) execute_contract_cases（真实 runner 语义；仅包计时观察，不改语义）
    original = runner.run_clean_command
    timings = []

    def timed(command, cwd, environment, timeout_seconds=None):
        start = time.monotonic()
        outcome = original(command, cwd, environment, timeout_seconds)
        timings.append((time.monotonic() - start, " ".join(str(c) for c in command)))
        return outcome

    runner.run_clean_command = timed
    started = time.monotonic()
    try:
        case_results = execute_contract_cases(REPO, metadata)
    finally:
        runner.run_clean_command = original
    total = time.monotonic() - started

    contract = json.loads((Path(REPO) / "specs" / metadata["spec_id"] / version / "contract.json").read_text(encoding="utf-8"))
    failed = []
    for case in contract["cases"]:
        case_id = case["case_id"]
        result = case_results[case_id]
        line = f"CASE {case_id}: passed={result['passed']} exit_code={result['exit_code']}"
        if not result["passed"]:
            failed.append(case_id)
            line += " STDOUT_TAIL=" + (result["evidence"]["content"].decode("utf-8", "replace")[-400:] if isinstance(result.get("evidence"), dict) else "")
        print(line)
    print("TIMINGS:")
    for elapsed, command in timings:
        print(f"  {elapsed:6.1f}s  {command}")
    print(f"TOTAL {total:.1f}s")
    print("ALL_PASS:", "true" if not failed else f"false failed={failed}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
