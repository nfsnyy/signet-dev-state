"""AC-05B：任务分支与主分支冲突必须在 verify 拒绝，不得留给 close 自动裁决。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, clone, commit_file, git, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "merge-conflict")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch("task conflicting line\n")
        flow.submit()
        other = clone(flow.code_remote, flow.root / "conflicting-main")
        commit_file(other, "app.txt", "main conflicting line\n", "conflicting main")
        git(other, "push", "origin", "main")
        before = flow.remote_main()
        status, body = flow.verify()
        checker.reject(status, body, "verify.merge_conflict", "任务分支与主分支冲突", http=409)
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Implemented", "冲突时不得进入 Verified", state)
        checker.expect(flow.remote_main() == before, "冲突拒绝不得推主分支")
        checker.expect(verification_events(flow) == [], "冲突拒绝不得落验收事件")
    finally:
        flow.cleanup()
    return checker.emit(case="case-merge-conflict")


if __name__ == "__main__":
    sys.exit(main())
