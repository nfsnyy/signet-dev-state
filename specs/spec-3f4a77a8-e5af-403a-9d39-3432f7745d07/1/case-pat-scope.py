"""case-pat-scope：PAT scope enforcement 与接口隔离（REQ-1 凭证模型）。

in-proc 起 app（临时 git 仓 + 临时 HOME）：签发人 nfsnyy 为执行者标签 spec-t9
签发 PAT（scope=requirement:create/update/submit）后：
  Bearer PAT 调 POST /api/requirements / update / submission 三动词 → 200，
    且账本事件归因 actor=签发人、on_behalf_of=spec-t9；
  Bearer PAT 调 POST /api/requirements/{id}/confirm → 403 authz.pat_scope_denied
    （confirm 永不进 PAT 范围——凭证模型不变量）；
  Bearer PAT 调 operator 域 POST /api/tasks → 403（operator_only 或同族码）；
  Bearer sigt 调需求动词端点 → 403（sigt 不可用于需求面）；
  需求不存在时 update/submission → 404 requirement.not_found。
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
PASSWORD = "pass-t9-scope"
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
    with tempfile.TemporaryDirectory(prefix="aidev-t9-scope-") as temporary:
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

        issue = post_json(app, "/api/pats",
                          {"label": "spec-t9", "scope": SCOPE, "expires_in": "24h"}, cookie=cookie)
        if not issue[1].get("ok"):
            failures.append(f"前置：POST /api/pats 失败 {issue[1].get('error', {}).get('code')}（签发面归 case-settings-pat，本用例依赖它做前置）")
            token = None
        else:
            token = issue[1]["result"]["token"]
        sigt = authn.mint_sigt("task-4590ec5e-75a6-4b4e-92db-f60f84329b4e", USER, str(repo))

        body = {"requirement_id": "req-scope-main", "title": "scope 主探针",
                "body": "# 背景\n\n探针。\n\n## 目标\n\n探针。\n",
                "entries": [{"id": "REQ-1", "text": "探针条目"}]}
        create_status, create = post_json(app, "/api/requirements", body, bearer=token)
        if create_status != 200 or not create.get("ok"):
            failures.append(f"PAT create 应 200，实际 {create_status} {create.get('error', {}).get('code')}")

        update_status, update = post_json(
            app, "/api/requirements/req-scope-main",
            {"body": "# 背景\n\n探针修订。\n\n## 目标\n\n探针。\n",
             "entries": [{"id": "REQ-1", "text": "探针条目（修订）"}]}, bearer=token)
        if update_status != 200 or not update.get("ok"):
            failures.append(f"PAT update 应 200，实际 {update_status} {update.get('error', {}).get('code')}")

        submit_status, submit = post_json(app, "/api/requirements/req-scope-main/submission", {}, bearer=token)
        if submit_status != 200 or not submit.get("ok"):
            failures.append(f"PAT submit 应 200，实际 {submit_status} {submit.get('error', {}).get('code')}")

        confirm_status, confirm = post_json(
            app, "/api/requirements/req-scope-main/confirm", {"entries": ["REQ-1"]}, bearer=token)
        if confirm_status != 403 or confirm.get("error", {}).get("code") != "authz.pat_scope_denied":
            failures.append(f"PAT confirm 应 403 authz.pat_scope_denied，实际 {confirm_status} "
                            f"{confirm.get('error', {}).get('code')}")

        op_status, op = post_json(app, "/api/tasks",
                                  {"title": "探针", "requirement": "req-scope-main"}, bearer=token)
        if op_status != 403:
            failures.append(f"PAT 调 operator 域 POST /api/tasks 应 403，实际 {op_status} "
                            f"{op.get('error', {}).get('code')}")

        sigt_status, sigt_body = post_json(app, "/api/requirements", body, bearer=sigt, scheme="sigt")
        if sigt_status != 403:
            failures.append(f"sigt 调需求动词端点应 403，实际 {sigt_status} "
                            f"{sigt_body.get('error', {}).get('code')}")

        missing_status, missing = post_json(
            app, "/api/requirements/req-not-exist", {"body": "x", "entries": []}, bearer=token)
        if missing_status != 404 or missing.get("error", {}).get("code") != "requirement.not_found":
            failures.append(f"对不存在需求 update 应 404 requirement.not_found，实际 {missing_status} "
                            f"{missing.get('error', {}).get('code')}")

        if create.get("ok"):
            events_file = repo / "events" / "events.jsonl"
            if not events_file.is_file():
                failures.append("create 后账本缺 events/events.jsonl")
            else:
                events = [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines() if line.strip()]
                req_events = [e for e in events if str(e.get("payload", {}).get("requirement_id")) == "req-scope-main"]
                for expected in ("requirement.created", "requirement.updated", "requirement.submitted"):
                    if not any(e.get("event_type") == expected for e in req_events):
                        failures.append(f"账本缺 {expected} 事件")
                for e in req_events:
                    if e.get("actor") != USER or e.get("on_behalf_of") != "spec-t9":
                        failures.append(f"{e.get('event_type')} 归因错误: actor={e.get('actor')} "
                                        f"on_behalf_of={e.get('on_behalf_of')}（期望 {USER}/spec-t9）")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
