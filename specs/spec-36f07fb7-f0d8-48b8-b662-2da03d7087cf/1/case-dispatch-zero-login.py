"""AC-05：派活 sigt + 执行者凭票零登录接管（REQ-9 派活 / REQ-10 凭据模型）。

探针（operator 干净客户端派活，executor 干净客户端零登录接管）：
1. operator 本人交互会话权威 claim（body on_behalf_of=执行者标签）→ 200 携
   handoff_token；sigt 载荷 actor=签发人、task/repo 与任务/项目对账（claim 与
   铸票同一动作）。
2. sigt 经文件落盘交接（二进制、无尾换行）；执行者 handoff-inspect 本地核对
   actor/task/v 并回显"未验签"提示（REQ-2 客户端不做真实性裁决）。
3. 执行者 claim --handoff 零登录接管（无 login、无 client.json）：任务包落地
   工作区（task.md/AGENTS.md/contract 三件套/资产/.signet-token/hints.md）。
4. 接管后状态 In Progress，租约 claimed_by=签发人、obo=执行者落 claim 记录。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, chain_through_freeze, dispatch_sigt, fixture_fail, http_json,
    jout, setup_world,
)

OWNER = "owner-t25e"
OWNER_PASS = "owner-t25e-pass"
EXECUTOR = "exec-t25e"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case05-"))
    try:
        server, client, token, project_id, _repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            _ws, task_id = chain_through_freeze(scratch, client, token, project_id, OWNER)
            status, payload = http_json("POST", server.base_url + f"/api/tasks/{task_id}/claims",
                                        {"on_behalf_of": EXECUTOR}, bearer=token)
            checker.expect(bool(status == 200 and payload.get("ok")), "权威 claim 受理", actual=payload)
            result = (payload.get("result") or {})
            sigt = result.get("handoff_token") or ""
            checker.expect(bool(sigt), "响应携 handoff_token（claim 与铸票同一动作）")
            lease = result.get("lease") or {}
            checker.expect(lease.get("claimed_by") == OWNER, "租约 claimed_by=签发人", actual=lease)

            sigt_file = scratch / "handoff.sigt"
            sigt_file.write_bytes(sigt.encode("utf-8"))
            raw = sigt_file.read_bytes()
            checker.expect(not raw.endswith(b"\n") and not raw.endswith(b"\r"), "sigt 落盘无尾换行")

            code, out = executor.cli("agent", "handoff-inspect", sigt)
            checker.expect(code == 0 and f'"actor": "{OWNER}"' in out and f'"task": "{task_id}"' in out,
                           "handoff-inspect 核对 actor/task", actual=out[:200])
            inspect_result = jout(out).get("result") or {}
            checker.expect("未验签" in (inspect_result.get("note") or ""),
                           "inspect 回显客户端未验签（REQ-2）", actual=inspect_result.get("note"))

            checker.expect(not (executor.home / ".signet" / "client.json").exists(),
                           "执行者接管前无登录缓存（零登录前提）")
            ws_exec = scratch / "ws-exec"
            ws_exec.mkdir()
            code, out = executor.cli("agent", "claim", "--handoff", sigt, "--workspace", str(ws_exec))
            checker.expect(code == 0, f"凭票零登录 claim: {out[:200]}")
            for rel in ("task.md", "AGENTS.md", "contract/contract.json", ".signet-token", "hints.md"):
                checker.expect((ws_exec / rel).exists(), f"任务包落地: {rel}")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            task = (payload.get("result") or {}).get("task") or {}
            checker.expect(task.get("state") == "In Progress", "接管后 In Progress", actual=task.get("state"))
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-dispatch-zero-login")


if __name__ == "__main__":
    sys.exit(main())
