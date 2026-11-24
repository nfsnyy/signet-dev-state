"""AC-01：任务独立 worktree/分支、六键报告与 task.submitted 代码负载。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, git, submitted_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "submit-report")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        source = flow.make_branch()
        checker.expect(flow.branch == "task/" + flow.task_id and flow.worktree != flow.agent,
                       "agent 必须使用任务级独立 worktree 与 task/<task_id> 分支",
                       {"branch": flow.branch, "clone": str(flow.agent), "worktree": str(flow.worktree)})
        checker.expect(git(flow.agent, "rev-parse", "HEAD").stdout.strip() != source,
                       "agent 主克隆不得切到任务分支")
        status, body = flow.submit()
        checker.expect(status == 200 and body.get("ok") is True,
                       "非内置项目 submit 应接受五段 + code 对象", {"status": status, "body": body})
        events = submitted_events(flow)
        checker.expect(len(events) == 1, "成功 submit 应恰落一个 task.submitted", len(events))
        if events:
            report = (events[-1].get("payload") or {}).get("report") or {}
            checker.expect(set(report) == {"implemented", "executed", "not_executed", "deviations",
                                           "collaboration_requests", "code"},
                           "目标报告应恰含五段 + code", sorted(report))
            checker.expect(report.get("code") == flow.code(), "事件必须原样钉扎 code_repo_id/branch/commit_hash",
                           report.get("code"))
        status, body = flow.status()
        state = ((body.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Implemented", "成功 submit 后应 Implemented", state)
    finally:
        flow.cleanup()
    return checker.emit(case="case-submit-report")


if __name__ == "__main__":
    sys.exit(main())
