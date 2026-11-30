"""AC-10：账号维护远程通道（REQ-5 账号创建/停用/口令重置 / REQ-9 账号维护）。

探针（operator 干净客户端经下载薄客户端 user-* 动词，授权远程通道）：
1. user-create 建号 → 新账号可登录。
2. user-disable 停用 → 停用即不可登录。
3. user-reset-password 重置 → 新口令可登录（重置解除停用语义）。
4. user-list 可见账号；动作落服务端 service-audit.jsonl（actor=操作者、source=api）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, fixture_fail, http_json, setup_world,
)

OWNER = "owner-t25j"
OWNER_PASS = "owner-t25j-pass"
TARGET = "acc-t25j"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case10-"))
    try:
        server, client, token, _pid, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=False)
        try:
            code, out = client.cli("operator", "user-create", "--user", TARGET, "--password", "pass-1")
            checker.expect(code == 0, f"user-create: {out[:120]}")
            status, payload = http_json("POST", server.base_url + "/api/login",
                                        {"user": TARGET, "password": "pass-1"})
            checker.expect(status == 200, "新账号可登录")

            code, out = client.cli("operator", "user-disable", "--user", TARGET)
            checker.expect(code == 0, f"user-disable: {out[:120]}")
            status, payload = http_json("POST", server.base_url + "/api/login",
                                        {"user": TARGET, "password": "pass-1"})
            checker.expect(status != 200, "停用后登录被拒", actual=status)

            code, out = client.cli("operator", "user-reset-password", "--user", TARGET, "--password", "pass-2")
            checker.expect(code == 0, f"user-reset-password: {out[:120]}")
            status, payload = http_json("POST", server.base_url + "/api/login",
                                        {"user": TARGET, "password": "pass-2"})
            checker.expect(status == 200, "重置口令后新口令可登录")

            code, out = client.cli("operator", "user-list")
            checker.expect(code == 0 and TARGET in out, "user-list 可见账号")

            audit = server.home / ".signet" / "service-audit.jsonl"
            rows = [json.loads(line) for line in audit.read_text(encoding="utf-8").splitlines()
                    if line.strip()]
            actions = [(row.get("action"), row.get("actor"), row.get("source"), row.get("user"))
                       for row in rows if row.get("user") == TARGET]
            checker.expect(bool(actions), "审计动作在场", actual=actions)
            checker.expect(all(actor == OWNER and source == "api" for _a, actor, source, _u in actions),
                           "审计归因=操作者且 source=api", actual=actions)
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-accounts-maintenance")


if __name__ == "__main__":
    sys.exit(main())
