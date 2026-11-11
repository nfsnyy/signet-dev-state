"""case-static-style：设计系统静态资源入服务 + 全部既有页面引用同一 stylesheet。

in-process 起 app（临时 git 仓绑定），纯 ASGI 直调（无外部依赖、不占端口）：
  GET /static/style.css      → 200 且含原型关键 token（选择器 + --accent 等变量）
  GET /login(Accept: text/html) → 200 且 <head> 引用 /static/style.css
再用假数据直调 6 个 render_* 页面函数，断言每个响应 <head> 均引用
/static/style.css（REQ-1：7 页面同一视觉语言，消灭文档感）。
"""
import asyncio
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

STYLE_URL = "/static/style.css"
REQUIRED_TOKENS = [
    ".topbar", ".page", ".task-card", ".task-brief", ".feed",
    ".badge", ".chip", "--accent", "--ink", "--line",
]

from aidev.web import pages  # noqa: E402

TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
TITLE = "T7 页面事件流人读渲染"


def build_pages_html():
    """渲染 6 个既有页面（登录页为 app 常量，走 ASGI 断言）。"""
    snapshot = {
        "task_counts": {"Done": 1},
        "pending_verification": [],
        "recent_events": [],
        "task_titles": {TASK: TITLE},
        "project": {"name": "signet", "owner": "nfsnyy"},
        "repo": "signet-dev-state",
        "commit": "b4011fa0000000000000000000000000000000000",
    }
    entries = [{
        "requirement_id": "page-human-readable",
        "title": "页面人面可读性", "status": "confirmed", "priority": "P1",
        "owner": "nfsnyy", "progress": 0.5, "task_count": 2,
    }]
    requirement_detail = {
        "requirement_id": "page-human-readable",
        "title": "页面人面可读性", "status": "confirmed", "priority": "P1",
        "owner": "nfsnyy", "progress": 0.5, "body": "# 正文\n\n样例。",
        "tasks": [TASK],
    }
    detail = {
        "task_id": TASK, "title": TITLE, "state": "In Progress",
        "owner": "nfsnyy", "requirement": "page-human-readable",
        "lease": None, "spec_pin": None,
        "created_at": "2026-11-10T08:40:00Z", "updated_at": "2026-11-10T08:40:00Z",
        "body": "# 样例\n\n待补充。",
        "card": {"title": "样例卡", "criteria": [
            {"criterion_id": "AC-01", "strength": "must", "text": "样例判据"}]},
        "events": [], "task_titles": {TASK: TITLE},
    }
    tasks = [{
        "task_id": TASK, "title": TITLE, "state": "Done",
        "requirement": "page-human-readable", "lease": None, "spec_pin": None,
        "updated_at": "2026-11-10T08:40:00Z",
    }]
    return {
        "overview": pages.render_overview("nfsnyy", snapshot),
        "board": pages.render_board("nfsnyy", tasks),
        "task_detail": pages.render_task_detail("nfsnyy", detail),
        "task_form": pages.render_task_form("nfsnyy", "page-human-readable"),
        "requirements": pages.render_requirements("nfsnyy", entries),
        "requirement_detail": pages.render_requirement_detail("nfsnyy", requirement_detail),
    }


async def asgi_get(app, path, headers=None):
    """最小 ASGI 客户端：返回 (status, headers, body)。"""
    messages = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http", "http_version": "1.1", "method": "GET",
        "path": path, "raw_path": path.encode("ascii"),
        "query_string": b"", "root_path": "",
        "scheme": "http", "server": ("testserver", 80),
        "headers": headers or [],
    }
    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    response_headers = next(
        m["headers"] for m in messages if m["type"] == "http.response.start")
    body = b"".join(m.get("body", b"") for m in messages
                    if m["type"] == "http.response.body")
    return status, dict(response_headers), body.decode("utf-8", "replace")


def main():
    failures = []

    with tempfile.TemporaryDirectory(prefix="aidev-t8-style-") as temporary:
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(
            ["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]},
                             ensure_ascii=False))
            sys.exit(1)

        from aidev.web.app import create_app
        app = create_app(default_repo=str(repo))

        status, _, css = asyncio.run(asgi_get(app, STYLE_URL))
        if status != 200:
            failures.append(f"{STYLE_URL} 状态码 {status}（期望 200）")
        else:
            missing = [token for token in REQUIRED_TOKENS if token not in css]
            if missing:
                failures.append(f"静态样式缺原型 token: {missing}")

        status, _, login_html = asyncio.run(asgi_get(
            app, "/login", headers=[(b"accept", b"text/html")]))
        if status != 200:
            failures.append(f"/login 状态码 {status}（期望 200）")
        elif f'href="{STYLE_URL}"' not in login_html:
            failures.append("/login 未引用 " + STYLE_URL)

    rendered = build_pages_html()
    for name, html in rendered.items():
        if f'href="{STYLE_URL}"' not in html.split("</head>")[0]:
            failures.append(f"页面 {name} 的 <head> 未引用 {STYLE_URL}")
        if not re.search(r"<head>.*</head>", html, re.S):
            failures.append(f"页面 {name} 缺少 head 结构")

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "pages": sorted(rendered)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
