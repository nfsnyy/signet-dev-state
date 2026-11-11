"""case-settings-pat：settings 签发面（REQ-1 页面侧 + PAT 生命周期）。

in-proc 起 app（临时 git 仓 + 进程内临时 HOME，~/.signet 落临时目录）：
  GET /settings            匿名 → 302 /login；会话 cookie → 200 且为 T8 版式
                           （topbar/h1/muted 说明/卡片表单/引用 /static/style.css），
                           含 scope 勾选组（requirement:create/update/submit 可勾、
                           message:send 预留不可选）与有效期档位；
  topbar 用户位            既有 6 个 render_* 页面均含 href="/settings" 入口（⚙ 动线）；
  POST /api/pats           生成 → 完整令牌仅本次响应可见（pat- 前缀）、可解析出
                           user/scope/obo/exp 字段；
  GET /api/pats            列表可见新条目但令牌不完整回显（平台只存散列）；
  POST /api/pats/{id}/revoke → 吊销后凭该令牌调用返回 401 auth.pat_revoked；
  过期 PAT（mint_pat 签过去 exp）→ 调用返回 401 auth.pat_expired。
全部断言走平台错误码，输出 JSON 结算。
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
PASSWORD = "pass-t9-settings"
SCOPE = ["requirement:create", "requirement:update", "requirement:submit"]
STYLE_URL = "/static/style.css"


async def asgi_request(app, method, path, headers=None, body=b"", content_type=None):
    """最小 ASGI 客户端：返回 (status, headers, body_text)。"""
    request_headers = list(headers or [])
    if content_type:
        request_headers.append((b"content-type", content_type.encode("ascii")))
    messages = []

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        messages.append(message)

    scope = {
        "type": "http", "http_version": "1.1", "method": method,
        "path": path, "raw_path": path.encode("ascii"),
        "query_string": b"", "root_path": "",
        "scheme": "http", "server": ("testserver", 80),
        "headers": request_headers,
    }
    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    response_headers = dict(next(m["headers"] for m in messages if m["type"] == "http.response.start"))
    text = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    return status, response_headers, text.decode("utf-8", "replace")


def post_json(app, path, payload, cookie=None, bearer=None):
    headers = []
    if cookie:
        headers.append((b"cookie", cookie.encode("utf-8")))
    if bearer:
        headers.append((b"authorization", ("Bearer " + bearer).encode("ascii")))
    status, _, text = asyncio.run(asgi_request(
        app, "POST", path, headers=headers,
        body=json.dumps(payload).encode("utf-8"),
        content_type="application/json"))
    return status, json.loads(text)


def get(app, path, cookie=None, bearer=None):
    headers = []
    if cookie:
        headers.append((b"cookie", cookie.encode("utf-8")))
    if bearer:
        headers.append((b"authorization", ("Bearer " + bearer).encode("ascii")))
    status, response_headers, text = asyncio.run(asgi_request(app, "GET", path, headers=headers))
    return status, response_headers, text


def existing_pages_html(pages):
    """T8 夹具口径的 6 个既有页面渲染，断言 topbar 用户位 settings 入口。"""
    task = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
    snapshot = {"task_counts": {"Done": 1}, "pending_verification": [], "recent_events": [],
                "task_titles": {task: "样例"}, "project": {"name": "signet", "owner": USER},
                "repo": "repo", "commit": "b4011fa0"}
    entries = [{"requirement_id": "page-human-readable", "title": "样例", "status": "confirmed",
                "priority": "P1", "owner": USER, "progress": 0.5, "task_count": 2}]
    detail = {"requirement_id": "page-human-readable", "title": "样例", "status": "confirmed",
              "priority": "P1", "owner": USER, "progress": 0.5, "body": "# 正文\n\n样例。",
              "tasks": [task]}
    task_detail = {"task_id": task, "title": "样例", "state": "In Progress", "owner": USER,
                   "requirement": "page-human-readable", "lease": None, "spec_pin": None,
                   "created_at": "2026-11-11T08:40:00Z", "updated_at": "2026-11-11T08:40:00Z",
                   "body": "# 样例\n\n待补充。", "card": None,
                   "events": [], "task_titles": {task: "样例"}}
    tasks = [{"task_id": task, "title": "样例", "state": "Done", "requirement": "page-human-readable",
              "lease": None, "spec_pin": None, "updated_at": "2026-11-11T08:40:00Z"}]
    return {
        "overview": pages.render_overview(USER, snapshot),
        "board": pages.render_board(USER, tasks),
        "task_detail": pages.render_task_detail(USER, task_detail),
        "task_form": pages.render_task_form(USER, "page-human-readable"),
        "requirements": pages.render_requirements(USER, entries),
        "requirement_detail": pages.render_requirement_detail(USER, detail),
    }


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t9-settings-") as temporary:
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
        from aidev.web import pages
        from aidev.web.app import create_app

        authn.create_user(USER, PASSWORD)
        app = create_app(default_repo=str(repo))

        status, headers, _ = asyncio.run(asgi_request(app, "GET", "/settings"))
        if status != 302 or headers.get(b"location", b"") != b"/login":
            failures.append(f"匿名 GET /settings 应 302 /login，实际 {status} location={headers.get(b'location')!r}")

        login_status, login_headers, login_text = asyncio.run(asgi_request(
            app, "POST", "/api/login",
            body=json.dumps({"user": USER, "password": PASSWORD}).encode("utf-8"),
            content_type="application/json"))
        login_body = json.loads(login_text)
        if login_status != 200 or not login_body.get("ok"):
            failures.append(f"登录失败: status={login_status} body={login_text[:200]}")
            print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
            sys.exit(1)
        if not login_headers.get(b"set-cookie"):
            cookie = authn.SESSION_COOKIE + "=" + login_body["result"]["token"]
        else:
            cookie_header = login_headers[b"set-cookie"].decode("latin-1")
            cookie = cookie_header.split(";")[0]

        status, _, page = get(app, "/settings", cookie=cookie)
        if status != 200:
            failures.append(f"会话 GET /settings 应 200，实际 {status}")
        else:
            if f'href="{STYLE_URL}"' not in page:
                failures.append("/settings 未引用 " + STYLE_URL)
            if "用户设置" not in page:
                failures.append("/settings 缺页面头「用户设置」")
            if 'class="muted"' not in page or "topbar" not in page:
                failures.append("/settings 缺 T8 版式骨架（topbar/muted 说明）")
            for scope in SCOPE:
                if scope not in page:
                    failures.append(f"/settings 生成表单缺 scope 选项 {scope}")
            if "message:send" not in page:
                failures.append("/settings 生成表单缺 message:send 预留项说明")
            for option in ("24 小时", "7 天", "30 天"):
                if option not in page:
                    failures.append(f"/settings 有效期缺档位「{option}」")
            if "我的 PAT" not in page:
                failures.append("/settings 缺「我的 PAT」列表区")
            if "确认" in page and "本人登录" not in page:
                failures.append("/settings 缺凭证模型不变量说明（confirm 只认本人登录）")

        rendered = existing_pages_html(pages)
        for name, html in rendered.items():
            if 'href="/settings"' not in html:
                failures.append(f"页面 {name} 的 topbar 用户位缺 /settings 入口")

        issue_status, issue = post_json(
            app, "/api/pats", {"label": "spec-t9", "scope": SCOPE, "expires_in": "24h"}, cookie=cookie)
        if issue_status != 200 or not issue.get("ok"):
            failures.append(f"POST /api/pats 生成失败: status={issue_status} code={issue.get('error', {}).get('code')}")
            token = pat_id = None
        else:
            result = issue["result"]
            token = result.get("token") or ""
            pat_id = result.get("pat_id") or ""
            if not token.startswith("pat-"):
                failures.append(f"PAT 令牌缺 pat- 前缀: {token[:24]!r}")
            payload_part = token[len("pat-"):].rsplit("-", 1)[0] if token.startswith("pat-") else ""
            import base64
            try:
                padded = payload_part + "=" * (-len(payload_part) % 4)
                payload = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")))
                for field in ("v", "user", "scope", "obo", "exp"):
                    if field not in payload:
                        failures.append(f"PAT payload 缺字段 {field}: {sorted(payload)}")
                if payload.get("user") != USER or payload.get("obo") != "spec-t9":
                    failures.append(f"PAT payload user/obo 错误: {payload}")
            except Exception as error:  # noqa: BLE001 —— 可诊断输出
                failures.append(f"PAT payload 不可解析: {type(error).__name__}: {error}")

            list_status, _, listing = get(app, "/api/pats", cookie=cookie)
            if list_status != 200:
                failures.append(f"GET /api/pats 应 200，实际 {list_status}")
            else:
                try:
                    listed = json.loads(listing)["result"]
                    pats = listed.get("pats", listed if isinstance(listed, list) else [])
                    if not any(item.get("pat_id") == pat_id for item in pats if isinstance(item, dict)):
                        failures.append("GET /api/pats 列表缺新签发条目")
                    if token and token in listing:
                        failures.append("GET /api/pats 列表完整回显了令牌（应只存散列）")
                except (ValueError, KeyError) as error:
                    failures.append(f"GET /api/pats 响应不可解析: {error}")

            revoke_status, _ = post_json(app, f"/api/pats/{pat_id}/revoke", {}, cookie=cookie)
            if revoke_status != 200:
                failures.append(f"POST /api/pats/{pat_id}/revoke 应 200，实际 {revoke_status}")
            probe_status, probe = post_json(
                app, "/api/requirements",
                {"requirement_id": "req-revoked-probe", "title": "探针", "body": "x", "entries": []},
                bearer=token)
            if probe_status != 401 or probe.get("error", {}).get("code") != "auth.pat_revoked":
                failures.append(f"吊销后令牌应 401 auth.pat_revoked，实际 {probe_status} "
                                f"{probe.get('error', {}).get('code')}")

        try:
            from aidev.authn import mint_pat
        except ImportError:
            mint_pat = None
            failures.append("aidev.authn 缺 mint_pat（PAT 签发辅助函数，规格目标）")
        if mint_pat is not None:
            expired = mint_pat(USER, ["requirement:create"], "spec-t9", "2020-01-01T00:00:00Z")
            exp_status, exp_body = post_json(
                app, "/api/requirements",
                {"requirement_id": "req-expired-probe", "title": "探针", "body": "x", "entries": []},
                bearer=expired)
            if exp_status != 401 or exp_body.get("error", {}).get("code") != "auth.pat_expired":
                failures.append(f"过期 PAT 应 401 auth.pat_expired，实际 {exp_status} "
                                f"{exp_body.get('error', {}).get('code')}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
