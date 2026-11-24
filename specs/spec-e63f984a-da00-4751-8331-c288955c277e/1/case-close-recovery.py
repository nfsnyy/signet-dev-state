"""AC-07B：代码已推送而账本 push 失败的可恢复对账，禁止双写与换 commit。"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, shipped_events, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "close-recovery")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch()
        flow.submit()
        status, body = flow.verify()
        checker.expect(status == 200, "verify 前提", {"status": status, "body": body})
        initials = [e for e in verification_events(flow) if e.get("event_type") == "verification.initial"]
        code = ((initials[-1].get("payload") or {}).get("code_verification") or {}) if initials else {}
        final = code.get("merge_commit")
        away = Path(str(flow.state) + ".away")
        shutil.move(str(flow.state), str(away))
        try:
            status, body = flow.close()
            checker.expect(status >= 400 and body.get("ok") is False,
                           "账本 push 失败必须显式非 2xx", {"status": status, "body": body})
        finally:
            shutil.move(str(away), str(flow.state))
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Verified", "账本失败不得留下 Done 半态", state)
        checker.expect(shipped_events(flow) == [], "账本失败不得留下 shipped 半事件")
        if final:
            checker.expect(flow.remote_main() == final,
                           "若代码 push 已成功，重试必须对账同一 final_commit 而非另起合并",
                           {"remote": flow.remote_main(), "final": final})
        status, body = flow.close()
        checker.expect(status == 200 and body.get("ok") is True,
                       "恢复账本后 close 必须幂等对账成功", {"status": status, "body": body})
        ships = shipped_events(flow)
        checker.expect(len(ships) == 1, "恢复后只补一笔 shipped", len(ships))
        if ships:
            checker.expect((ships[-1].get("payload") or {}).get("final_commit") == final,
                           "补偿账本必须引用代码远端已有 final_commit")
    finally:
        flow.cleanup()
    return checker.emit(case="case-close-recovery")


if __name__ == "__main__":
    sys.exit(main())
