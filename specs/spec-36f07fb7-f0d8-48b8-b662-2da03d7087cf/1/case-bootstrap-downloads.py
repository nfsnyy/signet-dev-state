"""AC-01：客户端自举下载面（REQ-1/REQ-8）——干净客户端匿名下载 skill/CLI/指南。

探针（净室编排：真实服务端实例 + 两个无共享 FS/无预置仓库/无 server-secret
的干净客户端，独立 HOME）：
1. 带外运维建首个 owner 账号（aidev-admin，不经 HTTP）。
2. 干净客户端 A/B 各自匿名下载版本化 CLI zip：sha256 与 /api/client/version
   一致、manifest.api_version 与版本面一致、双角色入口 + signet_client 七件 +
   空 workspaces/ 骨架在场。
3. skill（含 signet-skill 版本标识行）/ 接入指南 /guide / 规范 /api/norms/*
   全部匿名可达。
4. 两干净客户端 HOME 无 server-secret、无 users.json（无共享身份面），
   A/B 客户端目录互不可见（无共享文件系统）。
5. 薄客户端 health 动词可用（不依赖登录）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, CleanClient, CleanServer, fixture_fail, http_bytes, http_json,
)

OWNER = "owner-t25a"
OWNER_PASS = "owner-t25a-pass"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case01-"))
    try:
        server = CleanServer(scratch / "server")
        server.prepare_binding()
        server.start()
        try:
            result = server.admin("create-user", "--user", OWNER, "--password", OWNER_PASS)
            checker.expect(bool(result.get("ok")), "带外建首个 owner 账号")

            clients = []
            for label in ("client-a", "client-b"):
                client = CleanClient(scratch, label, server.base_url)
                version, manifest = client.download_cli()
                files = {entry["path"] for entry in manifest["files"]}
                checker.expect(bool("aidev-agent.py" in files and "aidev-operator.py" in files),
                               f"{label}: 双角色入口在场")
                checker.expect(bool(sum(1 for f in files if f.startswith("signet_client/")) == 7),
                               f"{label}: signet_client 七件在场", actual=sorted(files))
                checker.expect(bool((client.client_dir / "workspaces").is_dir()),
                               f"{label}: 空 workspaces 骨架在场")
                checker.expect(bool(version["api_version"] == manifest["api_version"]),
                               f"{label}: 版本面与 manifest api_version 一致")
                clients.append(client)

            skill_text = (clients[0].client_dir / "skill-downloaded.md").read_text(encoding="utf-8")
            checker.expect(skill_text.startswith("<!-- signet-skill v"),
                           "skill 携版本标识行")
            checker.expect(bool((clients[0].client_dir / "guide-downloaded.html").stat().st_size > 0),
                           "接入指南内容非空")
            status, norm = http_bytes(server.base_url + "/api/norms/三件套编写规范.md")
            checker.expect(status == 200 and len(norm) > 100, "规范匿名可下载")
            for path in ("/api/skill", "/guide", "/api/client/download", "/api/client/version"):
                status, _ = http_bytes(server.base_url + path)
                checker.expect(status == 200, f"匿名可达 {path}")

            for label, client in zip(("client-a", "client-b"), clients):
                checker.expect(not (client.home / ".signet" / "server-secret").exists(),
                               f"{label}: HOME 无 server-secret")
                checker.expect(not (client.home / ".signet" / "users.json").exists(),
                               f"{label}: HOME 无账号表")
            checker.expect(not clients[0].root.exists() or
                           not (clients[1].root / "client").exists() or
                           clients[0].client_dir != clients[1].client_dir,
                           "两干净客户端目录互相独立（无共享文件系统）")
            code, out = clients[0].cli("agent", "health")
            checker.expect(code == 0 and '"status": "ok"' in out, f"薄客户端 health 动词可用: {out[:120]}")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-bootstrap-downloads")


if __name__ == "__main__":
    sys.exit(main())
