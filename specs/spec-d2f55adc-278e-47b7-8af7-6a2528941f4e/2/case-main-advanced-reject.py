"""AC-05A1：verify 后主分支前进，close 拒绝且必须显式 reverify（拒绝侧探针）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, clone, commit_file, git  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "main-advanced")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch("task version\n")
        flow.submit()
        status, body = flow.verify()
        checker.expect(status == 200, "首次 verify 前提", {"status": status, "body": body})
        other = clone(flow.code_remote, flow.root / "other-main")
        commit_file(other, "other-" + flow.task_id + ".txt", "main advanced\n", "advance main")
        git(other, "push", "origin", "main")
        advanced = flow.remote_main()
        status, body = flow.close()
        checker.reject(status, body, "ship.reverification_required", "主分支前进后 close", http=409)
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Verified", "需重验时任务保持 Verified，不得 Done", state)
        checker.expect(flow.remote_main() == advanced, "需重验拒绝不得推送预合并 commit")
        status, body = flow.verify()
        checker.reject(status, body, "verify.invalid_state", "Verified 未携 reverify 不得静默重验", http=409)
    finally:
        flow.cleanup()
    return checker.emit(case="case-main-advanced-reject")


if __name__ == "__main__":
    sys.exit(main())
