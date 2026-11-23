"""case-regression-remote：AC-15 T16 钉名回归（must-not，现行即绿——起草态对被测面跑也应绿）。

前提：被测服务=T16 已 ship 的目标形态（verify_notes 环境条款 5）。本案锚 T16 冻结卡钉名错误码
与公开面守卫，T17 实现不得破坏：
  1. GET /api/health 匿名 200；
  2. GET /api/tasks 匿名 401；
  3. GET /api/tasks/{task_id}/events 带路径形态 repo（C:\\...、/...、a/b）→ 400
     repo.invalid_identifier（T16 AC-01 钉名）；
  4. repo=未知逻辑 id → 404 repo.not_found（T16 AC-02 钉名）；
  5. GET /api/tasks/{task_id}/events 匿名 401、user_token 200；
  6. 任务详情匿名可读（T6 读面语义保持）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    Checker, api_task_detail, login, request, unique,
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()

    # 1) health 匿名 200
    status, payload = request("GET", "/api/health")
    checker.expect(status == 200, "health 匿名应 200", actual={"status": status, "payload": payload})

    # 2) tasks 匿名 401
    status, payload = request("GET", "/api/tasks")
    checker.expect(status == 401 and (payload.get("error") or {}).get("code") == "auth.required",
                   "tasks 匿名应 401", actual={"status": status, "payload": payload})

    # 3) 路径形态 repo → 400 repo.invalid_identifier
    for label, repo in [("盘符", "C:\\somewhere\\state"), ("POSIX", "/tmp/state"), ("相对", "a/b")]:
        status, payload = request("GET", f"/api/tasks/{unique('task-x')}/events?repo={repo}", bearer=bearer)
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == "repo.invalid_identifier",
                       f"events 路径形态 repo（{label}）应 400 repo.invalid_identifier",
                       actual={"status": status, "payload": payload})

    # 4) 未知逻辑 id → 404 repo.not_found
    status, payload = request("GET", f"/api/tasks/{unique('task-x')}/events?repo=project-0000deadbeef",
                              bearer=bearer)
    checker.expect(status == 404 and (payload.get("error") or {}).get("code") == "repo.not_found",
                   "未知逻辑 id 应 404 repo.not_found",
                   actual={"status": status, "payload": payload})

    # 5) events 匿名 401 / user 200（先在绑定仓建夹具任务）
    from case_t17_common import api_init_task
    status, payload = api_init_task(bearer, unique("t17-reg-task"))
    task_id = (payload.get("result") or {}).get("task_id")
    checker.expect(bool(task_id), "夹具任务应建成功", actual=payload)
    status, payload = request("GET", f"/api/tasks/{task_id}/events")
    checker.expect(status == 401, "events 匿名应 401", actual={"status": status})
    status, payload = request("GET", f"/api/tasks/{task_id}/events", bearer=bearer)
    checker.expect(status == 200 and payload.get("ok") is True, "events user_token 应 200",
                   actual={"status": status})

    # 6) 任务详情匿名可读
    status, payload = api_task_detail(None, task_id)  # 无 bearer → 匿名
    checker.expect(status == 200, "任务详情匿名应可读（T6 语义）", actual={"status": status})
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
