"""case-repo-id-resolve：AC-02——repo 逻辑 id 解析与缺省绑定。

project_id 命中 / 省略 → 正常处理；未知逻辑 id → 404 repo.not_found 零副作用；
写动词（reject）带未知 id → 任务状态不变。
起草态：现行 resolve_repo 对未知值回落绑定仓（读）或透传（写），无 repo.not_found 概念（红=目标）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, login, mini_three, project_id,
                             read_events, request, unique)


def main():
    checker = Checker()
    bearer = login()
    pid = project_id()
    checker.expect(bool(pid), "克隆 project.json 应含 project_id（验收字面环境前提）", pid)
    unknown = "project-0000deadbeef00"

    # 读面：命中/省略/未知（携带编排凭据）
    fixture = api_init_task(bearer, unique("t16 repo-id-resolve 夹具"))
    status, payload = request("GET", f"/api/tasks/{fixture}/events?repo={pid}", bearer=bearer)
    checker.expect(status == 200 and payload.get("ok"), f"events?repo=project_id 应 200，实际 {status}", payload)
    status, payload = request("GET", f"/api/tasks/{fixture}/events", bearer=bearer)
    checker.expect(status == 200 and payload.get("ok"), f"events 省略 repo 应 200，实际 {status}", payload)
    status, payload = request("GET", f"/api/tasks/{fixture}/events?repo={unknown}", bearer=bearer)
    checker.expect(status == 404, f"events?repo=未知逻辑 id 应 404，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "repo.not_found", f"未知逻辑 id 应 repo.not_found，实际 {code!r}", payload)
    status, payload = request("GET", f"/api/inbox?repo={pid}", bearer=bearer)
    checker.expect(status == 200, f"inbox?repo=project_id 应 200，实际 {status}", payload)

    # 写面零副作用：reject 带未知逻辑 id → 404 + 任务仍 Draft + 事件数不变
    events_before = len(read_events())
    status, payload = request("POST", f"/api/tasks/{fixture}/reject", bearer=bearer,
                              fields={"repo": unknown, "category": "implementation",
                                      "reason": "t16 probe", "actor": "t16-orch"})
    checker.expect(status == 404, f"reject 未知逻辑 id 应 404，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "repo.not_found", f"reject 未知逻辑 id 应 repo.not_found，实际 {code!r}", payload)
    status, payload = request("GET", f"/api/tasks/{fixture}")
    checker.expect(payload.get("result", {}).get("state") == "Draft", "零副作用：任务应保持 Draft", payload)
    checker.expect(len(read_events()) == events_before, "零副作用：reject 不应落事件",
                   {"before": events_before, "after": len(read_events())})

    # 写面：freeze 带 project_id / 省略 repo 均成功（与省略语义等价）
    task_a = api_init_task(bearer, unique("t16 repo-id-resolve freezeA"))
    card, contract, mapping = mini_three()
    status, payload = api_freeze(bearer, task_a, card, contract, mapping, repo=pid)
    checker.expect(status == 200 and payload.get("ok"), f"freeze repo=project_id 应成功，实际 {status}", payload)
    checker.expect(payload.get("result", {}).get("state") == "Ready", "freeze 后任务应 Ready",
                   payload.get("result", {}).get("state"))

    task_b = api_init_task(bearer, unique("t16 repo-id-resolve freezeB"))
    card, contract, mapping = mini_three()
    status, payload = api_freeze(bearer, task_b, card, contract, mapping)
    checker.expect(status == 200 and payload.get("ok"), f"freeze 省略 repo 应成功，实际 {status}", payload)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
