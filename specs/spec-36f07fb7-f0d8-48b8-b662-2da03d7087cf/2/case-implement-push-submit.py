"""AC-06：实现推送 + 五段提交（REQ-9 实现推送 / REQ-4 代码对账 / REQ-10 sigt 直通道）。

探针（执行者凭票工作；本机 git 经 file:// 直连项目代码仓——用户自备项目仓
clone/push 能力属 REQ 边界）：
1. 执行者克隆代码仓、种 main 初始提交、切 task/<task_id> 分支、提交实现
   （hello.txt）、推送远端。
2. submit 经 .signet-token 自动附带 sigt（无 --handoff/--actor）：五段报告
   + 证据 + code 段（恰三键 code_repo_id/branch/commit_hash）。
3. 服务端对账远端分支/commit（submit.commit_not_on_branch 守护）→ Implemented；
   task.submitted 事件 report.code 与 frontmatter code_submission 钉扎一致。
4. operator sync 受理提案链。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    Checker, chain_through_freeze, dispatch_sigt, fixture_fail, git, git_global,
    http_json, jout, setup_world,
)

OWNER = "owner-t25f"
OWNER_PASS = "owner-t25f-pass"
EXECUTOR = "exec-t25f"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case06-"))
    try:
        server, client, token, project_id, repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            _ws, task_id = chain_through_freeze(scratch, client, token, project_id, OWNER)
            sigt = dispatch_sigt(server.base_url, token, task_id, EXECUTOR)
            ws_exec = scratch / "ws-exec"
            ws_exec.mkdir()
            code, out = executor.cli("agent", "claim", "--handoff", sigt, "--workspace", str(ws_exec))
            checker.expect(code == 0, f"凭票接管: {out[:150]}")

            checkout = scratch / "code"
            git_global("clone", str(repos.code), str(checkout))
            git(checkout, "config", "user.name", "t25-exec")
            git(checkout, "config", "user.email", "t25-exec@example.invalid")
            (checkout / "README.md").write_text("# code\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "seed main")
            git(checkout, "push", "-u", "origin", "main")
            git(checkout, "checkout", "-b", f"task/{task_id}")
            (checkout / "hello.txt").write_text("hello cleanroom\n", encoding="utf-8")
            git(checkout, "add", "-A")
            git(checkout, "commit", "-m", "implement hello")
            git(checkout, "push", "-u", "origin", f"task/{task_id}")
            commit = git(checkout, "rev-parse", "HEAD").stdout.strip()

            report = {
                "implemented": "实现 hello.txt 并推送任务分支。",
                "executed": [{"command": ["git", "push"], "output": f"task/{task_id} -> origin"}],
                "not_executed": [],
                "deviations": [],
                "collaboration_requests": [],
                "code": {"code_repo_id": project_id, "branch": f"task/{task_id}",
                         "commit_hash": commit},
            }
            report_file = ws_exec / "report.json"
            report_file.write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            evidence_file = ws_exec / "evidence.txt"
            evidence_file.write_text("hello.txt 内容核对证据\n", encoding="utf-8")
            code, out = executor.cli("agent", "submit", "--workspace", str(ws_exec),
                                     "--report", str(report_file), "--evidence", str(evidence_file))
            checker.expect(code == 0, f"sigt 直通道 submit: {out[:200]}")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            task = (payload.get("result") or {}).get("task") or {}
            pinned = task.get("code_submission") or {}
            checker.expect(task.get("state") == "Implemented", "submit 后 Implemented")
            checker.expect(pinned.get("commit_hash") == commit and pinned.get("branch") == f"task/{task_id}",
                           "code_submission 钉扎=远端精确 commit", actual=pinned)

            code, out = client.cli("operator", "sync", "--repo", project_id,
                                   "--workspace", str(scratch / "ws-op"), "--actor", OWNER)
            checker.expect(code == 0, f"operator sync 受理: {out[:150]}")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-implement-push-submit")


if __name__ == "__main__":
    sys.exit(main())
