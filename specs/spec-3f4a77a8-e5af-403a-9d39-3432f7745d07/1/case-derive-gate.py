"""case-derive-gate：门禁①未确认需求不可派生（REQ-6 ①）。

in-proc 起 app（临时 git 仓 + 临时 HOME）：经 PAT/会话造出三形态需求——
  req-gate-draft（draft）、req-gate-submitted（submitted）、req-gate-confirmed
  （confirmed）；POST /api/tasks（init-task 派生端点，本人会话凭据）——
  draft / submitted 两形态 → 拒绝 requirement.not_confirmed（4xx，error.code
  可诊断）；requirement 引用不存在 → requirement.not_found（404）；
  confirmed → 放行（任务创建成功，metadata.requirement 记录引用）；
  页面表单 POST /tasks（同一条创建路径）对未确认需求同样拒绝（不 303、
  状态仓 tasks/ 不产生新任务）。
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlencode

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"
PASSWORD = "pass-t9-gate"
SCOPE = ["requirement:create", "requirement:update", "requirement:submit"]


async def asgi_request(app, method, path, headers=None, body=b"", content_type=None):
    request_headers = list(headers or [])
    if content_type:
        request_headers.append((b"content-type", content_type.encode("ascii")))
    messages = []

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {"type": "http", "http_version": "1.1", "method": method,
             "path": path, "raw_path": path.encode("ascii"),
             "query_string": b"", "root_path": "", "scheme": "http",
             "server": ("testserver", 80), "headers": request_headers}
    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    response_headers = dict(next(m["headers"] for m in messages if m["type"] == "http.response.start"))
    text = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, response_headers, text.decode("utf-8", "replace")


def post_json(app, path, payload, cookie=None, bearer=None):
    headers = [(b"cookie", cookie.encode("utf-8"))] if cookie else []
    if bearer:
        headers.append((b"authorization", ("Bearer " + bearer).encode("ascii")))
    status, _, text = asyncio.run(asgi_request(
        app, "POST", path, headers=headers,
        body=json.dumps(payload).encode("utf-8"), content_type="application/json"))
    try:
        return status, json.loads(text)
    except ValueError:
        return status, {"raw": text[:300]}


def task_dirs(repo):
    tasks = Path(repo) / "tasks"
    return sorted(p.name for p in tasks.iterdir()) if tasks.is_dir() else []


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t9-gate-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)

        from aidev import authn
        from aidev.web.app import create_app

        authn.create_user(USER, PASSWORD)
        app = create_app(default_repo=str(repo))

        _status, _headers, login_text = asyncio.run(asgi_request(
            app, "POST", "/api/login",
            body=json.dumps({"user": USER, "password": PASSWORD}).encode("utf-8"),
            content_type="application/json"))
        login = json.loads(login_text)
        if not login.get("ok"):
            failures.append("登录失败: " + login_text[:200])
            print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
            sys.exit(1)
        cookie = authn.SESSION_COOKIE + "=" + login["result"]["token"]

        issue = post_json(app, "/api/pats",
                          {"label": "spec-t9", "scope": SCOPE, "expires_in": "24h"}, cookie=cookie)
        if not issue[1].get("ok"):
            failures.append("前置：POST /api/pats 失败 " + str(issue[1].get("error", {}).get("code"))
                            + "（签发面归 case-settings-pat；本用例直写需求文件跑门禁断言）")
        pat = (issue[1].get("result") or {}).get("token")

        def direct_requirement(requirement_id, status):
            text = ("---\nrequirement_id: " + requirement_id + "\ntitle: 门禁探针\nstatus: " + status
                    + "\npriority: P1\nowner: " + USER
                    + "\ncreated_at: 2026-11-11T00:00:00.000Z\nupdated_at: 2026-11-11T00:00:00.000Z\n---"
                    + "\n\n# 门禁探针\n\n## 判据条目\n\n- REQ-1：条目一。\n")
            directory = repo / "requirements" / requirement_id
            directory.mkdir(parents=True, exist_ok=True)
            (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")

        def create_requirement(requirement_id, status):
            created = post_json(app, "/api/requirements", {
                "requirement_id": requirement_id, "title": "门禁探针",
                "body": "# 背景\n\n探针。\n\n## 目标\n\n探针。\n",
                "entries": [{"id": "REQ-1", "text": "条目一"}]}, bearer=pat)
            if created[1].get("ok"):
                if status == "submitted":
                    post_json(app, f"/api/requirements/{requirement_id}/submission", {}, bearer=pat)
                if status == "confirmed":
                    post_json(app, f"/api/requirements/{requirement_id}/submission", {}, bearer=pat)
                    confirm = post_json(app, f"/api/requirements/{requirement_id}/confirm",
                                        {"entries": ["REQ-1"]}, cookie=cookie)
                    if confirm[0] != 200:
                        direct_requirement(requirement_id, status)
            else:
                failures.append(f"create {requirement_id} 走 PAT 失败 "
                                f"{created[1].get('error', {}).get('code')}（直写文件兜底，门禁断言继续）")
                direct_requirement(requirement_id, status)

        create_requirement("req-gate-draft", "draft")
        create_requirement("req-gate-submitted", "submitted")
        create_requirement("req-gate-confirmed", "confirmed")

        for requirement_id in ("req-gate-draft", "req-gate-submitted"):
            status, body = post_json(app, "/api/tasks",
                                     {"title": "派生探针", "requirement": requirement_id}, cookie=cookie)
            if status != 400 or body.get("error", {}).get("code") != "requirement.not_confirmed":
                failures.append(f"{requirement_id} 派生应 400 requirement.not_confirmed，"
                                f"实际 {status} {body.get('error', {}).get('code')}")

        status, body = post_json(app, "/api/tasks",
                                 {"title": "派生探针", "requirement": "req-gate-missing"}, cookie=cookie)
        if status != 404 or body.get("error", {}).get("code") != "requirement.not_found":
            failures.append(f"不存在需求派生应 404 requirement.not_found，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        before = task_dirs(repo)
        status, body = post_json(app, "/api/tasks",
                                 {"title": "派生探针", "requirement": "req-gate-confirmed"}, cookie=cookie)
        after = task_dirs(repo)
        if status != 200 or not body.get("ok"):
            failures.append(f"confirmed 需求派生应 200，实际 {status} {body.get('error', {}).get('code')}")
        elif len(after) != len(before) + 1:
            failures.append(f"confirmed 派生未产生新任务目录: {before} → {after}")
        else:
            task_id = body["result"]["task_id"]
            metadata_text = (Path(repo) / "tasks" / task_id / "task.md").read_text(encoding="utf-8")
            if "req-gate-confirmed" not in metadata_text:
                failures.append(f"派生任务 metadata 未记录 requirement 引用: task_id={task_id}")

        form_body = urlencode({"title": "页面派生探针", "requirement": "req-gate-draft"}).encode("utf-8")
        page_status, page_headers, _page_text = asyncio.run(asgi_request(
            app, "POST", "/tasks",
            headers=[(b"cookie", cookie.encode("utf-8"))],
            body=form_body, content_type="application/x-www-form-urlencoded"))
        if page_status == 303 or len(task_dirs(repo)) > len(before) + 1:
            failures.append(f"页面表单对未确认需求应拒绝（不 303 不建任务），实际 status={page_status}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
