"""case-req-verbs：需求起草三动词语义与存储约定（REQ-1）。

in-proc 起 app（临时 git 仓 + 临时 HOME），以签发人 nfsnyy / 执行者 spec-t9
的 PAT 驱动：
  create  → requirements/<id>/requirement.md 落盘，frontmatter status=draft，
            状态仓产生 commit + requirement.created 事件；
  重复 create 同 requirement_id → 4xx requirement.exists（不产生第二个文件）；
  update  → 正文与条目修订落盘（readmodel 口径重读可证），再落 commit +
            requirement.updated 事件；draft 与 submitted 期均可修订；
  submit  → frontmatter status 翻转为 submitted + requirement.submitted 事件；
  需求 confirmed 后 update → requirement.not_editable（修订改由人直改文件）。
git 提交数随动词递增，证明「动词写文件 + commit」的存储约定。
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
PASSWORD = "pass-t9-verbs"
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


def post_json(app, path, payload, cookie=None, bearer=None):
    headers = []
    if cookie:
        headers.append((b"cookie", cookie.encode("utf-8")))
    if bearer:
        headers.append((b"authorization", ("Bearer " + bearer).encode("ascii")))
    status, text = asyncio.run(asgi_request(
        app, "POST", path, headers=headers,
        body=json.dumps(payload).encode("utf-8"), content_type="application/json"))
    try:
        return status, json.loads(text)
    except ValueError:
        return status, {"raw": text[:300]}


def commit_count(repo):
    result = subprocess.run(["git", "-C", str(repo), "rev-list", "--count", "HEAD"],
                            capture_output=True, text=True)
    return int(result.stdout.strip()) if result.returncode == 0 else 0


def requirement_status(repo, requirement_id):
    from aidev.readmodel import parse_requirement_text
    path = Path(repo) / "requirements" / requirement_id / "requirement.md"
    if not path.is_file():
        return None, None
    fields, body = parse_requirement_text(path.read_text(encoding="utf-8"))
    return fields, body


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t9-verbs-") as temporary:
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
            failures.append("前置：POST /api/pats 失败 " + str(issue[1].get("error", {}).get("code"))
                            + "（签发面归 case-settings-pat；本用例继续跑，下列动词断言预期全红）")
        pat = (issue[1].get("result") or {}).get("token")
        base_commits = commit_count(repo)

        create_body = {"requirement_id": "req-verbs-main", "title": "动词主探针",
                       "body": "# 背景\n\n初稿。\n\n## 目标\n\n初稿。\n",
                       "entries": [{"id": "REQ-1", "text": "条目一"}, {"id": "REQ-2", "text": "条目二"}]}
        status, create = post_json(app, "/api/requirements", create_body, bearer=pat)
        if status != 200 or not create.get("ok"):
            failures.append(f"create 应 200，实际 {status} {create.get('error', {}).get('code')}")
        fields, body = requirement_status(repo, "req-verbs-main")
        if fields is None:
            failures.append("create 后 requirements/req-verbs-main/requirement.md 未落盘")
        else:
            if fields.get("status") != "draft":
                failures.append(f"create 后 frontmatter status 应 draft，实际 {fields.get('status')}")
            if "- REQ-1" not in body or "- REQ-2" not in body:
                failures.append("create 后正文「判据条目」缺 - REQ-1/- REQ-2 列表项")
        if commit_count(repo) <= base_commits:
            failures.append("create 未产生状态仓 commit")

        dup_status, dup = post_json(app, "/api/requirements", create_body, bearer=pat)
        if dup_status != 400 or dup.get("error", {}).get("code") != "requirement.exists":
            failures.append(f"重复 create 应 400 requirement.exists，实际 {dup_status} "
                            f"{dup.get('error', {}).get('code')}")

        update_body = {"body": "# 背景\n\n二稿修订。\n\n## 目标\n\n初稿。\n",
                       "entries": [{"id": "REQ-1", "text": "条目一（修订）"}, {"id": "REQ-2", "text": "条目二"}]}
        update_status, _update = post_json(app, "/api/requirements/req-verbs-main", update_body, bearer=pat)
        if update_status != 200:
            failures.append(f"draft 期 update 应 200，实际 {update_status}")
        fields, body = requirement_status(repo, "req-verbs-main")
        if fields is not None and "二稿修订" not in body:
            failures.append("update 后正文未反映修订内容")

        submit_status, _submit = post_json(app, "/api/requirements/req-verbs-main/submission", {}, bearer=pat)
        if submit_status != 200:
            failures.append(f"submit 应 200，实际 {submit_status}")
        fields, _body = requirement_status(repo, "req-verbs-main")
        if fields is not None and fields.get("status") != "submitted":
            failures.append(f"submit 后 status 应 submitted，实际 {fields.get('status')}")

        update2_status, _update2 = post_json(app, "/api/requirements/req-verbs-main", update_body, bearer=pat)
        if update2_status != 200:
            failures.append(f"submitted 期 update 应 200（草案期可反复），实际 {update2_status}")

        confirm_status, _confirm = post_json(
            app, "/api/requirements/req-verbs-main/confirm", {"entries": ["REQ-1", "REQ-2"]}, cookie=cookie)
        if confirm_status != 200:
            failures.append(f"前置 confirm 应 200，实际 {confirm_status}")

        edit_status, edit = post_json(app, "/api/requirements/req-verbs-main", update_body, bearer=pat)
        if edit_status != 400 or edit.get("error", {}).get("code") != "requirement.not_editable":
            failures.append(f"confirmed 后 update 应 400 requirement.not_editable，实际 {edit_status} "
                            f"{edit.get('error', {}).get('code')}")

        if commit_count(repo) < base_commits + 3:
            failures.append(f"三次动词（create/update/submit）后 commit 数应 ≥ {base_commits + 3}，"
                            f"实际 {commit_count(repo)}")

        events_file = repo / "events" / "events.jsonl"
        if events_file.is_file():
            events = [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines() if line.strip()]
            types = [e.get("event_type") for e in events
                     if str(e.get("payload", {}).get("requirement_id")) == "req-verbs-main"]
            for expected in ("requirement.created", "requirement.updated", "requirement.submitted"):
                if expected not in types:
                    failures.append(f"事件链缺 {expected}: {types}")
        else:
            failures.append("账本缺 events/events.jsonl")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
