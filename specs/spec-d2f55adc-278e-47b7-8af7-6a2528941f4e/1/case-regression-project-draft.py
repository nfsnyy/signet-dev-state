"""AC-08 回归：非内置项目未钉扎的起草提交继续使用五段报告（现行即绿）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, report_doc, request  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "regression-project-draft")
    try:
        if not flow.setup_project():
            return checker.emit(stage="fixture")
        status, body = request("POST", "/api/tasks", bearer=flow.bearer, fields={
            "repo": flow.pid, "title": "T18 unfrozen draft fixture", "requirement": "fixture",
        })
        task_id = (body.get("result") or {}).get("task_id")
        checker.expect(status == 200 and bool(task_id), "未钉扎起草任务创建", {"status": status, "body": body})
        status, body = request("POST", f"/api/tasks/{task_id}/claims", bearer=flow.bearer,
                               fields={"repo": flow.pid, "on_behalf_of": "t18-orch"})
        sigt = (body.get("result") or {}).get("handoff_token")
        checker.expect(status == 200 and bool(sigt), "起草任务 claim", {"status": status, "body": body})
        raw = json.dumps(report_doc("omit"), ensure_ascii=False).encode("utf-8")
        status, body = request("POST", f"/api/tasks/{task_id}/submission", sigt=sigt,
                               fields={"actor": "t18-orch", "on_behalf_of": "t18-orch"},
                               files=[("report", "report.json", raw), ("evidence", "draft.txt", b"draft\n")])
        checker.expect(status == 200 and body.get("ok") is True,
                       "spec_pin=null 的非内置项目起草 submit 不得被要求 code", {"status": status, "body": body})
        status, current = request("GET", f"/api/tasks/{task_id}/status?repo={flow.pid}", bearer=flow.bearer)
        state = ((current.get("result") or {}).get("task") or {}).get("state")
        checker.expect(state == "Implemented", "起草提交后应 Implemented 待 freeze", state)
    finally:
        flow.cleanup()
    return checker.emit(case="case-regression-project-draft")


if __name__ == "__main__":
    sys.exit(main())
