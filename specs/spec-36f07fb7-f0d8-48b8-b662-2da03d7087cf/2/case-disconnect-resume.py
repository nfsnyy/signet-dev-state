"""AC-13：断线续作（REQ-3 跨 session 持久化 / REQ-9 断线续作）。

探针（执行者凭票接管后 session 中断、无提交；随后续作）：
1. 执行者凭票 claim，工作区产生中间产物（draft-work.txt）模拟已实现未交。
2. "断线"：进程/session 结束，服务端无提交；租约仍在（24h）。
3. 续作：同一执行者凭同一 sigt 重 claim --handoff → 幂等接管 + 租约续期
   （lease.renewed 事件、expires_at 顺延），非二次 task.claimed。
4. 工作区跨 session 增量复用：中间产物与 .signet-token 均在场。
5. 续作链路通畅：status 读面可用，提交（submit）可完成到 Implemented。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, chain_through_freeze, dispatch_sigt, event_rows, fixture_fail,
    git, git_global, http_json, jout, setup_world,
)

OWNER = "owner-t25m"
OWNER_PASS = "owner-t25m-pass"
EXECUTOR = "exec-t25m"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case13-"))
    try:
        server, client, token, project_id, repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            _ws, task_id = chain_through_freeze(scratch, client, token, project_id, OWNER)
            sigt = dispatch_sigt(server.base_url, token, task_id, EXECUTOR)
            ws_exec = scratch / "ws-exec"
            ws_exec.mkdir()
            code, out = executor.cli("agent", "claim", "--handoff", sigt, "--workspace", str(ws_exec))
            checker.expect(code == 0, "首次凭票接管")
            marker = ws_exec / "draft-work.txt"
            marker.write_text("session1 中间产物\n", encoding="utf-8")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            first_expiry = ((payload.get("result") or {}).get("task") or {}).get("lease", {}).get("expires_at")
            checker.expect(bool(first_expiry), "租约在场", actual=first_expiry)

            code, out = executor.cli("agent", "claim", "--handoff", sigt, "--workspace", str(ws_exec))
            checker.expect(code == 0, f"断线后同 sigt 重 claim（幂等续作）: {out[:160]}")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            lease = ((payload.get("result") or {}).get("task") or {}).get("lease") or {}
            checker.expect(bool(lease.get("expires_at") and lease["expires_at"] > first_expiry),
                           "租约续期（expires_at 顺延）", actual=lease)
            events = event_rows(server, project_id, task_id)
            checker.expect(bool(any(e.get("event_type") == "lease.renewed" for e in events)),
                           "lease.renewed 事件落账（非二次 claimed）")
            checker.expect(marker.is_file() and "session1" in marker.read_text(encoding="utf-8"),
                           "工作区跨 session 增量复用（中间产物在场）")
            checker.expect((ws_exec / ".signet-token").is_file(), ".signet-token 在场")

            code, out = executor.cli("agent", "status", "--workspace", str(ws_exec))
            checker.expect(code == 0, "续作后 status 读面可用")

            checkout = scratch / "code"
            git_global("clone", str(repos.code), str(checkout))
            git(checkout, "config", "user.name", "t25-exec")
            git(checkout, "config", "user.email", "t25-exec@example.invalid")
            (checkout / "README.md").write_text("# code\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "seed main")
            git(checkout, "push", "-u", "origin", "main")
            git(checkout, "checkout", "-b", f"task/{task_id}")
            (checkout / "hello.txt").write_text("hello after resume\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "implement after resume")
            git(checkout, "push", "-u", "origin", f"task/{task_id}")
            commit = git(checkout, "rev-parse", "HEAD").stdout.strip()
            report = {"implemented": "断线续作后完成实现。", "executed": [{"command": ["git", "push"], "output": "ok"}],
                      "not_executed": [], "deviations": [], "collaboration_requests": [],
                      "code": {"code_repo_id": project_id, "branch": f"task/{task_id}", "commit_hash": commit}}
            (ws_exec / "report.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            (ws_exec / "evidence.txt").write_text("续作后提交证据\n", encoding="utf-8")
            code, out = executor.cli("agent", "submit", "--workspace", str(ws_exec),
                                     "--report", str(ws_exec / "report.json"),
                                     "--evidence", str(ws_exec / "evidence.txt"))
            checker.expect(code == 0, f"续作后 submit 通畅: {out[:180]}")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-disconnect-resume")


if __name__ == "__main__":
    sys.exit(main())
