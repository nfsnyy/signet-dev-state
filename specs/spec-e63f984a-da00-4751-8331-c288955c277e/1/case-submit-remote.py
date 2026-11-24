"""AC-02B：远端缺失、commit 不属于分支、源 hash 篡改、跨项目仓拒绝。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, bare, clone, commit_file, git, submitted_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "submit-remote")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch()
        part = sys.argv[1] if len(sys.argv) > 1 else "objects"
        if part == "pin":
            status, body = flow.submit()
            checker.expect(status == 200, "正对照 submit 应成功", {"status": status, "body": body})
            original = flow.commit
            flow.commit = commit_file(flow.worktree, "app.txt", "later workspace change\n", "later")
            git(flow.worktree, "push", "origin", flow.branch)
            events = submitted_events(flow)
            pinned = (((events[-1].get("payload") or {}).get("report") or {}).get("code") or {}).get("commit_hash") if events else None
            checker.expect(pinned == original and pinned != flow.commit,
                           "后续分支前进不得改写已提交源 commit", {"pinned": pinned, "later": flow.commit})
            return checker.emit(case="case-submit-source-pin", probes=1)
        base = git(flow.agent, "rev-parse", "main").stdout.strip()
        other = bare(flow.root / "other.git")
        other_work = clone(other, flow.root / "other-work")
        foreign = commit_file(other_work, "foreign.txt", "foreign\n", "foreign")
        git(other_work, "push", "origin", "main")
        probes = [
            ("不存在 commit", flow.code(commit_hash="0" * 40), "submit.commit_not_found"),
            ("他仓 commit 不得伪造为本仓对象", flow.code(commit_hash=foreign), "submit.commit_not_found"),
            ("main 祖先但不属于任务分支", flow.code(commit_hash=base), "submit.commit_not_on_branch"),
            ("不存在的任务分支", flow.code(branch="task/" + flow.task_id + "-missing"), "submit.branch_not_found"),
        ]
        for label, code, expected in probes:
            status, body = flow.submit(document=__import__("case_t18_common").report_doc(code))
            checker.reject(status, body, expected, label)
            status, current = flow.status()
            state = ((current.get("result") or {}).get("task") or {}).get("state")
            checker.expect(state == "In Progress", label + ": 零状态副作用", state)
        checker.expect(submitted_events(flow) == [], "远端校验失败不得落提交事件")
    finally:
        flow.cleanup()
    return checker.emit(case="case-submit-remote-objects", probes=4)


if __name__ == "__main__":
    sys.exit(main())
