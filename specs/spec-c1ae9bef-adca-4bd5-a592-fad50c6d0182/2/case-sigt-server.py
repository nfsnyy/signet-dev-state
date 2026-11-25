"""case-sigt-server：AC-06——SIGT 真实性/任务/项目边界由服务端裁决，坏令牌与越权令牌零副作用（现行即绿）。

in-proc TestClient（私有 HOME + 临时绑定仓 + 双 Ready 任务夹具）。探针全集：
  1. 伪造 sigt（格式合法、签名错）POST /api/tasks/{A}/claims → 401 auth.required；
  2. 任务 B 的 sigt 打任务 A claims → 403 authz.task_mismatch；
  3. 跨项目 sigt（repo=project-other）打任务 A claims → 403 authz.project_denied；
  4. 任务 B sigt 读任务 A 状态 → 403 authz.task_mismatch（读面守卫）；
  5. 任务 B sigt 打任务 A blocks → 403 authz.task_mismatch；
  6. 任务 B sigt 打任务 A submission（multipart 带报告文件）→ 403 authz.task_mismatch；
  7. 正控（最后执行，允许状态变化）：任务 B sigt 打任务 B claims → 200 ok+租约，
     随后 GET /api/tasks/{B}/package 携该 sigt → 200。
  零副作用断言（探针 1-6 全程）：events.jsonl 行数不变、任务 A task.md 字节不变；
  每个拒绝体形态 {ok:false,error:{code:str}}。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-sigt-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import make_bound_repo, make_ready_task, load_aidev, report, PROJECT_ID  # noqa: E402


def forge(token):
    return token[:-1] + ("0" if token[-1] != "0" else "1")


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.domain import event_path, task_path
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t22-sigt-")
    bound = make_bound_repo(Path(temporary.name))
    client = TestClient(create_app(str(bound)))
    task_a = make_ready_task(bound, aidev, "t22-sigt-task-a")
    task_b = make_ready_task(bound, aidev, "t22-sigt-task-b")

    sigt_a = authn.mint_sigt(task_a, "owner-x", PROJECT_ID)
    sigt_b = authn.mint_sigt(task_b, "owner-x", PROJECT_ID)
    sigt_foreign_project = authn.mint_sigt(task_a, "owner-x", "project-other")
    sigt_forged = forge(sigt_a)

    events_file = event_path(bound)
    events_before = events_file.read_text(encoding="utf-8").splitlines() if events_file.is_file() else []
    task_a_md_before = task_path(bound, task_a).read_bytes()

    def expect_reject(label, response, status, code):
        if not bool(response.status_code == status):
            failures.append(f"{label} 应 HTTP {status}，实际 {response.status_code}：{response.text[:200]}")
            return
        try:
            document = response.json()
        except ValueError:
            failures.append(f"{label} 响应不是 JSON")
            return
        if not bool(document.get("ok") is False and isinstance(document.get("error"), dict)
                      and isinstance(document["error"].get("code"), str)):
            failures.append(f"{label} 拒绝体形态不符: {str(document)[:200]}")
        elif not bool(document["error"]["code"] == code):
            failures.append(f"{label} 错误码应 {code}，实际 {document['error']['code']}")

    def check_zero_side_effects(label):
        events_now = events_file.read_text(encoding="utf-8").splitlines() if events_file.is_file() else []
        if not bool(len(events_now) == len(events_before)):
            failures.append(f"{label} 后事件数变化（{len(events_before)}→{len(events_now)}），非零副作用")
        if not bool(task_path(bound, task_a).read_bytes() == task_a_md_before):
            failures.append(f"{label} 后任务 A task.md 被改动，非零副作用")

    expect_reject(
        "伪造 sigt claims",
        client.post(f"/api/tasks/{task_a}/claims", json={"actor": "owner-x"},
                    headers={"Authorization": "sigt " + sigt_forged}),
        401, "auth.required")
    check_zero_side_effects("伪造 sigt claims")

    expect_reject(
        "跨任务 sigt claims",
        client.post(f"/api/tasks/{task_a}/claims", json={"actor": "owner-x"},
                    headers={"Authorization": "sigt " + sigt_b}),
        403, "authz.task_mismatch")
    check_zero_side_effects("跨任务 sigt claims")

    expect_reject(
        "跨项目 sigt claims",
        client.post(f"/api/tasks/{task_a}/claims", json={"actor": "owner-x"},
                    headers={"Authorization": "sigt " + sigt_foreign_project}),
        403, "authz.project_denied")
    check_zero_side_effects("跨项目 sigt claims")

    expect_reject(
        "跨任务 sigt 读状态",
        client.get(f"/api/tasks/{task_a}/status", headers={"Authorization": "sigt " + sigt_b}),
        403, "authz.task_mismatch")
    check_zero_side_effects("跨任务 sigt 读状态")

    expect_reject(
        "跨任务 sigt blocks",
        client.post(f"/api/tasks/{task_a}/blocks", json={"reason": "t22 probe"},
                    headers={"Authorization": "sigt " + sigt_b}),
        403, "authz.task_mismatch")
    check_zero_side_effects("跨任务 sigt blocks")

    expect_reject(
        "跨任务 sigt submission",
        client.post(f"/api/tasks/{task_a}/submission",
                    files={"report": ("report.json", b'{"implemented":"x","executed":[],"not_executed":[],"deviations":[],"collaboration_requests":[]}', "application/json")},
                    headers={"Authorization": "sigt " + sigt_b}),
        403, "authz.task_mismatch")
    check_zero_side_effects("跨任务 sigt submission")

    positive = client.post(f"/api/tasks/{task_b}/claims", json={"actor": "owner-x"},
                           headers={"Authorization": "sigt " + sigt_b})
    if not bool(positive.status_code == 200 and positive.json().get("ok") is True):
        failures.append(f"正控（任务 B sigt 打任务 B claims）应 200 ok，实际 {positive.status_code}：{positive.text[:200]}")
    else:
        package = client.get(f"/api/tasks/{task_b}/package", headers={"Authorization": "sigt " + sigt_b})
        if not bool(package.status_code == 200 and package.json().get("ok") is True):
            failures.append(f"正控任务 B 任务包读取应 200 ok，实际 {package.status_code}：{package.text[:200]}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
