"""AC-04A：verify 前后源 pin 对账；任务元数据遭篡改时 fail-closed。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, GIT_IDENTITY, commit_file, git, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "verify-pin")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        source = flow.make_branch()
        status, body = flow.submit()
        checker.expect(status == 200, "submit 前提", {"status": status, "body": body})
        status, body = flow.verify()
        checker.expect(status == 200, "首次 verify 正对照", {"status": status, "body": body})
        initials = [e for e in verification_events(flow) if e.get("event_type") == "verification.initial"]
        code = ((initials[-1].get("payload") or {}).get("code_verification") or {}) if initials else {}
        checker.expect(code.get("source_commit") == source, "verify 事件必须钉扎实际源 commit", code)
        part = sys.argv[1] if len(sys.argv) > 1 else "tamper"
        if part == "positive":
            return checker.emit(case="case-verify-pin-positive")
        # 经基线持久账本工作副本篡改 task.md 的 code_submission；平台读前 fetch 后必须拒绝重验。
        ledger = flow.seed_ledger
        git(ledger, "pull", "--ff-only", check=False)
        flow.invalidate()
        task_file = ledger / "tasks" / flow.task_id / "task.md"
        later = commit_file(flow.worktree, "app.txt", "tamper target\n", "tamper target")
        text = task_file.read_text(encoding="utf-8") if task_file.is_file() else ""
        checker.expect(source in text and "code_submission" in text,
                       "submit 必须把 code_submission 钉入任务元数据，不能仅依赖可改事件", text[:500])
        if source in text:
            task_file.write_text(text.replace(source, later), encoding="utf-8", newline="\n")
            git(ledger, "add", "--", str(task_file.relative_to(ledger)))
            git(ledger, "-c", f"user.name={GIT_IDENTITY[0]}", "-c", f"user.email={GIT_IDENTITY[1]}",
                "commit", "-m", "tamper source pin")
            git(ledger, "push", "origin", "main")
            flow.invalidate()
            status, body = flow.verify(reverify=True)
            checker.reject(status, body, "verify.source_commit_mismatch", "篡改源 pin", http=409)
            status, current = flow.status()
            state = ((current.get("result") or {}).get("task") or {}).get("state")
            checker.expect(state == "Verified", "篡改拒绝不得把既有 Verified 降为 Done 或覆盖验收", state)
    finally:
        flow.cleanup()
    return checker.emit(case="case-verify-pin")


if __name__ == "__main__":
    sys.exit(main())
