"""AC-06：close 合入已验收源、推送预合并 commit 并完整落账；禁止 add -A 收集。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, git, shipped_events, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "close-ship")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        source = flow.make_branch("verified implementation\n")
        (flow.worktree / "unrelated-untracked.txt").write_text("must not ship\n", encoding="utf-8")
        flow.submit()
        status, body = flow.verify()
        checker.expect(status == 200, "verify 前提", {"status": status, "body": body})
        initials = [e for e in verification_events(flow) if e.get("event_type") == "verification.initial"]
        code = ((initials[-1].get("payload") or {}).get("code_verification") or {}) if initials else {}
        base = code.get("target_base")
        final = code.get("merge_commit")
        status, body = flow.close()
        checker.expect(status == 200 and body.get("ok") is True and (body.get("result") or {}).get("shipped") is True,
                       "项目 close --ship 应由服务端完成", {"status": status, "body": body})
        checker.expect(flow.remote_main() == final, "远端 main 必须等于验收时的 merge_commit",
                       {"remote": flow.remote_main(), "final": final})
        if final:
            parents = git(flow.code_remote, "rev-list", "--parents", "-1", final).stdout.split()
            checker.expect(len(parents) == 3 and base in parents and source in parents,
                           "最终 merge commit 必须同时以 target_base 和源 commit 为父", parents)
            names = git(flow.code_remote, "ls-tree", "-r", "--name-only", final).stdout.splitlines()
            checker.expect("unrelated-untracked.txt" not in names,
                           "不得用 git add -A 收集 agent/平台工作副本杂项", names)
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Done", "成功 close 后任务应 Done", state)
        ships = shipped_events(flow)
        checker.expect(len(ships) == 1, "成功入库应恰一个 task.shipped", len(ships))
        ship = (ships[-1].get("payload") or {}) if ships else {}
        expected = {"project_id": flow.pid, "code_repo_id": flow.pid, "source_commit": source,
                    "final_commit": final, "commit_hash": final, "branch": flow.branch}
        for key, value in expected.items():
            checker.expect(ship.get(key) == value, f"task.shipped.{key} 对账", ship)
    finally:
        flow.cleanup()
    return checker.emit(case="case-close-ship")


if __name__ == "__main__":
    sys.exit(main())
