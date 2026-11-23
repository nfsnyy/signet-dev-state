"""AC-05：verify 后主分支前进、冲突与显式 reverify 策略。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, clone, commit_file, git, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "main-advanced")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        source = flow.make_branch("task version\n")
        flow.submit()
        status, body = flow.verify()
        checker.expect(status == 200, "首次 verify 前提", {"status": status, "body": body})
        other = clone(flow.code_remote, flow.root / "other-main")
        commit_file(other, "other-" + flow.task_id + ".txt", "main advanced\n", "advance main")
        git(other, "push", "origin", "main")
        advanced = flow.remote_main()
        part = sys.argv[1] if len(sys.argv) > 1 else "reject"
        status, body = flow.close()
        checker.reject(status, body, "ship.reverification_required", "主分支前进后 close", http=409)
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Verified", "需重验时任务保持 Verified，不得 Done", state)
        checker.expect(flow.remote_main() == advanced, "需重验拒绝不得推送预合并 commit")
        status, body = flow.verify()
        checker.reject(status, body, "verify.invalid_state", "Verified 未携 reverify 不得静默重验", http=409)
        if part == "reject":
            return checker.emit(case="case-main-advanced-reject")
        status, body = flow.verify(reverify=True)
        checker.expect(status == 200 and body.get("ok") is True,
                       "显式 reverify 应在新主分支基点重跑验收", {"status": status, "body": body})
        initials = [e for e in verification_events(flow) if e.get("event_type") == "verification.initial"]
        code = ((initials[-1].get("payload") or {}).get("code_verification") or {}) if initials else {}
        checker.expect(code.get("source_commit") == source and code.get("target_base") == advanced,
                       "reverify 必须保持源 commit 并更新 target_base", code)
        status, body = flow.close()
        checker.expect(status == 200 and body.get("ok") is True,
                       "重验后 close 应成功", {"status": status, "body": body})
        checker.expect(flow.remote_main() == code.get("merge_commit"),
                       "close 只能推送本次 reverify 的 merge_commit",
                       {"remote": flow.remote_main(), "expected": code.get("merge_commit")})
    finally:
        flow.cleanup()
    return checker.emit(case="case-main-advanced")


if __name__ == "__main__":
    sys.exit(main())
