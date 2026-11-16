"""case-skill-norms：规范读端点名册与 skill 章节锚点（REQ-6/AC-07 + REQ-5/AC-06，规格目标红）。

in-proc 直调 read_norm + in-proc ASGI（临时平台仓夹具=doc/ 副本 + 临时状态仓
夹具 + 临时 HOME）。argv 分部（fixtures 共享本文件）：
  norms（AC-07）：v1 名册（三件套编写规范.md、页面呈现规范.md、operator手册.md
    及 prototype/ 下全部 .html）逐项 read_norm 内容==文件原文字节；匿名 GET
    /api/norms/{name} 200、响应体=文件原文字节且 X-Signet-Norm 头格式
    {name} v{version}@{commit}；负例：未知名 → norm.not_found（HTTP 404，
    error.code 锚定），.. 穿越 / 白名单外 / 绝对路径 → norm_invalid（HTTP 400）；
  anchors（AC-06）：分发 skill 全文含「动词表」「工作区纪律」「收尾协议」逐字
    锚点（REQ-5）；GET /api/skill 匿名 200、GET /api/norms/三件套编写规范.md
    匿名 200（端点存在性入回归）。
现行平台无 read_norm、无 /api/norms、skill 无三锚点：本案起草期红。
"""
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

DOC_NAMES = ["三件套编写规范.md", "页面呈现规范.md", "operator手册.md"]
SKILL_REL = Path("skills") / "aidev-agent" / "SKILL.md"
NORM_HEADER_RE = re.compile(r"^[^ ]+ v[^ @]+@[0-9a-f]{7,40}$")


def git(repo, *arguments, check=True):
    return subprocess.run(["git", "-C", str(repo), *arguments],
                          capture_output=True, text=True, check=check)


async def asgi_request(app, method, path, headers=None):
    captured = {"status": None, "headers": {}, "body": b""}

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
            for key, value in (headers or {}).items()],
        "client": ("127.0.0.1", 0), "server": ("127.0.0.1", 80),
    }
    await app(scope, receive, send)
    return captured["status"], captured["headers"], captured["body"]


def probe(app, method, path, headers=None):
    return asyncio.run(asgi_request(app, method, path, headers))


def expect_platform_error(label, failures, func, wanted_code):
    from aidev.errors import PlatformError
    try:
        func()
    except PlatformError as error:
        if not bool(error.code == wanted_code):
            failures.append(f"{label}：应 {wanted_code}，实际 {error.code}")
    except Exception as error:  # noqa: BLE001
        failures.append(f"{label}：应 PlatformError({wanted_code})，实际 {type(error).__name__}: {error}")
    else:
        failures.append(f"{label}：应 PlatformError({wanted_code})，实际未抛")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part not in ("all", "norms", "anchors"):
        print(json.dumps({"ok": False, "failures": [f"未知分部: {part}"]}, ensure_ascii=False))
        sys.exit(1)
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t15-norms-") as temporary:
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
        (repo / "hints.md").write_text("t15 norms probe\n", encoding="utf-8", newline="\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "fixture")

        from aidev.web.app import create_app
        app = create_app(str(repo))

        if part in ("all", "norms"):
            try:
                from aidev.distribution import read_norm
            except ImportError as error:
                failures.append("缺 aidev.distribution 模块（read_norm 未落地）: " + str(error))
                read_norm = None
            prototype_names = sorted(
                path.name for path in (Path(PLATFORM) / "doc" / "prototype").glob("*.html"))
            whitelist = list(DOC_NAMES) + ["prototype/" + name for name in prototype_names]
            if read_norm is not None:
                for name in whitelist:
                    raw_bytes = (platform_root / "doc" / name).read_bytes()
                    label = f"read_norm({name})"
                    try:
                        document = read_norm(str(platform_root), name)
                    except Exception as error:  # noqa: BLE001
                        failures.append(f"{label} 抛 {type(error).__name__}: {error}")
                        continue
                    content = document.get("content")
                    if hasattr(content, "encode"):
                        same = content.encode("utf-8") == raw_bytes
                    else:
                        same = content == raw_bytes
                    if not bool(same):
                        failures.append(f"{label} 内容应与文件原文字节一致")
                    status, headers, body = probe(app, "GET", "/api/norms/" + name)
                    if not bool(status == 200):
                        failures.append(f"GET /api/norms/{name} 匿名应 200，实际 {status}")
                    else:
                        if not bool(body == raw_bytes):
                            failures.append(f"GET /api/norms/{name} 响应体应=文件原文字节")
                        header = headers.get("x-signet-norm")
                        if not bool(isinstance(header, str) and NORM_HEADER_RE.match(header)):
                            failures.append(f"GET /api/norms/{name} 应携 X-Signet-Norm 标识头，实际 {header!r}")

                expect_platform_error(
                    "未知名 不存在.md", failures,
                    lambda: read_norm(str(platform_root), "不存在.md"), "norm.not_found")
                expect_platform_error(
                    ".. 穿越", failures,
                    lambda: read_norm(str(platform_root), "../skills/aidev-agent/SKILL.md"), "norm.invalid")
                expect_platform_error(
                    "白名单外 doc 外路径", failures,
                    lambda: read_norm(str(platform_root), "../requirements/x/requirement.md"), "norm.invalid")
                expect_platform_error(
                    "绝对路径", failures,
                    lambda: read_norm(str(platform_root), "/etc/passwd"), "norm.invalid")

                status, _h, body = probe(app, "GET", "/api/norms/不存在.md")
                if not bool(status == 404):
                    failures.append(f"未知名 HTTP 应 404，实际 {status}")
                else:
                    document = json.loads(body.decode("utf-8"))
                    if not bool((document.get("error") or {}).get("code") == "norm.not_found"):
                        failures.append(f"未知名应 norm.not_found，实际 {document}")
                status, _h, _b = probe(app, "GET", "/api/norms/../skills/aidev-agent/SKILL.md")
                if not bool(status == 400):
                    failures.append(f"穿越请求 HTTP 应 400，实际 {status}")

        if part in ("all", "anchors"):
            try:
                from aidev.distribution import read_skill
            except ImportError as error:
                failures.append("缺 aidev.distribution 模块（read_skill 未落地）: " + str(error))
                read_skill = None
            if read_skill is not None:
                try:
                    document = read_skill(str(platform_root))
                except Exception as error:  # noqa: BLE001
                    failures.append(f"read_skill 抛 {type(error).__name__}: {error}")
                else:
                    content = document["content"]
                    for anchor in ("动词表", "工作区纪律", "收尾协议"):
                        if not bool(anchor in content):
                            failures.append(f"分发 skill 全文应含章节锚点 {anchor!r}（REQ-5）")
            status, _h, _b = probe(app, "GET", "/api/skill")
            if not bool(status == 200):
                failures.append(f"GET /api/skill 匿名应 200（REQ-5 端点存在性），实际 {status}")
            status, _h, _b = probe(app, "GET", "/api/norms/三件套编写规范.md")
            if not bool(status == 200):
                failures.append(f"GET /api/norms/三件套编写规范.md 匿名应 200（REQ-5），实际 {status}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
