"""case-evidence-download：证据下载端点（REQ-2 / AC-02）。

ASGI 直调端点（临时 git 仓 + 进程内临时 HOME，自建账号经 /api/login 发会话）。
fixture 仓内预置 post-REQ-1 形态：tasks/{id}/evidence/ 已落盘证据文件。断言——
  GET /api/tasks/{tid}/evidence/{name}：
    登录用户 Bearer 令牌 → 200，字节与仓内文件一致，Content-Type 非空；
    会话 cookie → 200；
    本任务 sigt → 200；
    他任务 sigt → 403（sigt 限定本任务）；
    未带凭据 → 401；
    清单外证据名 → 404；
    穿越（../、绝对路径形态）→ 4xx，且不读取仓外文件；
    第二个任务证据互不可见（任务 A 的清单不含任务 B 文件名语义由 404 兜底）。
被测能力尚未实现：端点 404 即红态交付。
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

USER = "t11dl-auditor"
PASSWORD = "pass-t11-download"
TASK = "task-t11-dl"
OTHER_TASK = "task-t11-dl-other"
EVIDENCE_NAME = "audit-trail.log"
EVIDENCE_BYTES = b"2026-11-12T11:00:00Z probe audit line\n"
OTHER_EVIDENCE = "other-task-secret.log"


def write_task(repo, task_id, state="Implemented"):
    directory = Path(repo) / "tasks" / task_id
    directory.mkdir(parents=True, exist_ok=True)
    metadata = {
        "task_id": task_id, "title": f"探针 {task_id}", "requirement": "evidence-store",
        "owner": "nfsnyy", "state": state, "spec_id": "spec-probe", "spec_pin": None,
        "lease": None, "created_at": "2026-11-12T00:00:00.000Z",
        "updated_at": "2026-11-12T00:00:00.000Z",
    }
    import json as _json
    body = f"# 探针 {task_id}\n"
    front = "---\n" + _json.dumps(metadata, ensure_ascii=False, indent=2) + "\n---\n"
    (directory / "task.md").write_text(front + body, encoding="utf-8", newline="\n")


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


async def asgi_request(app, method, path, headers=None, body=b""):
    raw = json.dumps(body).encode("utf-8") if isinstance(body, (dict, list)) else body
    scope = {
        "type": "http", "method": method, "path": path,
        "query_string": b"", "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in (headers or {}).items()
        ],
    }
    messages = []

    async def receive():
        return {"type": "http.request", "body": raw, "more_body": False}

    async def send(message):
        messages.append(message)

    await app(scope, receive, send)
    status = next(m["status"] for m in messages if m["type"] == "http.response.start")
    payload = b"".join(m.get("body", b"") for m in messages if m["type"] == "http.response.body")
    response_headers = next(m["headers"] for m in messages if m["type"] == "http.response.start")
    header_map = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in response_headers}
    return status, header_map, payload


def get(app, path, cookie=None, bearer=None):
    headers = {}
    if cookie:
        headers["Cookie"] = cookie
    if bearer:
        headers["Authorization"] = f"Bearer {bearer}"
    return asyncio.run(asgi_request(app, "GET", path, headers=headers))


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t11-dl-") as temporary:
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
        git(repo, "config", "user.name", "t11-probe")
        git(repo, "config", "user.email", "t11-probe@example.invalid")

        write_task(repo, TASK)
        write_task(repo, OTHER_TASK)
        (Path(repo) / "tasks" / TASK / "evidence").mkdir()
        (Path(repo) / "tasks" / TASK / "evidence" / EVIDENCE_NAME).write_bytes(EVIDENCE_BYTES)
        (Path(repo) / "tasks" / OTHER_TASK / "evidence").mkdir()
        (Path(repo) / "tasks" / OTHER_TASK / "evidence" / OTHER_EVIDENCE).write_bytes(b"secret\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "evidence fixture")

        from aidev.authn import create_user, mint_sigt
        from aidev.web.app import create_app

        create_user(USER, PASSWORD)
        app = create_app(default_repo=str(repo))
        status, _headers, payload = asyncio.run(asgi_request(
            app, "POST", "/api/login",
            headers={"Content-Type": "application/json"},
            body={"user": USER, "password": PASSWORD},
        ))
        if not bool(status == 200):
            failures.append(f"setup: /api/login 应 200，实际 {status}: {payload[:200]!r}")
            print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
            sys.exit(1)
        document = json.loads(payload.decode("utf-8"))
        token = (document.get("result") or {}).get("token") or ""
        cookie = f"signet_session={token}"
        sigt_own = mint_sigt(TASK, "agent-kimi", str(repo.resolve()))
        sigt_other = mint_sigt(OTHER_TASK, "agent-kimi", str(repo.resolve()))
        url = f"/api/tasks/{TASK}/evidence/{EVIDENCE_NAME}"

        status, headers, payload = get(app, url, bearer=token)
        if not bool(status == 200):
            failures.append(f"用户令牌下载应 200，实际 {status}")
        else:
            if not bool(payload == EVIDENCE_BYTES):
                failures.append(f"下载字节与仓内文件不一致（len={len(payload)} vs {len(EVIDENCE_BYTES)}）")
            if not bool(str(headers.get("content-type") or "").strip()):
                failures.append("响应缺 Content-Type（媒体类型处理未落地）")

        status, _headers, _payload = get(app, url, cookie=cookie)
        if not bool(status == 200):
            failures.append(f"会话 cookie 下载应 200，实际 {status}")

        status, _headers, _payload = get(app, url, bearer=sigt_own)
        if not bool(status == 200):
            failures.append(f"本任务 sigt 下载应 200，实际 {status}")

        status, _headers, _payload = get(app, url, bearer=sigt_other)
        if not bool(status == 403):
            failures.append(f"他任务 sigt 下载应 403，实际 {status}")

        status, _headers, _payload = get(app, url)
        if not bool(status == 401):
            failures.append(f"未带凭据下载应 401，实际 {status}")

        status, _headers, _payload = get(app, f"/api/tasks/{TASK}/evidence/not-in-manifest.log")
        if not bool(status == 404):
            failures.append(f"清单外证据名应 404，实际 {status}")

        status, _headers, _payload = get(app, f"/api/tasks/{TASK}/evidence/..%2F..%2Fevents%2Fevents.jsonl")
        if not bool(status in (400, 403, 404, 422)):
            failures.append(f"穿越下载（%2F 编码）应 4xx，实际 {status}")

        status, _headers, _payload = get(app, f"/api/tasks/{TASK}/evidence/../../events/events.jsonl")
        if not bool(status in (400, 403, 404, 422)):
            failures.append(f"穿越下载（原始 ../）应 4xx，实际 {status}")

        events_bytes = (repo / "events" / "events.jsonl")
        if not bool(events_bytes.exists()):
            (repo / "events").mkdir(exist_ok=True)
            events_bytes.write_text("", encoding="utf-8")
        before = events_bytes.read_bytes()
        get(app, f"/api/tasks/{TASK}/evidence/..%2F..%2Fevents%2Fevents.jsonl", bearer=token)
        if not bool(events_bytes.read_bytes() == before):
            failures.append("穿越尝试读取/改动了 events.jsonl（防护缺失）")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
