"""AC-07A：代码 push 失败零 Done/零账本半态，恢复重试与重复 close 幂等。"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, shipped_events, verification_events  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "close-retry")
    try:
        if not bool(flow.setup_project() and flow.create_task()):
            return checker.emit(stage="fixture")
        flow.make_branch()
        flow.submit()
        status, body = flow.verify()
        checker.expect(status == 200, "verify 前提", {"status": status, "body": body})
        before = flow.remote_main()
        away = Path(str(flow.code_remote) + ".away")
        shutil.move(str(flow.code_remote), str(away))
        try:
            status, body = flow.close()
            checker.reject(status, body, "ship.push_failed", "代码远端不可写", http=409)
        finally:
            shutil.move(str(away), str(flow.code_remote))
        status, current = flow.status()
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Verified", "代码 push 失败必须保持 Verified", state)
        checker.expect(flow.remote_main() == before, "代码 push 失败不得改变 main")
        checker.expect(shipped_events(flow) == [], "代码 push 失败不得落 task.shipped")
        status, body = flow.close()
        checker.expect(status == 200 and body.get("ok") is True, "恢复后 close 重试应成功",
                       {"status": status, "body": body})
        first_count = len(shipped_events(flow))
        final = flow.remote_main()
        status, body = flow.close()
        checker.expect(status == 200 and (body.get("result") or {}).get("idempotent") is True,
                       "同任务重复 close --ship 应幂等返回", {"status": status, "body": body})
        checker.expect(len(shipped_events(flow)) == first_count and flow.remote_main() == final,
                       "重复 close 不得重复事件或推进 main")
    finally:
        flow.cleanup()
    return checker.emit(case="case-close-retry")


if __name__ == "__main__":
    sys.exit(main())
