"""AC-07：本地独立机器验收 + 人审（REQ-9 本地独立验收/人审 / REQ-6）。

探针（operator 本机 verify --execute；人审=第二/三人 manual-results 随件）：
1. 链式前缀到 submit（实现推送 + sigt 直通道提交，见 AC-06 探针面）。
2. operator sync 后 verify --execute：本机拉冻结资产 → 项目代码仓精确 commit
   建 detached 验收 worktree → 冻结用例本机执行（SIGNET_CODE_WORKTREE 注入，
   hello.txt 在场断言通过）→ results+证据上传 → code attest 与 code_submission
   钉扎对账 → Verified。
3. 人审段：manual-results（第二人 verifier、第三人 confirmed_by，均≠实现者）
   随件上传，证据 sha256 对账落 verification 记录。
4. 冻结资产在验收后可经平台读面再次获取（材料获取，REQ-3/REQ-6）。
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

OWNER = "owner-t25g"
OWNER_PASS = "owner-t25g-pass"
OWNER_B = "owner-t25g2"
OWNER_C = "owner-t25g3"
EXECUTOR = "exec-t25g"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case07-"))
    try:
        server, client, token, project_id, repos, executor = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True, executor_client=True)
        try:
            for extra in (OWNER_B, OWNER_C):
                code, out = client.cli("operator", "user-create", "--user", extra,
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
            review.write_text("# 人审记录\n\n走查 hello.txt 实现，符合判据。\n", encoding="utf-8")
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
            checker.expect(code == 0, f"verify --execute 本机验收+人审: {out[:250]}")
            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/status?repo={project_id}",
                                        bearer=token)
            task = (payload.get("result") or {}).get("task") or {}
            checker.expect(task.get("state") == "Verified", "验收后 Verified", actual=task.get("state"))

            status, payload = http_json("GET", server.base_url + f"/api/tasks/{task_id}/package?repo={project_id}",
                                        bearer=token)
            package = (payload.get("result") or {})
            assets = {(a.get("name")): a.get("sha256") for a in (package.get("assets") or [])}
            checker.expect(bool(assets.get("case-demo.py") and assets.get("task-draft.md")),
                           "验收后任务包资产清单可获取", actual=sorted(assets))
            if assets.get("case-demo.py"):
                import hashlib as _hl
                from case_t25_common import http_bytes as _hb
                status3, blob = _hb(server.base_url +
                                    f"/api/tasks/{task_id}/assets/case-demo.py?repo={project_id}",
                                    bearer=token)
                checker.expect(status3 == 200 and _hl.sha256(blob).hexdigest() == assets["case-demo.py"],
                               "资产字节经平台读面获取且 sha256 对账", actual=status3)
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-verify-local-human")


if __name__ == "__main__":
    sys.exit(main())
