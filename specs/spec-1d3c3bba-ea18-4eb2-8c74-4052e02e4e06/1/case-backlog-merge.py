"""case-backlog-merge：backlog 归并/立项落事件并可跳转需求条目（REQ-5 / AC-06）。

ASGI 直调端点 + 领域断言（临时 git 仓 + 临时 HOME）。断言——
  POST /api/requirements/{id}/backlog-merge：PAT/sigt 403 authz.session_required；
  backlog_task_id 不存在 → 404 task.not_found；entry_id 不命中 → 400 requirement.entry_not_found；
  本人会话成功 → 恰一个 requirement.merged 事件（payload 四字段）并 git commit；
  需求详情页条目行渲染「归并自 #短码」徽标（链 /tasks/{id}）+ 行锚点 id="entry-REQ-x"；
  backlog 任务时间线 caption 人读句含 /requirements/{id}#entry-{REQ-x} 链接。
被测能力尚未实现：端点 404 / 服务函数缺失即红态交付。
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

USER = "nfsnyy"
PASSWORD = "pass-t10-merge"

REQ_MD = """---
requirement_id: req-merge-main
title: 归并探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 归并探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
"""


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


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
    text = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, text.decode("utf-8", "replace")


def post_json(app, path, payload, cookie=None, bearer=None, scheme="Bearer"):
    headers = []
    if cookie:
        headers.append((b"cookie", cookie.encode("utf-8")))
    if bearer:
        headers.append((b"authorization", f"{scheme} {bearer}".encode("ascii")))
    status, text = asyncio.run(asgi_request(
        app, "POST", path, headers=headers,
        body=json.dumps(payload).encode("utf-8"), content_type="application/json"))
    try:
        return status, json.loads(text)
    except ValueError:
        return status, {"raw": text[:300]}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t10-merge-") as temporary:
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
        from aidev.readmodel import requirement_detail
        from aidev.service import init_task
        from aidev.web import eventcaption, pages
        from aidev.web.app import create_app

        write_requirement(repo, "req-merge-main", REQ_MD)
        git_commit_all(repo, "requirements")

        backlog_task = init_task(str(repo), str(Path(temporary) / "ws-backlog"),
                                 "平台改进 backlog（enhancement 登记处）",
                                 "iteration-3-platform", USER, USER)["task_id"]
        git_commit_all(repo, "backlog task")

        authn.create_user(USER, PASSWORD)
        app = create_app(default_repo=str(repo))
        _status, login_text = asyncio.run(asgi_request(
            app, "POST", "/api/login",
            body=json.dumps({"user": USER, "password": PASSWORD}).encode("utf-8"),
            content_type="application/json"))
        login = json.loads(login_text)
        if not login.get("ok"):
            failures.append("登录失败: " + login_text[:200])
            print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
            sys.exit(1)
        cookie = authn.SESSION_COOKIE + "=" + login["result"]["token"]
        pat = authn.mint_pat(USER, ["requirement:create"], "spec-t10", "2099-01-01T00:00:00Z")
        sigt = authn.mint_sigt(backlog_task, USER, str(repo))

        events_path = repo / "events" / "events.jsonl"

        def read_events():
            if not events_path.is_file():
                return []
            return [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()]

        def merged_events():
            return [e for e in read_events() if e.get("event_type") == "requirement.merged"
                    and str((e.get("payload") or {}).get("requirement_id")) == "req-merge-main"]

        # 形态一：凭证闸门
        status, body = post_json(app, "/api/requirements/req-merge-main/backlog-merge",
                                 {"backlog_task_id": backlog_task, "entry_id": "REQ-1"}, bearer=pat)
        if status != 403:
            failures.append(f"PAT 归并应 403（scope 层或会话层拒绝），实际 {status} "
                            f"{body.get('error', {}).get('code')}")
        status, body = post_json(app, "/api/requirements/req-merge-main/backlog-merge",
                                 {"backlog_task_id": backlog_task, "entry_id": "REQ-1"},
                                 bearer=sigt, scheme="sigt")
        if not (status == 403 and body.get("error", {}).get("code") == "authz.session_required"):
            failures.append(f"sigt 归并应 403 authz.session_required，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        # 形态二：backlog_task_id 不存在 → 404 task.not_found
        status, body = post_json(app, "/api/requirements/req-merge-main/backlog-merge",
                                 {"backlog_task_id": "task-ffffffff-ffff-4fff-8fff-ffffffffffff",
                                  "entry_id": "REQ-1"}, cookie=cookie)
        if not (status == 404 and body.get("error", {}).get("code") == "task.not_found"):
            failures.append(f"不存在 backlog 任务应 404 task.not_found，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        # 形态三：entry_id 不命中 → 400 requirement.entry_not_found
        status, body = post_json(app, "/api/requirements/req-merge-main/backlog-merge",
                                 {"backlog_task_id": backlog_task, "entry_id": "REQ-9"}, cookie=cookie)
        if not (status == 400 and body.get("error", {}).get("code") == "requirement.entry_not_found"):
            failures.append(f"未知条目应 400 requirement.entry_not_found，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        # 形态四：本人会话成功归并
        before = len(read_events())
        status, body = post_json(app, "/api/requirements/req-merge-main/backlog-merge",
                                 {"backlog_task_id": backlog_task, "entry_id": "REQ-1"}, cookie=cookie)
        if not (status == 200 and body.get("ok")):
            failures.append(f"本人会话归并应 200，实际 {status} "
                            f"{body.get('error', {}).get('code') or body.get('raw', '')[:120]}")
        merged = merged_events()
        if not bool(len(merged) == 1):
            failures.append(f"requirement.merged 事件应恰好 1 个，实际 {len(merged)}")
        else:
            event = merged[0]
            payload = event.get("payload") or {}
            expected = {"requirement_id": "req-merge-main", "entry_id": "REQ-1",
                        "backlog_task_id": backlog_task, "actor": USER}
            for key, value in expected.items():
                if not bool(payload.get(key) == value):
                    failures.append(f"merged 事件 payload.{key} 应 {value!r}，实际 {payload.get(key)!r}")
            if not bool(event.get("actor") == USER):
                failures.append(f"merged 事件归因 actor 应 {USER}，实际 {event.get('actor')}")

        # 形态五：需求页条目锚点 + 归并徽标
        detail = requirement_detail(str(repo), "req-merge-main")
        if detail is None:
            failures.append("requirement_detail 读不到 req-merge-main")
        else:
            html = pages.render_requirement_detail(USER, detail)
            if 'id="entry-REQ-1"' not in html:
                failures.append('详情页条目行缺锚点 id="entry-REQ-1"')
            if f"/tasks/{backlog_task}" not in html:
                failures.append("详情页条目区缺归并来源任务链接")
            if "归并自" not in html:
                failures.append("详情页条目区缺「归并自」徽标文字")

        # 形态六：caption 人读句含需求条目链接且不退化
        if merged:
            caption = eventcaption.describe_event(merged[0], None)
            if not (isinstance(caption, str) and caption.strip() and "requirement.merged" not in caption):
                failures.append(f"requirement.merged caption 退化: {caption!r}")
            if not bool("entry-REQ-1" in caption):
                failures.append(f"caption 缺需求条目锚点链接: {caption!r}")
        if not bool(len(read_events()) > before):
            failures.append("归并后事件流无新增（应落 requirement.merged）")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
