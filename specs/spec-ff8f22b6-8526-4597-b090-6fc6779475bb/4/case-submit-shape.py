"""AC-02A：缺 code/字段、非法 id/branch/hash 与任务分支绑定的拒绝及零副作用。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, git, report_doc, submitted_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "submit-shape")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch()
        probes = [
            ("缺 code", report_doc("omit"), "submit.code_required"),
            ("code 非对象", report_doc("not-an-object"), "submit.code_required"),
            ("缺 branch", report_doc({"code_repo_id": flow.pid, "commit_hash": flow.commit}), "submit.code_required"),
            ("缺 commit_hash", report_doc({"code_repo_id": flow.pid, "branch": flow.branch}), "submit.code_required"),
            ("缺 code_repo_id", report_doc({"branch": flow.branch, "commit_hash": flow.commit}), "submit.code_required"),
            ("URL 不得充当 id", flow.code(code_repo_id=flow.code_remote.resolve().as_uri()), "submit.code_repo_mismatch"),
            ("跨项目/未知 id", flow.code(code_repo_id="project-does-not-exist"), "submit.code_repo_mismatch"),
            ("hash 非 40 位小写 hex", flow.code(commit_hash="ABC123"), "submit.commit_invalid"),
            ("branch 非任务分支", flow.code(branch="main"), "submit.branch_task_mismatch"),
            ("其他任务分支", flow.code(branch="task/task-does-not-exist"), "submit.branch_task_mismatch"),
            ("非法 ref", flow.code(branch="task/" + flow.task_id + "/../main"), "submit.branch_invalid"),
        ]
        part = sys.argv[1] if len(sys.argv) > 1 else "a"
        probes = {"a": probes[:3], "b": probes[3:6], "c": probes[6:]}[part]
        for label, code, expected in probes:
            document = code if isinstance(code, dict) and set(code) == set(report_doc()) | {"code"} else None
            if document is None:
                if isinstance(code, dict) and set(code) == set(report_doc("omit")):
                    document = code
                else:
                    document = report_doc(code)
            status, body = flow.submit(document=document)
            checker.reject(status, body, expected, label)
            status, current = flow.status()
            state = ((current.get("result") or {}).get("task") or {}).get("state")
            checker.expect(state == "In Progress", label + ": 拒绝后任务不得前进", state)
        checker.expect(submitted_events(flow) == [], "全部拒绝不得落 task.submitted")
        checker.expect(git(flow.code_remote, "rev-parse", "refs/heads/main").stdout.strip() != flow.commit,
                       "拒绝不得把任务 commit 合入主分支")
    finally:
        flow.cleanup()
    return checker.emit(case="case-submit-shape-" + part, probes=len(probes))


if __name__ == "__main__":
    sys.exit(main())
