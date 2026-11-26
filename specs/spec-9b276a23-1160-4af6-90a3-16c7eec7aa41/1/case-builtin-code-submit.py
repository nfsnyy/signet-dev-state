"""case-builtin-code-submit：AC-05——内置项目代码任务 submit 携 code（规格目标红）。

in-proc（私有 HOME + 临时绑定仓 project.json 携 code_repo=file:// 远端 + 内置登记 +
code_class 任务夹具）。探针全集：
  1. 内置项目记录 code_repo 取 project.json 的 code_repo 字段（URL 形态远端，
     服务端 ship 的推送目标）——基线红：builtin_record 仍取 SIGNET_PLATFORM_REPO
     本机路径；
  2. code_class=true 任务 submit：code_repo_id 不符 → submit.code_repo_mismatch；
     branch 非本任务分支 → submit.branch_task_mismatch；合法 code → 接受并钉入
     code_submission（T18 钉名码族复用）——基线红：内置严格五段，携 code 一律
     submit.invalid_report。
基线红：探针 1/2——内置项目代码闭环入口不存在。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-bcsubmit-home-")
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

    temporary = tempfile.TemporaryDirectory(prefix="t24-bcsubmit-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin",
                            code_remote_url=remote.as_uri(), with_sink=False)
    record = ensure_builtin_record(aidev, bound)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-7"])])

    # 探针 1：内置记录 code_repo = project.json URL（服务端 ship 推送目标）。
    expected_url = remote.as_uri()
    if not bool(isinstance(record, dict) and record.get("code_repo") == expected_url):
        failures.append(f"内置项目 code_repo 应取 project.json 字段 {expected_url}，"
                        f"实际 {(record or {}).get('code_repo')}——服务端 ship 无远程推送目标")

    def attempt_submit(task_id, report_doc):
        """claim（幂等：已持租约则跳过）后尝试 submit；返回 (accepted, code)。"""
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

    # 探针 2：code_class=true 任务携 code（T18 钉名码族 + 钉入 code_submission）。
    task1 = make_frozen_task(bound, aidev, three_piece, title="t24-builtin-code", code_class=True)
    commit1 = push_task_branch(remote, seed, task1)
    good_code = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task1}", "commit_hash": commit1}
    accepted, code = attempt_submit(task1, five_section_report(
        code={"code_repo_id": "project-other", "branch": f"task/{task1}", "commit_hash": commit1}))
    if not bool(not accepted and code == "submit.code_repo_mismatch"):
        failures.append(f"code_repo_id 不符应 submit.code_repo_mismatch，实际 accepted={accepted} "
                        f"code={code}——内置任务 code 段未入 T18 校验族")
    accepted, code = attempt_submit(task1, five_section_report(
        code={"code_repo_id": BUILTIN_PID, "branch": "main", "commit_hash": commit1}))
    if not bool(not accepted and code == "submit.branch_task_mismatch"):
        failures.append(f"branch 非本任务分支应 submit.branch_task_mismatch，实际 accepted={accepted} "
                        f"code={code}")
    accepted, code = attempt_submit(task1, five_section_report(code=good_code))
    if not bool(accepted):
        failures.append(f"合法 code 应接受，实际拒 code={code}——内置任务 submit 携 code 被拒")
    metadata1, _ = read_task(task_path(bound, task1))
    if not bool(metadata1.get("code_submission") == good_code):
        failures.append(f"code_submission 钉扎缺失或不符：{metadata1.get('code_submission')}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())