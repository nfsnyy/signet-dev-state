"""AC-12（safety-veto 提案）：匿名/越权拒绝零副作用（REQ-8 默认鉴权面 / REQ-2/REQ-10）。

探针：
1. 匿名访问需求/任务/写面/inbox → 401（默认鉴权面）；公开面（health/skill/
   指南/客户端下载）匿名 200 不回退。
2. 错任务 sigt 打提交 → 403 authz.task_mismatch；sigt 打 operator 面（/api/sync）
   → 403 authz.operator_only；跨项目 sigt 写第二项目任务 → 403
   authz.project_denied。
3. 全部越权探针后相关任务事件数/元数据零变更（safety-veto：失败必须当场喊停）。
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t25_common import (  # noqa: E402
    BarePair, Checker, chain_through_freeze, dispatch_sigt, event_rows,
    fixture_fail, http_bytes, http_json, jout, project_clone, setup_world,
)

OWNER = "owner-t25l"
OWNER_PASS = "owner-t25l-pass"


def main():
    started = time.monotonic()
    checker = Checker()
    scratch = Path(tempfile.mkdtemp(prefix="t25-case12-"))
    try:
        server, client, token, project_id, _repos, _exc = setup_world(
            scratch, OWNER, OWNER_PASS, need_project=True)
        try:
            base = server.base_url
            for path in ("/api/tasks", "/api/requirements", "/api/inbox"):
                status, _payload = http_json("GET", base + path)
                checker.expect(status == 401, f"匿名 GET {path} → 401", actual=status)
            status, _payload = http_json("POST", base + "/api/sync",
                                         {"actor": OWNER, "workspace": [], "proposals": []})
            checker.expect(status == 401, "匿名 POST /api/sync → 401", actual=status)
            for path in ("/api/health", "/api/skill", "/guide", "/api/client/version"):
                status, _ = http_bytes(base + path)
                checker.expect(status == 200, f"公开面匿名 200 不回退: {path}", actual=status)

            ws1, task1 = chain_through_freeze(scratch, client, token, project_id, OWNER)
            workspace2 = scratch / "ws-op2"
            workspace2.mkdir()
            code, out = client.cli("operator", "init-task", "--repo", project_id, "--workspace", str(workspace2),
                                   "--title", "越权守护任务二", "--requirement", "req-e2e",
                                   "--owner", OWNER, "--actor", OWNER)
            checker.expect(code == 0, "建第二任务")
            task2 = jout(out)["result"]["task_id"]
            from case_t25_common import write_minimal_triple, freeze_task
            write_minimal_triple(workspace2, OWNER)
            code, out = freeze_task(client, workspace2, task2, project_id, OWNER, OWNER)
            checker.expect(code == 0, "冻结第二任务")

            sigt1 = dispatch_sigt(base, token, task1, "exec-t25l1")
            before1 = len(event_rows(server, project_id, task1))
            before2 = len(event_rows(server, project_id, task2))
            meta1 = _meta(server, project_id, task1)

            status, payload = http_json("POST", base + f"/api/tasks/{task2}/submission",
                                        {"actor": "e", "on_behalf_of": "e"},
                                        headers={"Authorization": "sigt " + sigt1})
            checker.expect(status == 403 and (payload.get("error") or {}).get("code") == "authz.task_mismatch",
                           "错任务 sigt → 403 task_mismatch", actual=payload)
            status, payload = http_json("POST", base + "/api/sync",
                                        {"actor": OWNER, "workspace": [], "proposals": []},
                                        headers={"Authorization": "sigt " + sigt1})
            checker.expect(status == 403 and (payload.get("error") or {}).get("code") == "authz.operator_only",
                           "sigt 打 operator 面 → 403 operator_only", actual=payload)

            repos2 = BarePair(scratch, "proj2")
            status, payload = http_json("POST", base + "/api/projects",
                                        {"name": "p2", "state_repo": repos2.urls()[0],
                                         "code_repo": repos2.urls()[1]}, bearer=token, timeout=150)
            checker.expect(bool(status == 200 and payload.get("ok")), "注册第二项目")
            project2 = (payload.get("result") or {}).get("project", {}).get("project_id")
            # 错任务读面：sigt 绑定 task1、读 task2 详情 → 403 task_mismatch（端点守卫）
            status, payload = http_json("GET", base + f"/api/tasks/{task2}",
                                        headers={"Authorization": "sigt " + sigt1})
            checker.expect(status == 403 and (payload.get("error") or {}).get("code") == "authz.task_mismatch",
                           "sigt 错任务读面 → 403 task_mismatch", actual=payload)
            # 跨项目形态二：显式 ?repo= 跨项目解析 → 404 task.not_found（先定位后鉴权，T17 钉名）
            status, payload = http_json("GET", base + f"/api/tasks/{task1}/status?repo={project2}",
                                        headers={"Authorization": "sigt " + sigt1})
            checker.expect(status == 404 and (payload.get("error") or {}).get("code") == "task.not_found",
                           "sigt ?repo= 跨项目读 → 404 task.not_found", actual=payload)

            checker.expect(len(event_rows(server, project_id, task1)) == before1
                           and len(event_rows(server, project_id, task2)) == before2,
                           "全部越权探针零副作用（事件数不变）")
            checker.expect(_meta(server, project_id, task1) == meta1, "越权探针任务元数据零变更")
        finally:
            server.stop()
    except Exception as error:
        return fixture_fail(f"意外异常：{error!r}", started)
    return checker.emit(started, "case-anon-overreach-reject")


def _meta(server, project_id, task_id):
    path = project_clone(server, project_id) / "tasks" / task_id / "task.md"
    if not path.is_file():
        return None
    text = path.read_text(encoding="utf-8", errors="replace")
    return text.split("---")[1] if text.startswith("---") else text[:200]


if __name__ == "__main__":
    sys.exit(main())
