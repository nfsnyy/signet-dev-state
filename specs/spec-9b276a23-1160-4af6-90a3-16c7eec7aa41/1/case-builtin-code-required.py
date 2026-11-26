"""case-builtin-code-required：AC-05——code 段必填与非代码任务严格五段（规格目标红）。

in-proc（私有 HOME + 临时绑定仓 + 内置登记 + 两枚夹具任务）。探针全集：
  1. code_class=true 任务 submit 缺 code 段 → 400 submit.code_required（基线红：
     五段报告被接受落 Implemented）；
  2. 护栏：code_class=false 任务携 code → submit.invalid_report（严格五段不回归，
     现行即绿）。
基线红：探针 1——内置项目代码任务 code 段必填不存在。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-bcreq-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, IMPLEMENTER, ensure_builtin_record, five_section_report, load_aidev,
    make_bound_repo, make_code_remote, make_frozen_task, push_task_branch, report,
    write_three_piece, FIXTURE_CASE_OK,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.errors import PlatformError
    from aidev.service import claim_authoritative, submit_authoritative
    from aidev.taskfile import read_task

    temporary = tempfile.TemporaryDirectory(prefix="t24-bcreq-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin",
                            code_remote_url=remote.as_uri(), with_sink=False)
    ensure_builtin_record(aidev, bound)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-7"])])

    def attempt_submit(task_id, report_doc):
        metadata, _ = read_task(task_path(bound, task_id))
        if metadata.get("state") != "In Progress":
            claim_authoritative(str(bound), task_id, IMPLEMENTER)
        with tempfile.TemporaryDirectory(prefix="t24-report-") as tmp:
            report_path = Path(tmp) / "report.json"
            report_path.write_text(json.dumps(report_doc, ensure_ascii=False), encoding="utf-8")
            try:
                submit_authoritative(str(bound), task_id, IMPLEMENTER, str(report_path),
                                     [str(report_path)], on_behalf_of=IMPLEMENTER)
                return True, None
            except PlatformError as error:
                return False, error.code

    # 探针 1：code_class=true 缺 code 段（拒绝先于代码校验，无需任务分支）。
    task1 = make_frozen_task(bound, aidev, three_piece, title="t24-builtin-nocode", code_class=True)
    accepted, code = attempt_submit(task1, five_section_report())
    if not bool(not accepted and code == "submit.code_required"):
        failures.append(f"缺 code 段应 submit.code_required，实际 accepted={accepted} code={code}")

    # 探针 2（护栏）：code_class=false 携 code 仍严格五段拒收（形状校验先于代码校验）。
    task2 = make_frozen_task(bound, aidev, three_piece, title="t24-builtin-plain", code_class=False)
    accepted, code = attempt_submit(task2, five_section_report(
        code={"code_repo_id": BUILTIN_PID, "branch": "task/x", "commit_hash": "0" * 40}))
    if not bool(not accepted and code == "submit.invalid_report"):
        failures.append(f"非代码任务携 code 应 submit.invalid_report，实际 accepted={accepted} code={code}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())