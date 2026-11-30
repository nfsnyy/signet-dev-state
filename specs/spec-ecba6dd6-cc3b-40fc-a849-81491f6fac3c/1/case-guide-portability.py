"""AC-01：/guide 接入指南可移植性静态断言（REQ-8 字面，T25 AC-09 前置修复）。

探针：
1. 净室自建被测实例（绑定可弃置克隆、8124+ 端口段），匿名 GET /guide。
2. 静态扫描指南 HTML（口径与 T25 冻结案 case-portability-hygiene 完全一致）：
   零 Windows 盘符路径（C:\\ 形态）、零 localhost 写死、零 Git Bash 专属形态
   （/c/Users、taskkill //）。
3. 正向锚定：skill 放置示例段保留且为 OS 中性形态——相对示例
   .kimi-code/skills/aidev-agent 在场、示例行不含盘符字面（防"删示例凑绿"）。
"""
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t29_common import (  # noqa: E402
    Checker, CleanServer, fixture_fail, http_bytes,
)

WINDOWS_PATH_RE = re.compile(r"[A-Za-z]:[\\\\/](?=[A-Za-z0-9_.-])")
GITBASH_RE = re.compile(r"/c/Users|taskkill //")
LOCALHOST_RE = re.compile(r"localhost")
EXAMPLE_ANCHOR_RE = re.compile(r"\.kimi-code/skills/aidev-agent")


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t29-case01-"))
    try:
        server = CleanServer(scratch / "server")
        server.prepare_binding()
        server.start()
        try:
            status, guide = http_bytes(server.base_url + "/guide")
            checker.expect(bool(status == 200), "/guide 匿名可达（200）", actual=status)
            text = guide.decode("utf-8", errors="replace")
            for name, pattern in (("Windows 盘符路径", WINDOWS_PATH_RE),
                                  ("Git Bash 专属形态", GITBASH_RE),
                                  ("localhost 写死", LOCALHOST_RE)):
                hits = [line.strip()[:120] for line in text.splitlines() if pattern.search(line)]
                checker.expect(not hits, f"guide: 无{name}", actual=hits[:3])
            anchor_lines = [line.strip()[:160] for line in text.splitlines()
                            if EXAMPLE_ANCHOR_RE.search(line)]
            checker.expect(bool(anchor_lines),
                           "guide: skill 放置示例段在场（.kimi-code/skills/aidev-agent 相对示例）")
            drive_in_example = [line for line in anchor_lines if WINDOWS_PATH_RE.search(line)]
            checker.expect(not drive_in_example,
                           "guide: 示例行为 OS 中性形态（无盘符字面）",
                           actual=drive_in_example[:3])
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-guide-portability")


if __name__ == "__main__":
    sys.exit(main())
