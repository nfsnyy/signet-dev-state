"""case-ship-use-close：AC-09——POST /ship 对内置项目任务退役（规格目标红）。

in-proc TestClient（私有 HOME + 内置项目夹具：code_class 任务 verify 后不 ship
close 落 Done）。探针全集：
  1. POST /api/tasks/{id}/ship（commit_hash + 正确 workspace_fingerprint）对内置
     项目任务 → 409 ship.use_close，零副作用（事件流水与 HEAD 不变）（基线红：
     内置仍走指纹比对旧路径 200 落 task.shipped）；
  2. 护栏：无项目仓的遗留编排路径不在本条范围（本案不探，仅声明）。
基线红：探针 1——内置项目 POST /ship 旧路径仍在服役。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-useclose-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, bearer, ensure_builtin_record,
    error_code, event_types, head_of, load_aidev, login_token, make_bound_repo,
    make_code_remote, make_frozen_task, make_operator, push_task_branch, read_events,
    report, submit_code_or_pin, verify_upload, write_three_piece, FIXTURE_CASE_OK,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-useclose-")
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

    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-use-close", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task_id}", "commit_hash": commit}
    submit_code_or_pin(bound, aidev, task_id, code)
    status, document = verify_upload(client, bound, task_id, token, code=code)
    if not bool(status == 200):
        failures.append(f"verify 应 200，实际 HTTP {status}：{str(document)[:200]}")

    # 不 ship 的常规 close → Done（两态同）。
    response = client.post(f"/api/tasks/{task_id}/close",
                           json={"decision": "accept", "repo": BUILTIN_PID},
                           headers=bearer(token))
    if not bool(response.status_code == 200):
        failures.append(f"常规 close 应 200，实际 HTTP {response.status_code}：{response.text[:200]}")

    fingerprint = None
    for event in reversed(read_events(bound)):
        if event.get("task_id") == task_id and event.get("event_type") == "verification.initial":
            fingerprint = (event.get("payload") or {}).get("workspace_fingerprint")
            break

    # 探针 1：POST /ship 对内置任务 409 ship.use_close + 零副作用。
    head_before = head_of(bound)
    events_before = len(event_types(bound, task_id))
    response = client.post(f"/api/tasks/{task_id}/ship",
                           json={"commit_hash": "e" * 40, "workspace_fingerprint": fingerprint,
                                 "repo": BUILTIN_PID},
                           headers=bearer(token))
    try:
        document = response.json()
    except ValueError:
        document = None
    if not bool(response.status_code == 409 and error_code(document) == "ship.use_close"):
        failures.append(f"内置任务 POST /ship 应 409 ship.use_close，实际 HTTP "
                        f"{response.status_code} code={error_code(document)}：{str(document)[:200]}")
    if not bool(head_of(bound) == head_before and len(event_types(bound, task_id)) == events_before):
        failures.append("POST /ship 拒绝非零副作用（事件/HEAD 变化）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())