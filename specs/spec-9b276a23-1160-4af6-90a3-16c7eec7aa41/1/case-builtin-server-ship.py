"""case-builtin-server-ship：AC-06——内置项目服务端 close/ship 统一（规格目标红）。

in-proc TestClient（私有 HOME + 内置项目夹具：project.json 携 code_repo=file:// 远端 +
code_class 任务 + agent 推送任务分支；单任务 + 探针间 git reset 复位）。红态降级：
内置 submit 携 code 被严格五段拒收时直造 code_submission 钉 + task.submitted 事件
（见 common.submit_code_or_pin），让 verify/close 探针在基线照样执行。
探针全集：
  1. verify（上传式 + code attest）→ 200 且 verification.initial payload 携
     code_verification（source_commit/merge_commit/target_base）（基线红：内置无
     code_context，零 code_verification）；
  2. close --ship 携 ship_commit → 400 close.ship_input_forbidden（全项目不接受
     外部 ship 输入）（基线红：旧路径接受并落账；探后复位）；
  3. close --ship → 200：服务端推送已验收 merge_commit 到项目 code 远端 main
     （远端 main 前进且等于 task.shipped payload.commit_hash）、任务 Done、
     task.shipped payload 恰七键（project_id/code_repo_id/branch/source_commit/
     final_commit/commit_hash/via）且 via="server-push"（基线红：旧本机路径——
     远端 main 不动、payload 为 {commit_hash, workspace_fingerprint, via=
     "close --ship"}）；
  4. 重复 close --ship 幂等：200 idempotent=true、零新增事件（基线红：Done 上
     close → 409 close.invalid_state）。
基线红：探针 1/2/3/4——内置项目服务端 ship 通道不存在。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-bship-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, bearer, ensure_builtin_record,
    error_code, event_types, git, head_of, load_aidev, login_token, make_bound_repo,
    make_code_remote, make_frozen_task, make_operator, push_task_branch, read_events,
    report, reset_bound, submit_code_or_pin, verify_upload, write_three_piece,
    FIXTURE_CASE_OK,
)

SHIPPED_PAYLOAD_KEYS = {"project_id", "code_repo_id", "branch", "source_commit",
                        "final_commit", "commit_hash", "via"}


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-bship-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin",
                            code_remote_url=remote.as_uri(), with_sink=False)
    ensure_builtin_record(aidev, bound)
    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-7"])])

    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-builtin-ship", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task_id}", "commit_hash": commit}
    submit_code_or_pin(bound, aidev, task_id, code)

    def remote_main():
        return git(remote, "rev-parse", "main").stdout.strip()

    def close_ship(extra=None):
        body = {"decision": "accept", "ship": True, "repo": BUILTIN_PID}
        body.update(extra or {})
        response = client.post(f"/api/tasks/{task_id}/close", json=body, headers=bearer(token))
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, None

    # 探针 1：verify 落 code_verification。
    base_main = remote_main()
    status, document = verify_upload(client, bound, task_id, token, code=code)
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"verify 应 200，实际 HTTP {status}：{str(document)[:200]}")
    code_verification = None
    for event in reversed(read_events(bound)):
        if event.get("task_id") == task_id and event.get("event_type") == "verification.initial":
            code_verification = (event.get("payload") or {}).get("code_verification")
            break
    if not bool(isinstance(code_verification, dict) and code_verification.get("merge_commit")
                and code_verification.get("source_commit") == code["commit_hash"]):
        failures.append(f"verification.initial 应携 code_verification（source_commit="
                        f"{code['commit_hash']}），实际 {code_verification}——内置任务 verify 未对账")
    verified_head = head_of(bound)

    # 探针 2：外部 ship 输入禁止（探后复位到 Verified）。
    status, document = close_ship({"ship_commit": "f" * 40})
    if not bool(status == 400 and error_code(document) == "close.ship_input_forbidden"):
        failures.append(f"携 ship_commit 应 400 close.ship_input_forbidden，实际 HTTP "
                        f"{status} code={error_code(document)}")
    reset_bound(bound, verified_head)

    # 探针 3：服务端推送 merge_commit + payload 形貌 + Done。
    status, document = close_ship()
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"close --ship 应 200，实际 HTTP {status}：{str(document)[:200]}")
    metadata, _ = read_task(task_path(bound, task_id))
    if not bool(metadata.get("state") == "Done"):
        failures.append(f"close --ship 后任务应 Done，实际 {metadata.get('state')}")
    shipped = [event for event in read_events(bound)
               if event.get("task_id") == task_id and event.get("event_type") == "task.shipped"]
    payload = (shipped[-1].get("payload") or {}) if shipped else {}
    if not bool(shipped and set(payload.keys()) == SHIPPED_PAYLOAD_KEYS
                and payload.get("via") == "server-push"
                and payload.get("source_commit") == code["commit_hash"]):
        failures.append(f"task.shipped payload 应恰七键且 via=server-push，实际 {payload}")
    main_after = remote_main()
    if not bool(main_after != base_main and main_after == payload.get("commit_hash")):
        failures.append(f"服务端应推送 merge_commit 到 code 远端 main（base={base_main[:8]}，"
                        f"实际 main={main_after[:8]}，payload.commit_hash="
                        f"{str(payload.get('commit_hash'))[:8]}）——服务端 ship 通道缺失")

    # 探针 4：幂等重 close。
    events_before = len(event_types(bound, task_id))
    status, document = close_ship()
    result = (document or {}).get("result") or {}
    if not bool(status == 200 and result.get("idempotent") is True
                and len(event_types(bound, task_id)) == events_before):
        failures.append(f"重复 close --ship 应幂等 200 且零新增事件，实际 HTTP "
                        f"{status} result={result}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())