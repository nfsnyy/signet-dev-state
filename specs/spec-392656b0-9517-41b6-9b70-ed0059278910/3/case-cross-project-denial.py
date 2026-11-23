"""case-cross-project-denial：AC-09 跨项目能力令牌禁止·A 案（safety-veto 红线，目标形态，起草红/实现绿）。

A 案锚点：任务族与需求族跨项目 403 + sigt 跨任务 403/404 + 鉴权顺序正对照
（B 案 case-cross-project-denial-b 锚凭据族/项目写面/sync/停用窗口/零副作用总账，
探针全集两案合并保持，各自 <45s）。

端点族覆盖（项目 A 签发的 PAT 打项目 B，全部应 403 authz.project_denied 零副作用）：
  任务族：列表 / 详情 / 状态 / 事件 / 任务包（含规格/资产读面代表）/ 写；
  需求族：列表 / 详情 / 创建 / 更新 / 提交。
鉴权顺序钉名：先项目边界（跨项目 → 403 authz.project_denied），后操作权限
（同项目无该操作权限 → 403 authz.pat_scope_denied；不写「同项目 PAT 读任务一定 200」）；
正对照 = 同项目且已授权的需求端点 200。
另：A 任务 sigt 用于 B 任务端点 → 403/404（含 claims）。
注：规格族经任务包/资产读面代表覆盖（规格无独立 REST 列表端点；资产端点在无冻结
规格时对任何凭据均 404，不构成可达 2xx 面）。
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_claim, api_init_task, api_issue_pat, api_register,
    api_submit_sigt, api_task_list, api_task_status_sigt,
    Checker, login, request, unique,
)

DENIED = "authz.project_denied"


def deny(checker, label, method, path, bearer_token, fields=None, want=DENIED):
    status, payload = request(method, path, bearer=bearer_token, fields=fields)
    checker.expect(status == 403 and (payload.get("error") or {}).get("code") == want,
                   f"{label} 应 403 {want}",
                   actual={"status": status, "payload": payload})
    return status, payload


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        def register(label):
            state = repos.make_bare(f"{label}-state.git")
            code = repos.make_bare(f"{label}-code.git")
            status, payload = api_register(bearer, unique(f"t17-{label}"), BareRepos.url(state), BareRepos.url(code))
            pid = (payload.get("result") or {}).get("project", {}).get("project_id")
            checker.expect(bool(pid), f"{label} 注册应成功", actual=payload)
            return pid

        pid_a = register("deny-a")
        pid_b = register("deny-b")

        status, payload = api_issue_pat(bearer, unique("t17-deny-pat-a"), pid_a)
        pat_a = (payload.get("result") or {}).get("token")
        checker.expect(bool(pat_a), "A 的 PAT 应签发成功", actual=payload)
        status, payload = api_init_task(bearer, unique("t17-deny-task-a"), repo=pid_a)
        task_a = (payload.get("result") or {}).get("task_id")
        status, payload = api_init_task(bearer, unique("t17-deny-task-b"), repo=pid_b)
        task_b = (payload.get("result") or {}).get("task_id")
        checker.expect(bool(task_a) and bool(task_b), "双项目任务应建齐",
                       actual={"a": task_a, "b": task_b})

        # —— 任务族 ——
        deny(checker, "A-PAT 任务列表读 B", "GET", f"/api/tasks?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 任务详情读 B", "GET", f"/api/tasks/{task_b}?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 任务状态读 B", "GET", f"/api/tasks/{task_b}/status?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 任务事件读 B", "GET", f"/api/tasks/{task_b}/events?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 任务包(规格)读 B", "GET", f"/api/tasks/{task_b}/package?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 任务写 B", "POST", "/api/tasks", pat_a,
             fields={"title": unique("t17-deny"), "requirement": "x", "repo": pid_b})

        # —— 需求族 ——
        deny(checker, "A-PAT 需求列表读 B", "GET", f"/api/requirements?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 需求详情读 B", "GET",
             f"/api/requirements/getting-started?repo={pid_b}", pat_a)
        deny(checker, "A-PAT 需求创建写 B", "POST", "/api/requirements", pat_a,
             fields={"requirement_id": unique("req-deny"), "title": "x",
                     "body": "x\n", "entries": [], "repo": pid_b})
        deny(checker, "A-PAT 需求更新写 B", "POST", "/api/requirements/getting-started", pat_a,
             fields={"body": "hacked\n", "entries": [], "repo": pid_b})
        deny(checker, "A-PAT 需求提交写 B", "POST",
             "/api/requirements/getting-started/submission", pat_a,
             fields={"entries": [], "repo": pid_b})

        # —— 鉴权顺序与同项目正对照 ——
        # 正对照：同项目且已授权的需求端点 → 200（经 create scope 建独立需求，不污染 getting-started）
        status, payload = api_issue_pat(bearer, unique("t17-deny-pat-upd"), pid_a,
                                        scope=["requirement:create", "requirement:update",
                                               "requirement:submit"])
        pat_upd = (payload.get("result") or {}).get("token")
        checker.expect(bool(pat_upd), "A 的 update-scope PAT 应签发成功", actual=payload)
        status, payload = request("POST", "/api/requirements", bearer=pat_upd,
                                  fields={"requirement_id": unique("t17-req-ctl"), "title": "t17 positive control",
                                          "body": "positive control\n", "entries": [
                                              {"id": "REQ-1", "text": "t17 正对照条目"}], "repo": pid_a})
        checker.expect(status == 200, "同项目已授权需求端点应 200（正对照）",
                       actual={"status": status, "payload": payload})
        # 同项目无操作权限：PAT 打 A 任务列表 → 项目边界过后撞操作权限 → 403 pat_scope_denied
        status, payload = request("GET", f"/api/tasks?repo={pid_a}", bearer=pat_a)
        checker.expect(status == 403
                       and (payload.get("error") or {}).get("code") == "authz.pat_scope_denied",
                       "同项目无操作权限应 403 authz.pat_scope_denied（不写同项目读任务必 200）",
                       actual={"status": status, "payload": payload})
        status, payload = request("GET", f"/api/tasks?repo={pid_b}", bearer=bearer)
        checker.expect(status == 200, "用户令牌读 B 应 200（正对照）", actual={"status": status})

        # —— sigt 跨任务 ——
        status, payload = api_claim(bearer, task_a)
        sigt_a = (payload.get("result") or {}).get("handoff_token")
        checker.expect(bool(sigt_a), "A 任务 sigt 应签发", actual=payload)
        for label, call in [
            ("status", lambda: api_task_status_sigt(sigt_a, task_b)),
            ("events", lambda: request("GET", f"/api/tasks/{task_b}/events", sigt=sigt_a)),
        ]:
            status, payload = call()
            checker.expect(status in (403, 404),
                           f"A sigt 打 B 任务 {label} 应 403/404",
                           actual={"status": status, "payload": payload})
        status, payload = api_submit_sigt(sigt_a, task_b)
        checker.expect(status in (403, 404),
                       "A sigt 提交 B 任务应 403/404 零副作用",
                       actual={"status": status, "payload": payload})
        status, payload = request("POST", f"/api/tasks/{task_b}/claims", sigt=sigt_a,
                                  fields={"on_behalf_of": "t17-orch"})
        checker.expect(status in (403, 404),
                       "A sigt 对 B 任务 claims 应 403/404 零副作用",
                       actual={"status": status, "payload": payload})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
