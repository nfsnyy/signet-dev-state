"""case-skill-onboard：接入指南页面与分发渠道红线（REQ-3/AC-03 + REQ-1、REQ-6/AC-10，规格目标红）。

in-proc ASGI（create_app 于临时状态仓夹具 + 临时平台仓夹具 + 临时 HOME）。
argv 分部（fixtures 共享本文件）：
  guide（AC-03）：GET /guide 匿名 200；T8 骨架断言（class=\"topbar\"、<h1>、
    class=\"muted\"、无 <script>）；内容锚点逐字断言（\"/api/skill\"、\"kimi-code\"、
    \".kimi-code/skills\"、\"获取 skill\"、\"登录并开启 session\"、\"凭任务令牌\"）；
    /login 页面含 /guide 链接；带会话 cookie 的 GET / 顶栏含 /guide 链接；
  channel（AC-10）：/guide 页面与 /api/skill 分发全文不得含 \"git clone\" 指引。
现行平台无 /guide 路由、/login 与导航无入口：本案起草期红。
"""
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

SKILL_REL = Path("skills") / "aidev-agent" / "SKILL.md"


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


async def asgi_request(app, method, path, headers=None):
    captured = {"status": None, "headers": {}, "body": b""}
    merged = {"Accept": "text/html"}
    merged.update(headers or {})

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        if message["type"] == "http.response.start":
            captured["status"] = message["status"]
            captured["headers"] = {
                key.decode("latin-1").lower(): value.decode("latin-1")
                for key, value in message.get("headers", [])
            }
        elif message["type"] == "http.response.body":
            captured["body"] += message.get("body", b"")

    scope = {
        "type": "http", "http_version": "1.1", "method": method, "scheme": "http",
        "path": path, "raw_path": path.encode("utf-8"), "query_string": b"",
        "root_path": "", "headers": [
            (key.lower().encode("latin-1"), value.encode("latin-1"))
            for key, value in merged.items()],
        "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80),
    }
    await app(scope, receive, send)
    return captured["status"], captured["headers"], captured["body"]


def probe(app, method, path, headers=None):
    return asyncio.run(asgi_request(app, method, path, headers))


def assert_guide_shape(body, failures, label):
    text = body.decode("utf-8", errors="replace")
    if not bool('class="topbar"' in text):
        failures.append(f"{label}：顶栏 class=\"topbar\" 缺失（T8 骨架）")
    if not bool("<h1" in text):
        failures.append(f"{label}：页面 h1 缺失")
    if not bool('class="muted"' in text):
        failures.append(f"{label}：muted 元信息行缺失（T8 骨架）")
    if not bool("<script" not in text.lower()):
        failures.append(f"{label}：页面含 <script>（v1 无 JS 红线）")
    return text


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "guide", "channel"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-onboard-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary

        platform_root = Path(temporary) / "platform"
        (platform_root / SKILL_REL.parent).mkdir(parents=True)
        shutil.copyfile(Path(PLATFORM) / SKILL_REL, platform_root / SKILL_REL)
        shutil.copytree(Path(PLATFORM) / "doc", platform_root / "doc")
        os.environ["SIGNET_PLATFORM_REPO"] = str(platform_root)

        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        git(repo, "config", "user.name", "t15-probe")
        git(repo, "config", "user.email", "t15-probe@example.invalid")
        (repo / "hints.md").write_text("t15 onboard probe\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "fixture")

        from aidev import authn
        from aidev.web.app import create_app
        app = create_app(str(repo))

        status, _headers, body = probe(app, "GET", "/guide")
        guide_text = ""
        if not bool(status == 200):
            failures.append(f"GET /guide 匿名应 200，实际 {status}")
        else:
            guide_text = assert_guide_shape(body, failures, "/guide")

        if part in ("all", "guide"):
            for anchor in ("/api/skill", "kimi-code", ".kimi-code/skills",
                           "获取 skill", "登录并开启 session", "凭任务令牌"):
                if not bool(anchor in guide_text):
                    failures.append(f"/guide 应含内容锚点 {anchor!r}")
            status, _headers, body = probe(app, "GET", "/login")
            if not bool(status == 200):
                failures.append(f"GET /login 应 200，实际 {status}")
            elif not bool("/guide" in body.decode("utf-8", errors="replace")):
                failures.append("登录页应含「接入指南」入口链接（/guide）")
            session = authn.create_session("t15-probe")
            status, _headers, body = probe(app, "GET", "/", {"Cookie": "signet_session=" + session})
            if not bool(status == 200):
                failures.append(f"带会话 GET / 应 200，实际 {status}")
            elif not bool("/guide" in body.decode("utf-8", errors="replace")):
                failures.append("登录后顶栏导航应含「接入指南」入口链接（/guide）")

        if part in ("all", "channel"):
            if guide_text and not bool("git clone" not in guide_text):
                failures.append("/guide 不得含 git clone 指引（AC-10 渠道红线）")
            status, _headers, body = probe(app, "GET", "/api/skill")
            if not bool(status == 200):
                failures.append(f"GET /api/skill 匿名应 200，实际 {status}")
            elif not bool("git clone" not in body.decode("utf-8", errors="replace")):
                failures.append("/api/skill 分发全文不得含 git clone 指引（AC-10 渠道红线）")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
