"""AC-09：REQ-8 可移植性约束固化（下载内容静态扫描 + 凭据卫生动态核对）。

探针：
1. 匿名下载的 skill/指南/CLI 包内容静态扫描：示例不得写死 localhost、
   Windows 盘符路径（C:\ 形态）、Git Bash 专属命令形态（taskkill //PID 等）。
2. 干净客户端走一段登录旅程，落全部 CLI 输出与证据文件：其中不得出现
   会话令牌/sigt/PAT 形态的秘密串（凭据不进日志证据，REQ-8）。
3. 服务端审计日志（service-audit.jsonl）不得含任何签发过的令牌明文。
"""
import base64
import json
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, fixture_fail, http_bytes, http_json, setup_world,
)

OWNER = "owner-t25i"
OWNER_PASS = "owner-t25i-pass"

WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:[\\\\/](?=[A-Za-z0-9_.-])")
GITBASH_RE = re.compile(r"/c/Users|taskkill //")
LOCALHOST_RE = re.compile(r"localhost")
TOKENISH_RE = re.compile(r"sigt-[A-Za-z0-9_\-.]{20,}|pat-[A-Za-z0-9]{16,}")


def scan_text(checker, label, text):
    for name, pattern in (("Windows 盘符路径", WINDOWS_PATH_RE),
                          ("Git Bash 专属形态", GITBASH_RE),
                          ("localhost 写死", LOCALHOST_RE)):
        hits = [line.strip()[:120] for line in text.splitlines() if pattern.search(line)]
        checker.expect(not hits, f"{label}: 无{name}", actual=hits[:3])


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case09-"))
    try:
        server, client, token, project_id, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=False)
        try:
            _, skill = http_bytes(server.base_url + "/api/skill")
            _, guide = http_bytes(server.base_url + "/guide")
            _, package = http_bytes(server.base_url + "/api/client/download")
            import io
            import zipfile
            scan_text(checker, "skill", skill.decode("utf-8", errors="replace"))
            scan_text(checker, "guide", guide.decode("utf-8", errors="replace"))
            with zipfile.ZipFile(io.BytesIO(package)) as archive:
                for name in archive.namelist():
                    if name.endswith(".py"):
                        scan_text(checker, f"zip:{name}",
                                  archive.read(name).decode("utf-8", errors="replace"))

            outputs = []
            code, out = client.cli("operator", "login", "--user", OWNER, "--password", OWNER_PASS)
            checker.expect(code == 0, "登录旅程（供凭据卫生核对）")
            outputs.append(out)
            code, out = client.cli("operator", "user-list")
            outputs.append(out)
            joined = "\n".join(outputs)
            secret_hits = [line.strip()[:120] for line in joined.splitlines()
                           if TOKENISH_RE.search(line)]
            checker.expect(not secret_hits, "客户端输出无令牌形态秘密", actual=secret_hits[:3])
            checker.expect(token not in joined, "会话令牌不进客户端输出")

            audit = server.home / ".signet" / "service-audit.jsonl"
            checker.expect(audit.is_file(), "服务端审计日志在场")
            if audit.is_file():
                text = audit.read_text(encoding="utf-8", errors="replace")
                checker.expect(token not in text and "sigt-" not in text,
                               "审计日志无令牌明文")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-portability-hygiene")


if __name__ == "__main__":
    sys.exit(main())
