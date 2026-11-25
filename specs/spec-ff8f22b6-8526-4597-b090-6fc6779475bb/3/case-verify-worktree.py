"""AC-03：精确源 commit 的独立、干净、不可随 agent 工作区变化的验收副本。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, commit_file, git, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "verify-worktree")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        source = flow.make_branch("accepted source\n")
        status, body = flow.submit()
        checker.expect(status == 200, "submit 前提", {"status": status, "body": body})
        flow.commit = commit_file(flow.worktree, "app.txt", "unsubmitted later\n", "later")
        git(flow.worktree, "push", "origin", flow.branch)
        status, body = flow.verify()
        checker.expect(status == 200 and body.get("ok") is True,
                       "verify 应验收 submit 源 commit 而非分支新 tip", {"status": status, "body": body})
        initials = [e for e in verification_events(flow) if e.get("event_type") == "verification.initial"]
        code = ((initials[-1].get("payload") or {}).get("code_verification") or {}) if initials else {}
        checker.expect(code.get("source_commit") == source, "验收源 commit 必须等于 submit commit", code)
        checker.expect(code.get("source_commit") != flow.commit, "验收源不得被后续分支推进改变", code)
        checker.expect(code.get("project_id") == flow.pid and code.get("code_repo_id") == flow.pid,
                       "验收记录必须绑定项目与唯一 code repo", code)
        checker.expect(code.get("branch") == flow.branch, "验收记录必须保留任务分支", code)
        checker.expect(bool(code.get("target_base")) and bool(code.get("merge_commit")),
                       "verify 必须钉扎主分支基点与预合并 commit", code)
        checker.expect(code.get("clean") is True, "验收工作副本必须干净", code)
        worktree = Path(code.get("worktree") or flow.root / "missing-verification-worktree")
        checker.expect(worktree.is_dir() and worktree != flow.worktree and worktree != flow.agent,
                       "验收副本必须独立存在且不复用 agent 工作区", str(worktree))
        if worktree.is_dir():
            checker.expect(git(worktree, "rev-parse", "HEAD").stdout.strip() == source,
                           "验收副本 HEAD 必须精确等于源 commit")
            checker.expect(git(worktree, "status", "--porcelain").stdout == "", "验收副本 status 必须为空")
            checker.expect((worktree / "app.txt").read_text(encoding="utf-8") == "accepted source\n",
                           "验收文件内容必须来自源 commit")
        checker.expect((flow.worktree / "app.txt").read_text(encoding="utf-8") == "unsubmitted later\n",
                       "agent 后续改动应只留在其工作区")
    finally:
        flow.cleanup()
    return checker.emit(case="case-verify-worktree")


if __name__ == "__main__":
    sys.exit(main())
