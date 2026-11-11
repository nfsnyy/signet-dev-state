"""case-confirm-channel：confirm 双通道 + 逐条打勾 + 事件人读（REQ-2）。

in-proc 起 app（临时 git 仓 + 临时 HOME）：PAT 把需求推到 submitted 后——
  需求详情页渲染逐条打勾清单（每条 REQ 一个 checkbox + confirm 表单 action
    指向 /api/requirements/{id}/confirm）与条目状态推导展示；
  PAT confirm → 403；sigt confirm → 403（凭证不可代过）；
  勾选清单缺条/多条/编号不存在 → requirement.entries_mismatch；
  本人会话 cookie confirm 全量清单 → 200，frontmatter status=confirmed，
    恰好一个 requirement.confirmed 事件（payload 含逐条清单），
    归因 actor=on_behalf_of=登录人；
  requirement.* 样例事件（events_fixture）describe_event 输出不含裸
    event_type 串与 36 位 UUID（T7 兜底纪律 + 覆盖集补样例）。
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)
sys.path.insert(0, str(Path(__file__).resolve().parent))

USER = "nfsnyy"
PASSWORD = "pass-t9-confirm"
SCOPE = ["requirement:create", "requirement:update", "requirement:submit"]
UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")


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
    with tempfile.TemporaryDirectory(prefix="aidev-t9-confirm-") as temporary:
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
        from aidev.readmodel import parse_requirement_text, requirement_detail
        from aidev.web import eventcaption, pages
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
                            + "（签发面归 case-settings-pat；本用例继续直写需求文件跑后续断言）")
            pat = None
        else:
            pat = issue[1]["result"]["token"]
        sigt = authn.mint_sigt("task-4590ec5e-75a6-4b4e-92db-f60f84329b4e", USER, str(repo))

        def direct_requirement(requirement_id, status, entries):
            """PAT 前置缺失时（签发面未实现）直写需求文件，让本用例目标断言可跑。"""
            lines = ["---", f"requirement_id: {requirement_id}", "title: 探针", f"status: {status}",
                     "priority: P1", "owner: " + USER, "created_at: 2026-11-11T00:00:00.000Z",
                     "updated_at: 2026-11-11T00:00:00.000Z", "---", "", "# 探针", "", "## 判据条目", ""]
            lines += [f"- {entry['id']}：{entry['text']}" for entry in entries]
            directory = repo / "requirements" / requirement_id
            directory.mkdir(parents=True, exist_ok=True)
            (directory / "requirement.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")

        ENTRIES = [{"id": "REQ-1", "text": "条目一"}, {"id": "REQ-2", "text": "条目二"}]
        created = post_json(app, "/api/requirements", {
            "requirement_id": "req-confirm-main", "title": "confirm 探针",
            "body": "# 背景\n\n探针。\n\n## 目标\n\n探针。\n", "entries": ENTRIES}, bearer=pat)
        if created[1].get("ok"):
            post_json(app, "/api/requirements/req-confirm-main/submission", {}, bearer=pat)
        else:
            direct_requirement("req-confirm-main", "submitted", ENTRIES)

        detail = requirement_detail(str(repo), "req-confirm-main")
        if detail is None:
            failures.append("readmodel.requirement_detail 读不到 req-confirm-main")
        else:
            try:
                html = pages.render_requirement_detail(USER, detail)
            except Exception as error:  # noqa: BLE001 —— 渲染不抛异常是底线
                failures.append(f"需求详情页渲染抛异常 {type(error).__name__}: {error}")
                html = ""
            if 'type="checkbox"' not in html:
                failures.append("需求详情页缺逐条打勾 checkbox 清单")
            for entry in ("REQ-1", "REQ-2"):
                if entry not in html:
                    failures.append(f"逐条打勾清单缺条目 {entry}")
            if "/api/requirements/req-confirm-main/confirm" not in html:
                failures.append("需求详情页缺指向 confirm 端点的表单 action")
            if "已确认" not in html and "草案" not in html:
                failures.append("需求详情页缺条目状态推导展示（草案/已确认）")

        pat_status, pat_body = post_json(
            app, "/api/requirements/req-confirm-main/confirm", {"entries": ["REQ-1", "REQ-2"]}, bearer=pat)
        if pat_status != 403:
            failures.append(f"PAT confirm 应 403，实际 {pat_status} {pat_body.get('error', {}).get('code')}")
        sigt_status, sigt_body = post_json(
            app, "/api/requirements/req-confirm-main/confirm",
            {"entries": ["REQ-1", "REQ-2"]}, bearer=sigt, scheme="sigt")
        if sigt_status != 403:
            failures.append(f"sigt confirm 应 403，实际 {sigt_status} {sigt_body.get('error', {}).get('code')}")

        for bad_entries in (["REQ-1"], ["REQ-1", "REQ-2", "REQ-3"], ["REQ-9"]):
            bad_status, bad = post_json(
                app, "/api/requirements/req-confirm-main/confirm",
                {"entries": bad_entries}, cookie=cookie)
            if bad_status != 400 or bad.get("error", {}).get("code") != "requirement.entries_mismatch":
                failures.append(f"勾选清单 {bad_entries} 应 400 requirement.entries_mismatch，"
                                f"实际 {bad_status} {bad.get('error', {}).get('code')}")

        ok_status, ok_body = post_json(
            app, "/api/requirements/req-confirm-main/confirm",
            {"entries": ["REQ-1", "REQ-2"]}, cookie=cookie)
        if ok_status != 200 or not ok_body.get("ok"):
            failures.append(f"本人会话 confirm 应 200，实际 {ok_status} {ok_body.get('error', {}).get('code')}")

        path = repo / "requirements" / "req-confirm-main" / "requirement.md"
        fields, _body = parse_requirement_text(path.read_text(encoding="utf-8"))
        if fields.get("status") != "confirmed":
            failures.append(f"confirm 后 frontmatter status 应 confirmed，实际 {fields.get('status')}")

        events_path = repo / "events" / "events.jsonl"
        if not events_path.is_file():
            failures.append("confirm 后账本缺 events/events.jsonl（requirement.confirmed 事件无从核验）")
            events = []
        else:
            events = [json.loads(line) for line in
                      events_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        confirmed = [e for e in events if e.get("event_type") == "requirement.confirmed"
                     and str(e.get("payload", {}).get("requirement_id")) == "req-confirm-main"]
        if len(confirmed) != 1:
            failures.append(f"requirement.confirmed 事件应恰好 1 个，实际 {len(confirmed)}")
        else:
            event = confirmed[0]
            if sorted(event.get("payload", {}).get("entries", [])) != ["REQ-1", "REQ-2"]:
                failures.append(f"confirm 事件 payload.entries 错误: {event.get('payload')}")
            if event.get("actor") != USER or event.get("on_behalf_of") != USER:
                failures.append(f"confirm 事件归因应 actor=on_behalf_of={USER}，实际 "
                                f"{event.get('actor')}/{event.get('on_behalf_of')}")

        from events_fixture import FIXTURE_EVENTS
        for event in FIXTURE_EVENTS:
            caption = eventcaption.describe_event(event)
            etype = event["event_type"]
            if etype in caption:
                failures.append(f"caption 退化：{etype} 输出含裸 event_type: {caption}")
            if UUID_RE.search(caption):
                failures.append(f"caption 含裸 UUID: {caption}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
