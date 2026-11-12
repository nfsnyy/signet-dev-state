"""case-req-closeout：需求收口=全部条目 Done + 人确认落事件（REQ-4 / AC-04）。

ASGI 直调端点 + 领域断言（临时 git 仓 + 临时 HOME）。断言——
  POST /api/requirements/{id}/closeout：未登录 401 / PAT 403 / sigt 403（authz.session_required）；
  覆盖率不足 → 400 requirement.not_closable（零副作用：状态不变、无事件）；
  全条目覆盖 + 本人会话 → 200、status=closed、恰一个 requirement.closed 事件
  （payload 逐条清单 + 确认人，归因 actor=on_behalf_of=登录人）；
  重复收口 → 400 requirement.invalid_state；
  closed 需求：派生闸门 requirement.not_confirmed、freeze 追溯 c6.traceability_mismatch；
  列表/详情渲染 closed 徽标（badge css 类 closed）；caption 人读句不退化。
被测能力尚未实现：closeout 端点 404 / 服务函数缺失即红态交付。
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

USER = "nfsnyy"
PASSWORD = "pass-t10-closeout"

REQ_FULL_MD = """---
requirement_id: req-close-full
title: 收口探针
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-12T00:00:00.000Z
updated_at: 2026-11-12T00:00:00.000Z
---

# 收口探针

## 判据条目

