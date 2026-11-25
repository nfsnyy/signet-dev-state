"""AC-05A2：显式 reverify 在新基点重跑全部门、保持源 commit 后 close 入库。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, commit_file, git, verification_events  # noqa: E402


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
        # main 前进直接复用基线持久 agent 克隆（setup 已 reset 到 origin/main）。
        commit_file(flow.agent, "other-" + flow.task_id + ".txt", "main advanced\n", "advance main")
        git(flow.agent, "push", "origin", "main")
        advanced = flow.remote_main()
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
    return checker.emit(case="case-main-advanced-reverify")


if __name__ == "__main__":
    sys.exit(main())
