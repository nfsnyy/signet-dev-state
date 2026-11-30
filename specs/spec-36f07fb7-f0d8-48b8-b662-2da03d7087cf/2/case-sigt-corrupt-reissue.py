"""AC-11：SIGT 损坏拒识与按 claim 记录确定性重发（REQ-9 SIGT 损坏重发 / REQ-2/REQ-10）。

探针：
1. 派活 sigt 经文件交接后损坏（单字节翻转）：handoff-inspect 拒识（sigt.invalid），
   claim --handoff 本地预检拒绝；账本零副作用（事件数不变）。
2. operator sigt-reissue 仅按 task_id 由最近一次 claim 记录确定性重铸：响应回显
   actor=签发人/repo=项目，sigt 与原件逐字一致（T23 确定性不回退）。
3. 重发 sigt 交执行者后可正常凭票零登录接管（重发即恢复派活）。
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, chain_through_freeze, dispatch_sigt, event_rows, fixture_fail,
    jout, setup_world,
)

OWNER = "owner-t25k"
OWNER_PASS = "owner-t25k-pass"
EXECUTOR = "exec-t25k"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case11-"))
    try:
        server, client, token, project_id, _repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            _ws, task_id = chain_through_freeze(scratch, client, token, project_id, OWNER)
            sigt = dispatch_sigt(server.base_url, token, task_id, EXECUTOR)

            raw = bytearray(sigt.encode("utf-8"))
            raw[len(raw) // 2] ^= 0x01
            corrupt = bytes(raw).decode("utf-8", errors="replace")
            before = len(event_rows(server, project_id, task_id))

            code, out = executor.cli("agent", "handoff-inspect", corrupt)
            checker.expect(code != 0 or '"valid": false' in out, "损坏 sigt inspect 拒识",
                           actual=out[:160])
            ws_exec = scratch / "ws-exec"
            ws_exec.mkdir()
            code, out = executor.cli("agent", "claim", "--handoff", corrupt, "--workspace", str(ws_exec))
            checker.expect(code != 0, "损坏 sigt claim 被拒", actual=out[:160])
            checker.expect(len(event_rows(server, project_id, task_id)) == before, "损坏拒收零副作用")

            code, out = client.cli("operator", "sigt-reissue", "--task-id", task_id, "--repo", project_id)
            checker.expect(code == 0, f"sigt-reissue: {out[:180]}")
            result = jout(out).get("result") or {}
            checker.expect(result.get("actor") == OWNER, "重发回显 actor=签发人", actual=result)
            checker.expect(result.get("repo") == project_id, "重发回显 repo=项目", actual=result)
            reissued = result.get("sigt") or ""
            checker.expect(reissued == sigt, "重发 sigt 与原件逐字一致（claim 记录派生）")

            code, out = executor.cli("agent", "claim", "--handoff", reissued, "--workspace", str(ws_exec))
            checker.expect(code == 0, f"重发 sigt 凭票接管恢复: {out[:180]}")
            checker.expect((ws_exec / ".signet-token").is_file(), "接管后 .signet-token 落盘")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-sigt-corrupt-reissue")


if __name__ == "__main__":
    sys.exit(main())
