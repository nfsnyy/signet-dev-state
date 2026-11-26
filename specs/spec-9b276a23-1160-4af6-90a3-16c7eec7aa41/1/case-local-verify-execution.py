"""case-local-verify-execution：AC-01——operator 本机执行验收全链路（规格目标红）。

真实服务（ServerSession）+ 非内置项目夹具（file:// 代码远端）+ 冻结契约两案
（case-fixture-ok 恒绿；case-fixture-env 断言 SIGNET_CODE_WORKTREE 注入且 HEAD
等于被测 commit，并向该 worktree 写执行痕迹标记）。探针全集：
  1. CLI `verify --execute` 退出 0 且任务 Verified（对照探针：基线服务端净室
     执行同样可达，红绿两态均应为绿）；
  2. 执行位置：服务端验收 worktree（data_dir/code-verifications/<task>/source）
     内无 local-exec-marker.txt——用例在 operator 本机执行，服务端零用例执行
     （基线红：服务端净室执行，标记落服务端 worktree）；
  3. 上传 results 文档携 code  attest 段：verification.initial payload.results
     内含与 code_submission 一致的 code 三键（基线红：execute 模式服务端装配
     文档无 code 段）；
  4. CLI 进程无 SIGNET_PLATFORM_REPO 亦完成验收（护栏探针：被测对象来自项目
     远程仓精确 commit，不依赖预置平台仓路径）。
基线红：探针 2/3——CLI --execute 仅透传 execute=true，用例在服务端净室执行。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-local-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, PROJECT_ID, ServerSession, http_json,
    load_aidev, make_code_remote, make_implemented_task, make_operator,
    make_platform_and_project, push_bound, push_task_branch, read_events,
    report, run_cli, write_three_piece,
    FIXTURE_CASE_ENV_TEMPLATE, FIXTURE_CASE_OK,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.authn import data_dir
    from aidev.service import init_task
    from aidev.specs import freeze_task

    temporary = tempfile.TemporaryDirectory(prefix="t24-local-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    platform_bound, bound = make_platform_and_project(root, aidev, remote)
    try:
        make_operator()
    except Exception as error:
        failures.append(f"夹具 operator 建号失败（环境异常，非规格断言）：{error}")
        return report(False, failures, started)

    # 任务先行（分支名绑定 task_id），再推实现 commit，再冻三件套（用例钉入 commit）。
    outcome = init_task(str(bound), None, "t24-local-verify", "remote-platform-usage",
                        "owner-x", "owner-x", req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    commit = push_task_branch(remote, seed, task_id)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
        ("case-fixture-env", "case-fixture-env.py", FIXTURE_CASE_ENV_TEMPLATE.format(commit=commit)),
    ], [("AC-01", "must", ["REQ-6"])])
    freeze_task(str(bound), task_id, None, str(three_piece[0]), str(three_piece[1]),
                str(three_piece[2]), None, "owner-x", "owner-x", push=False)
    push_bound(bound)
    code = {"code_repo_id": PROJECT_ID, "branch": f"task/{task_id}", "commit_hash": commit}
    make_implemented_task(bound, aidev, task_id, code=code)

    server = ServerSession(platform_bound, Path(_PRIVATE_HOME))
    try:
        # CLI 登录（operator 本人）后 verify --execute；CLI 进程刻意不带
        # SIGNET_PLATFORM_REPO（探针 4：本机执行不依赖预置平台仓路径）。
        code_cli, text_cli = run_cli(
            Path(os.environ["SIGNET_PLATFORM_REPO"]), Path(_PRIVATE_HOME), server.base_url,
            ["aidev-operator.py", "login", "--user", OPERATOR_USER, "--password", OPERATOR_PASSWORD])
        if code_cli != 0:
            failures.append(f"CLI 登录失败（环境异常，非规格断言）：{text_cli[-200:]}")
            return report(False, failures, started)
        cli_env = {"SIGNET_PLATFORM_REPO": None, "SIGNET_CODE_REPO": None}
        exit_code, text = run_cli(
            Path(os.environ["SIGNET_PLATFORM_REPO"]), Path(_PRIVATE_HOME), server.base_url,
            ["aidev-operator.py", "verify", "--task-id", task_id, "--execute",
             "--verifier", OPERATOR_USER, "--confirmed-by", "op-t24-b", "--repo", PROJECT_ID],
            timeout=120, extra_env=cli_env)

        # 探针 1（对照）：CLI 退出 0 且任务 Verified。
        if not bool(exit_code == 0):
            failures.append(f"CLI verify --execute 应退出 0，实际 {exit_code}：{text[-300:]}")
        status_code, status_doc = http_json(server.base_url, "GET", f"/api/tasks/{task_id}/status")
        state = (((status_doc or {}).get("result") or {}).get("task") or {}).get("state")
        if not bool(status_code == 200 and state == "Verified"):
            failures.append(f"verify 后任务应 Verified，实际 HTTP {status_code} state={state}")

        # 探针 2：服务端验收 worktree 零用例执行痕迹。
        server_worktree = data_dir() / "code-verifications" / task_id / "source"
        marker = server_worktree / "local-exec-marker.txt"
        if not bool(server_worktree.is_dir()):
            failures.append(f"服务端验收 worktree 缺席（code_verification 未建）：{server_worktree}")
        elif not bool(not marker.exists()):
            failures.append("用例在服务端净室被执行（local-exec-marker.txt 落服务端验收 worktree）——"
                            "REQ-6 要求执行位置在 operator 本机")

        # 探针 3：落账 results 携 code attest 段且与 code_submission 一致。
        clone = _project_clone()
        submitted_payload = None
        for event in reversed(read_events(clone)):
            if event.get("task_id") == task_id and event.get("event_type") == "verification.initial":
                submitted_payload = (event.get("payload") or {}).get("results") or {}
                break
        if submitted_payload is None:
            failures.append("缺 verification.initial 事件（verify 未落账）")
        else:
            attestation = submitted_payload.get("code")
            if not bool(isinstance(attestation, dict) and attestation == code):
                failures.append(f"落账 results 应携与 code_submission 一致的 code 段 {code}，"
                                f"实际 {attestation}——上传文档未绑定被测远程精确 commit")
    finally:
        server.close()
    temporary.cleanup()
    return report(True, failures, started)


def _project_clone():
    from aidev import projects as project_store
    return project_store.clone_dir(PROJECT_ID)


if __name__ == "__main__":
    sys.exit(main())
