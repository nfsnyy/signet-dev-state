"""AC-08：服务端 close 入库（REQ-9 服务端 close 入库 / REQ-7 服务端 ship）。

探针（链式前缀到 Verified；close --ship 由服务端完成代码入库）：
1. close --decision accept --ship → 服务端 clone fetch、task 分支 merge 入 main、
   推送项目代码仓；账本同落 task.closed/task.shipped（via=server-push）。
2. 任务终态 Done；operator 工作区无本机 git 副作用（close --ship 不走本机 ship）。
3. 项目代码仓 main 含 merge commit 与实现内容（external clone 对账）。
4. 幂等：重复 close --ship 返回 idempotent=true 且远端不前进。
"""
import hashlib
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

OWNER = "owner-t25h"
OWNER_PASS = "owner-t25h-pass"
OWNER_B = "owner-t25h2"
OWNER_C = "owner-t25h3"
EXECUTOR = "exec-t25h"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case08-"))
    try:
        server, client, token, project_id, repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            for extra in (OWNER_B, OWNER_C):
                code, _out = client.cli("operator", "user-create", "--user", extra,
                                        "--password", OWNER_PASS + extra[-1])
                checker.expect(code == 0, f"远程建 {extra}")
            ws_op, task_id = chain_through_freeze(scratch, client, token, project_id, OWNER)
            sigt = dispatch_sigt(server.base_url, token, task_id, EXECUTOR)
            ws_exec = scratch / "ws-exec"
            ws_exec.mkdir()
            code, out = executor.cli("agent", "claim", "--handoff", sigt, "--workspace", str(ws_exec))
            checker.expect(code == 0, "凭票接管")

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
            report = {"implemented": "实现 hello.txt。", "executed": [{"command": ["git", "push"], "output": "ok"}],
                      "not_executed": [], "deviations": [], "collaboration_requests": [],
                      "code": {"code_repo_id": project_id, "branch": f"task/{task_id}", "commit_hash": commit}}
            (ws_exec / "report.json").write_text(json.dumps(report, ensure_ascii=False), encoding="utf-8")
            (ws_exec / "evidence.txt").write_text("hello 证据\n", encoding="utf-8")
            code, out = executor.cli("agent", "submit", "--workspace", str(ws_exec),
                                     "--report", str(ws_exec / "report.json"),
                                     "--evidence", str(ws_exec / "evidence.txt"))
            checker.expect(code == 0, "submit 到 Implemented")
            code, out = client.cli("operator", "sync", "--repo", project_id,
                                   "--workspace", str(ws_op), "--actor", OWNER)
            checker.expect(code == 0, "operator sync")

            review = scratch / "manual-review-ac01.md"
            review.write_text("# 人审记录\n\n走查通过。\n", encoding="utf-8")
            manual = {"verifier": OWNER_B, "confirmed_by": OWNER_C,
                      "results": [{"criterion_id": "AC-01", "passed": True,
                                   "evidence": [{"path": "manual-review-ac01.md",
                                                 "sha256": hashlib.sha256(review.read_bytes()).hexdigest()}]}]}
            manual_file = scratch / "manual-results.json"
            manual_file.write_text(json.dumps(manual, ensure_ascii=False), encoding="utf-8")
            code, out = client.cli("operator", "verify", "--repo", project_id, "--task-id", task_id,
                                   "--execute", "--manual-results", str(manual_file),
                                   "--verifier", OWNER_B, "--confirmed-by", OWNER_C, "--push",
                                   timeout=280)
            checker.expect(code == 0, f"verify --execute: {out[:200]}")

            code, out = client.cli("operator", "close", "--repo", project_id, "--task-id", task_id,
                                   "--decision", "accept", "--actor", OWNER, "--push", "--ship")
            checker.expect(code == 0, f"close --ship: {out[:250]}")
            result = jout(out).get("result") or {}
            checker.expect(result.get("shipped") is True, "close 响应 shipped=true")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            task = (payload.get("result") or {}).get("task") or {}
            checker.expect(task.get("state") == "Done", "任务终态 Done", actual=task.get("state"))

            probe = scratch / "code-probe"
            git_global("clone", str(repos.code), str(probe))
            tree = git(probe, "ls-tree", "origin/main", "--name-only").stdout
            checker.expect("hello.txt" in tree, "代码仓 main 含实现内容", actual=tree)
            log = git(probe, "log", "--format=%s", "origin/main").stdout
            checker.expect("Merge task/" in log, "main 含任务分支 merge commit", actual=log[:200])

            code, out = client.cli("operator", "close", "--repo", project_id, "--task-id", task_id,
                                   "--decision", "accept", "--actor", OWNER, "--push", "--ship")
            checker.expect(code == 0, "重复 close --ship 幂等受理")
            checker.expect('"idempotent": true' in out, "幂等重 close 返回 idempotent=true", actual=out[:200])
            tree2 = git(probe, "ls-tree", "origin/main", "--name-only").stdout
            checker.expect(tree2 == tree, "幂等重 close 远端不前进")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-close-ship")


if __name__ == "__main__":
    sys.exit(main())