- REQ-1：条目一。
- REQ-2：条目二。
"""

REQ_HALF_MD = REQ_FULL_MD.replace("req-close-full", "req-close-half")


def write_requirement(repo, requirement_id, text):
    directory = Path(repo) / "requirements" / requirement_id
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "requirement.md").write_text(text, encoding="utf-8", newline="\n")


def git_commit_all(repo, message):
    subprocess.run(["git", "-C", str(repo), "add", "-A"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t10", "-c",
                    "user.email=t10@example.invalid", "commit", "-m", message],
                   capture_output=True)


def patch_task_metadata(repo, task_id, **updates):
    """直写任务 task.md frontmatter（补 req_items / 改 state 的设定桩）。"""
    from aidev.taskfile import read_task, write_task
    path = Path(repo) / "tasks" / task_id / "task.md"
    metadata, body = read_task(path)
    metadata.update(updates)
    write_task(path, metadata, body)


def build_three_piece(anchor_pairs):
    criteria = [{"criterion_id": cid, "strength": "must", "reqs": reqs, "text": f"判据 {cid}"}
                for cid, reqs in anchor_pairs]
    cases = [{"case_id": f"case-{i}", "title": f"用例 {i}",
              "command": ["python", "-c", "print(1)"], "fixtures": [],
              "expect": {"exit_code": 0}} for i in range(1, len(criteria) + 1)]
    card = {"card_id": "close-card", "title": "收口卡", "criteria": criteria}
    contract = {"contract_id": "close-contract", "contract_type": "target", "operation_set": None,
                "environment": {"runner": "python",
                                "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR",
                                                "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
                                "dependency_files": [], "endpoints": {}},
                "assets": {}, "cases": cases}
    mapping = {"mapping_id": "close-mapping", "rows": [
        {"criterion_id": cid, "manual": False, "case_ids": [f"case-{i}"]}
        for i, (cid, _reqs) in enumerate(anchor_pairs, start=1)]}
    return card, contract, mapping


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
    with tempfile.TemporaryDirectory(prefix="aidev-t10-closeout-") as temporary:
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
        from aidev.errors import PlatformError
        from aidev.readmodel import list_requirements, parse_requirement_text, requirement_detail
        from aidev.service import init_task, validate_requirement_derive
        from aidev.web import eventcaption, pages

        write_requirement(repo, "req-close-full", REQ_FULL_MD)
        write_requirement(repo, "req-close-half", REQ_HALF_MD)
        git_commit_all(repo, "requirements")

        authn.create_user(USER, PASSWORD)
        from aidev.web.app import create_app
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
        sigt = authn.mint_sigt("task-00000000-0000-4000-8000-000000000000", USER, str(repo))

        # 设定：req-close-full 两条目各有一个 Done 承载任务（覆盖率 100%）
        task_a = init_task(str(repo), str(Path(temporary) / "ws-a"), "收口探针A",
                           "req-close-full", USER, USER)["task_id"]
        task_b = init_task(str(repo), str(Path(temporary) / "ws-b"), "收口探针B",
                           "req-close-full", USER, USER)["task_id"]
        patch_task_metadata(repo, task_a, req_items=["REQ-1"], state="Done")
        patch_task_metadata(repo, task_b, req_items=["REQ-2"], state="Done")
        task_c = init_task(str(repo), str(Path(temporary) / "ws-c"), "收口探针C",
                           "req-close-half", USER, USER)["task_id"]
        patch_task_metadata(repo, task_c, req_items=["REQ-1"], state="Done")
        git_commit_all(repo, "setup")

        path_full = repo / "requirements" / "req-close-full" / "requirement.md"
        events_path = repo / "events" / "events.jsonl"

        def read_events():
            if not events_path.is_file():
                return []
            return [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()
                    if line.strip()]

        def status_of(requirement_id):
            file_path = repo / "requirements" / requirement_id / "requirement.md"
            fields, _body = parse_requirement_text(file_path.read_text(encoding="utf-8"))
            return fields.get("status")

        # 形态一：覆盖率不足 → requirement.not_closable 且零副作用
        events_before = len(read_events())
        status, body = post_json(app, "/api/requirements/req-close-half/closeout", {}, cookie=cookie)
        if not (status == 400 and body.get("error", {}).get("code") == "requirement.not_closable"):
            failures.append(f"覆盖率不足收口应 400 requirement.not_closable，实际 {status} "
                            f"{body.get('error', {}).get('code') or body.get('raw', '')[:120]}")
        if not bool(status_of("req-close-half") == "confirmed"):
            failures.append(f"not_closable 形态改了状态: {status_of('req-close-half')}")
        if not bool(len(read_events()) == events_before):
            failures.append("not_closable 形态落了事件（应零副作用）")

        # 形态二：通道闸门——未登录 401 / PAT 403 / sigt 403
        status, body = post_json(app, "/api/requirements/req-close-full/closeout", {})
        if status != 401:
            failures.append(f"未登录 closeout 应 401，实际 {status}")
        status, body = post_json(app, "/api/requirements/req-close-full/closeout", {}, bearer=pat)
        if status != 403:
            failures.append(f"PAT closeout 应 403（scope 层或会话层拒绝），实际 {status} "
                            f"{body.get('error', {}).get('code')}")
        status, body = post_json(app, "/api/requirements/req-close-full/closeout", {},
                                 bearer=sigt, scheme="sigt")
        if not (status == 403 and body.get("error", {}).get("code") == "authz.session_required"):
            failures.append(f"sigt closeout 应 403 authz.session_required，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        # 形态三：本人会话成功收口
        status, body = post_json(app, "/api/requirements/req-close-full/closeout", {}, cookie=cookie)
        if not (status == 200 and body.get("ok")):
            failures.append(f"本人会话收口应 200，实际 {status} "
                            f"{body.get('error', {}).get('code') or body.get('raw', '')[:120]}")
        if not bool(status_of("req-close-full") == "closed"):
            failures.append(f"收口后 status 应 closed，实际 {status_of('req-close-full')}")
        closed_events = [e for e in read_events() if e.get("event_type") == "requirement.closed"
                         and str((e.get("payload") or {}).get("requirement_id")) == "req-close-full"]
        if not bool(len(closed_events) == 1):
            failures.append(f"requirement.closed 事件应恰好 1 个，实际 {len(closed_events)}")
        else:
            event = closed_events[0]
            payload = event.get("payload") or {}
            if not bool(sorted(payload.get("entries") or []) == ["REQ-1", "REQ-2"]):
                failures.append(f"closed 事件 payload.entries 错误: {payload}")
            if not bool(payload.get("confirmed_by") == USER):
                failures.append(f"closed 事件 payload.confirmed_by 应 {USER}，实际 {payload.get('confirmed_by')}")
            if not bool(event.get("actor") == USER and event.get("on_behalf_of") == USER):
                failures.append(f"closed 事件归因应 actor=on_behalf_of={USER}，实际 "
                                f"{event.get('actor')}/{event.get('on_behalf_of')}")

        # 形态四：重复收口 → requirement.invalid_state
        status, body = post_json(app, "/api/requirements/req-close-full/closeout", {}, cookie=cookie)
        if not (status == 400 and body.get("error", {}).get("code") == "requirement.invalid_state"):
            failures.append(f"重复收口应 400 requirement.invalid_state，实际 {status} "
                            f"{body.get('error', {}).get('code')}")

        # 形态五：closed 视同未确认——派生闸门 + freeze 追溯
        try:
            validate_requirement_derive(str(repo), "req-close-full")
            failures.append("closed 需求派生未被 requirement.not_confirmed 拒绝")
        except PlatformError as error:
            if error.code != "requirement.not_confirmed":
                failures.append(f"closed 派生拒绝码应 requirement.not_confirmed，实际 {error.code}")
        workspace = Path(temporary) / "ws-freeze"
        task_f = init_task(str(repo), str(workspace), "冻结探针", "req-close-full", USER, USER)["task_id"]
        card, contract, mapping = build_three_piece([("AC-01", ["REQ-1"])])
        freeze_paths = {}
        for name, document in (("acceptance-card.json", card), ("contract.json", contract), ("mapping.json", mapping)):
            freeze_path = Path(temporary) / f"{task_f}-{name}"
            freeze_path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
            freeze_paths[name] = freeze_path
        from aidev.specs import freeze_task
        try:
            freeze_task(str(repo), task_f, None, str(freeze_paths["acceptance-card.json"]),
                        str(freeze_paths["contract.json"]), str(freeze_paths["mapping.json"]), None, USER, USER)
            failures.append("closed 需求 freeze 追溯未拒绝（应 c6.traceability_mismatch）")
        except PlatformError as error:
            if error.code != "c6.traceability_mismatch":
                failures.append(f"closed 需求 freeze 拒绝码应 c6.traceability_mismatch，实际 {error.code}")

        # 形态六：closed 徽标渲染 + caption 人读句
        detail = requirement_detail(str(repo), "req-close-full")
        listed = [e for e in list_requirements(str(repo)) if e["requirement_id"] == "req-close-full"]
        if detail is None or not listed:
            failures.append("收口后 readmodel 读不到 req-close-full")
        else:
            html_detail = pages.render_requirement_detail(USER, detail)
            html_list = pages.render_requirements(USER, listed)
            if not bool(re.search(r'class="badge closed"', html_detail)):
                failures.append("详情页缺 closed 状态徽标（badge css 类 closed）")
            if not bool(re.search(r'class="badge closed"', html_list)):
                failures.append("需求列表页缺 closed 状态徽标（badge css 类 closed）")
        if closed_events:
            caption = eventcaption.describe_event(closed_events[0], None)
            if not (isinstance(caption, str) and caption.strip() and "requirement.closed" not in caption):
                failures.append(f"requirement.closed caption 退化: {caption!r}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
