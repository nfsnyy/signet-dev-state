"""case-repo-param：AC-03 must-not——repo 参数语义统一为逻辑 project_id（现行即绿护栏）。

统一抽象下 repo 参数只表达项目逻辑身份（project_id），代码对账只认远程仓精确
commit（T18 远程 ship 通道语义不动，其冻结案另行回归）。探针全集：
  1. 文件系统路径形态 repo（盘符/UNC/相对/父引用）打任务包读面 → 400
     repo.invalid_identifier，零副作用（事件数不变）；
  2. 未知逻辑 id → 404 repo.not_found；
  3. 命中内置 project_id → 200 ok（省略 repo 同 200，落绑定存储）；
  4. CLI --repo 原样透传逻辑 id：signet_client.requests.build_request 组出的
     请求路径/字段携原值，不改写、不拼本机路径（log 查询串与 close 表单两路）；
  5. 省略 --repo 时 CLI 不捏造 repo 字段（请求无 repo 键/查询串）。
"""

import os
import sys
import tempfile
import time
import types
import urllib.parse
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-repoparam-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import (  # noqa: E402
    PROJECT_ID, bearer, load_aidev, login_token, make_bound_repo, make_operator,
    make_ready_task, report,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import event_path
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t23-repoparam-")
    bound = make_bound_repo(Path(temporary.name))
    make_operator()
    client = TestClient(create_app(str(bound)))
    token = login_token(client, "op-t23", "op-t23-pass")
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    task_id = make_ready_task(bound, aidev)
    events_file = event_path(bound)
    events_before = len(events_file.read_text(encoding="utf-8").splitlines()) if events_file.is_file() else 0

    def expect(label, response, status, code=None):
        if not bool(response.status_code == status):
            failures.append(f"{label} 应 HTTP {status}，实际 {response.status_code}：{response.text[:200]}")
            return
        try:
            document = response.json()
        except ValueError:
            failures.append(f"{label} 响应不是 JSON")
            return
        if code is not None:
            actual = ((document.get("error") or {}).get("code"))
            if not bool(document.get("ok") is False and actual == code):
                failures.append(f"{label} 错误码应 {code}，实际 {actual}：{str(document)[:200]}")

    for label, bad in (("盘符路径", "C:/tmp/state"), ("UNC 路径", "//server/share"),
                       ("相对路径", "a/b"), ("父引用", "..")):
        expect(f"路径形态 repo（{label}）",
               client.get(f"/api/tasks/{task_id}/package", params={"repo": bad}, headers=bearer(token)),
               400, "repo.invalid_identifier")
    expect("未知逻辑 id",
           client.get(f"/api/tasks/{task_id}/package", params={"repo": "project-ghost-t23"}, headers=bearer(token)),
           404, "repo.not_found")
    hit = client.get(f"/api/tasks/{task_id}/package", params={"repo": PROJECT_ID}, headers=bearer(token))
    if not bool(hit.status_code == 200 and hit.json().get("ok") is True):
        failures.append(f"内置 project_id 命中应 200 ok，实际 {hit.status_code}：{hit.text[:200]}")
    omitted = client.get(f"/api/tasks/{task_id}/package", headers=bearer(token))
    if not bool(omitted.status_code == 200 and omitted.json().get("ok") is True):
        failures.append(f"省略 repo 落绑定存储应 200 ok，实际 {omitted.status_code}：{omitted.text[:200]}")
    events_after = len(events_file.read_text(encoding="utf-8").splitlines()) if events_file.is_file() else 0
    if not bool(events_after == events_before):
        failures.append(f"repo 参数探针非零副作用（事件 {events_before}→{events_after}）")

    # CLI 透传探针（build_request 纯组请求，无网络）。
    from signet_client.requests import build_request
    args = types.SimpleNamespace(command="log", repo="project-abc-t23", task_id=task_id, workspace=None)
    method, path, fields, files = build_request("operator", args, None)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(path).query)
    if not bool(query.get("repo") == ["project-abc-t23"]):
        failures.append(f"CLI log --repo 未原样透传逻辑 id：{path}")
    args = types.SimpleNamespace(command="close", repo="project-abc-t23", task_id=task_id,
                                 decision="accept", actor="op-t23", reason=None, push=False,
                                 ship=False, ship_commit=None, ship_fingerprint=None, workspace=None)
    method, path, fields, files = build_request("operator", args, None)
    if not bool((fields or {}).get("repo") == "project-abc-t23"):
        failures.append(f"CLI close --repo 未原样透传逻辑 id：{fields}")
    args = types.SimpleNamespace(command="close", repo=None, task_id=task_id,
                                 decision="accept", actor="op-t23", reason=None, push=False,
                                 ship=False, ship_commit=None, ship_fingerprint=None, workspace=None)
    method, path, fields, files = build_request("operator", args, None)
    if not bool("repo" not in (fields or {})):
        failures.append(f"CLI 省略 --repo 时不得捏造 repo 字段：{fields}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
