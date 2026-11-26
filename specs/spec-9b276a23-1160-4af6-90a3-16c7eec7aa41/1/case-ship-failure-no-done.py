"""case-ship-failure-no-done：AC-07——合入/推送失败不得进入 Done（规格目标红）。

in-proc TestClient（内置项目夹具同 case-builtin-server-ship；单任务 + 探针间
git reset 复位 + 远端 main 回卷——红态下拒绝不生效（200 落账）时复位再走下一探针）。
探针全集：
  1. main 在 verify 后前进（第三方推新 commit）→ close --ship 409
     ship.reverification_required，保持 Verified、零 task.closed/task.shipped
     （基线红：旧本机路径无对账，200 落 Done）；
  2. 远端不可达（bare 远端改名）→ close --ship 409 ship.push_failed，保持
     Verified、零 closed/shipped（基线红：旧路径不与远端交互，200 落 Done）；
  3. 恢复后重试同一 close → 200 落 Done：远端 main == task.shipped
     payload.commit_hash 且 via="server-push"，task.closed/task.shipped 恰各一条
     （基线红：旧路径 payload 无 via=server-push、commit_hash 为 None）。
基线红：探针 1/2/3——内置项目服务端 ship 对账与失败语义不存在。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-shipfail-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, bearer, ensure_builtin_record,
    error_code, git, git_commit, head_of, load_aidev, login_token, make_bound_repo,
    make_code_remote, make_frozen_task, make_operator, push_task_branch, read_events,
    report, reset_bound, submit_code_or_pin, verify_upload, write_three_piece,
    FIXTURE_CASE_OK,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-shipfail-")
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

    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-shipfail", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task_id}", "commit_hash": commit}
    submit_code_or_pin(bound, aidev, task_id, code)
    status, document = verify_upload(client, bound, task_id, token, code=code)
    if not bool(status == 200):
        failures.append(f"verify 应 200，实际 HTTP {status}：{str(document)[:200]}")
    verified_head = head_of(bound)
    base_main = git(remote, "rev-parse", "main").stdout.strip()

    def close_ship():
        response = client.post(f"/api/tasks/{task_id}/close",
                               json={"decision": "accept", "ship": True, "repo": BUILTIN_PID},
                               headers=bearer(token))
        try:
            return response.status_code, response.json()
        except ValueError:
            return response.status_code, None

    def state_of():
        metadata, _ = read_task(task_path(bound, task_id))
        return metadata.get("state")

    def closed_shipped():
        types = [event.get("event_type") for event in read_events(bound)
                 if event.get("task_id") == task_id]
        return types.count("task.closed"), types.count("task.shipped")

    # 探针 1：main 前进 → 409 ship.reverification_required（探后复位 + 远端回卷）。
    (seed / "third-party.txt").write_text("third party\n", encoding="utf-8")
    git(seed, "add", "third-party.txt")
    git_commit(seed, "third party advances main")
    git(seed, "push", "origin", "main")
    status, document = close_ship()
    if not bool(status == 409 and error_code(document) == "ship.reverification_required"):
        failures.append(f"main 前进后 close --ship 应 409 ship.reverification_required，实际 HTTP "
                        f"{status} code={error_code(document)}：{str(document)[:200]}")
    closed, shipped = closed_shipped()
    if not bool(state_of() == "Verified" and closed == 0 and shipped == 0):
        failures.append(f"main 前进拒绝后应保持 Verified 且零 closed/shipped，实际 "
                        f"state={state_of()} closed={closed} shipped={shipped}")
    reset_bound(bound, verified_head)
    git(seed, "push", "--force", "origin", f"{base_main}:refs/heads/main")

    # 探针 2：远端不可达 → 409 ship.push_failed（探后复位）。
    offline = remote.with_name(remote.name + ".offline")
    remote.rename(offline)
    try:
        status, document = close_ship()
    finally:
        offline.rename(remote)
    if not bool(status == 409 and error_code(document) == "ship.push_failed"):
        failures.append(f"远端不可达 close --ship 应 409 ship.push_failed，实际 HTTP {status} "
                        f"code={error_code(document)}：{str(document)[:200]}")
    closed, shipped = closed_shipped()
    if not bool(state_of() == "Verified" and closed == 0 and shipped == 0):
        failures.append(f"push 失败应保持 Verified 且零 closed/shipped，实际 "
                        f"state={state_of()} closed={closed} shipped={shipped}")
    reset_bound(bound, verified_head)

    # 探针 3：恢复后重试同一 close → 200 落 Done。
    status, document = close_ship()
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"恢复后重试 close --ship 应 200，实际 HTTP {status}：{str(document)[:200]}")
    closed, shipped = closed_shipped()
    if not bool(state_of() == "Done" and closed == 1 and shipped == 1):
        failures.append(f"重试成功后应 Done 且 closed/shipped 恰各一条，实际 "
                        f"state={state_of()} closed={closed} shipped={shipped}")
    shipped_event = [event for event in read_events(bound)
                     if event.get("task_id") == task_id
                     and event.get("event_type") == "task.shipped"]
    payload = (shipped_event[-1].get("payload") or {}) if shipped_event else {}
    remote_main = git(remote, "rev-parse", "main").stdout.strip()
    if not bool(remote_main == payload.get("commit_hash") and payload.get("via") == "server-push"):
        failures.append(f"重试落账后远端 main 应等于 server-push 的 payload.commit_hash，实际 "
                        f"main={remote_main[:8]} payload={payload}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())