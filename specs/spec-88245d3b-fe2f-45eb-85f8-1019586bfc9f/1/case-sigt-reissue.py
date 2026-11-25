"""case-sigt-reissue：AC-05——SIGT 重发授权远程通道（规格目标红）。

in-proc TestClient（私有 HOME + 临时绑定仓 + Ready 任务夹具）。探针全集：
  1. POST /api/tasks/{task_id}/sigt（体 {actor}，operator 本人登录）→ 200，
     result 恰含 task_id/actor/repo/sigt 四键；sigt 与同 task/actor/repo 的
     claim 签发令牌逐字一致（mint_sigt 确定性重铸），repo 字段=项目 project_id；
  2. 重发零账本副作用：事件流水行数与状态仓 HEAD 均不变；
  3. 重发令牌可直接经服务端验签使用（持该 sigt 读任务状态 200）；
  4. 同参数重发幂等（两次签发逐字一致）；
  5. 匿名 → 401；sigt（本任务）→ 403；未知任务 → 404 task.not_found；
     actor 别名非法 → 400 actor.invalid_alias；
  6. 审计：落 service-audit.jsonl（action="reissue-sigt"，actor=操作 operator，
     source="api"）。
基线红：端点不存在（带凭据 404），探针 1-4、6 失败理由即缺失能力本身。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-resig-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import (  # noqa: E402
    PROJECT_ID, bearer, git, load_aidev, login_token, make_bound_repo, make_operator,
    make_ready_task, report,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.domain import event_path
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t23-resig-")
    bound = make_bound_repo(Path(temporary.name))
    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    anonymous = TestClient(app)  # 无 cookie 会话的匿名探针客户端
    token = login_token(client, "op-t23", "op-t23-pass")
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    task_id = make_ready_task(bound, aidev)

    events_file = event_path(bound)
    events_before = len(events_file.read_text(encoding="utf-8").splitlines()) if events_file.is_file() else 0
    head_before = git(bound, "rev-parse", "HEAD").stdout.strip()

    def expect(label, response, status, code=None):
        if not bool(response.status_code == status):
            failures.append(f"{label} 应 HTTP {status}，实际 {response.status_code}：{response.text[:200]}")
            return None
        try:
            document = response.json()
        except ValueError:
            failures.append(f"{label} 响应不是 JSON")
            return None
        if code is not None:
            actual = ((document.get("error") or {}).get("code"))
            if not bool(document.get("ok") is False and actual == code):
                failures.append(f"{label} 错误码应 {code}，实际 {actual}：{str(document)[:200]}")
        return document

    # 1. 重发：四键恰集 + 确定性逐字一致 + repo=project_id。
    document = expect("sigt 重发", client.post(f"/api/tasks/{task_id}/sigt",
                                               json={"actor": "agent-t23"}, headers=bearer(token)), 200)
    reissued = None
    if document is not None:
        result = document.get("result") or {}
        if not bool(set(result.keys()) == {"task_id", "actor", "repo", "sigt"}):
            failures.append(f"重发响应 result 应恰含 task_id/actor/repo/sigt 四键，实际 {sorted(result.keys())}")
        expected = authn.mint_sigt(task_id, "agent-t23", PROJECT_ID)
        reissued = result.get("sigt")
        if not bool(reissued == expected):
            failures.append("重发 sigt 与 claim 签发令牌（同 task/actor/repo 确定性重铸）不逐字一致")
        if not bool(result.get("repo") == PROJECT_ID and result.get("task_id") == task_id
                    and result.get("actor") == "agent-t23"):
            failures.append(f"重发响应归属字段不符：{result}")

    # 2. 零账本副作用。
    events_after = len(events_file.read_text(encoding="utf-8").splitlines()) if events_file.is_file() else 0
    head_after = git(bound, "rev-parse", "HEAD").stdout.strip()
    if not bool(events_after == events_before and head_after == head_before):
        failures.append(f"重发非零账本副作用（事件 {events_before}→{events_after}，HEAD {head_before[:8]}→{head_after[:8]}）")

    # 3. 重发令牌可用（服务端验签读状态 200）。
    if reissued:
        status_response = client.get(f"/api/tasks/{task_id}/status",
                                     headers={"Authorization": "sigt " + reissued})
        if not bool(status_response.status_code == 200 and status_response.json().get("ok") is True):
            failures.append(f"重发令牌读任务状态应 200 ok，实际 {status_response.status_code}：{status_response.text[:160]}")

    # 4. 幂等重发。
    again = expect("幂等重发", client.post(f"/api/tasks/{task_id}/sigt",
                                           json={"actor": "agent-t23"}, headers=bearer(token)), 200)
    if again is not None and reissued is not None:
        if not bool((again.get("result") or {}).get("sigt") == reissued):
            failures.append("同参数重发应逐字一致（确定性）")

    # 5. 凭据族与错误面。
    expect("匿名重发", anonymous.post(f"/api/tasks/{task_id}/sigt", json={"actor": "agent-t23"}),
           401, "auth.required")
    own_sigt = authn.mint_sigt(task_id, "agent-t23", PROJECT_ID)
    expect("sigt 重发（能力令牌）", client.post(f"/api/tasks/{task_id}/sigt",
                                                json={"actor": "agent-t23"},
                                                headers={"Authorization": "sigt " + own_sigt}), 403)
    expect("未知任务", client.post("/api/tasks/task-ghost-t23/sigt",
                                   json={"actor": "agent-t23"}, headers=bearer(token)),
           404, "task.not_found")
    expect("别名非法", client.post(f"/api/tasks/{task_id}/sigt",
                                   json={"actor": "Bad Actor!"}, headers=bearer(token)),
           400, "actor.invalid_alias")

    # 6. 审计。
    audit_file = authn.audit_path()
    entries = []
    if audit_file.is_file():
        for line in audit_file.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    if not any(e.get("action") == "reissue-sigt" and e.get("actor") == "op-t23" and e.get("source") == "api"
               for e in entries):
        failures.append(f"审计缺 reissue-sigt 条目（actor=op-t23 source=api）（实际 {entries[-6:]}）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
