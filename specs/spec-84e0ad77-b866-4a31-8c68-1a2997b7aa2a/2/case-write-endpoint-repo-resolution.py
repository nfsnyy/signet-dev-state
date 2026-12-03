"""AC-01（must，基线红=债务本体）：写端点项目解析统一。

场景=无绑定默认仓、无会话活动项目的纯令牌形态（RegistryWorld，unbound in-proc
服务 + 注册表项目）：sigt 携 repo 声明（权威 claim 铸票，sigt.repo=project_id）
打 submission/blocks/enhancements/collaborations/collab_answers/status 各写端点，
断言按定稿优先级（裁定-2：显式 repo 参数 > sigt.repo > 会话活动项目 > 绑定默认）
解析成功；_verify_sigt_project 拒绝面零回退守护。

N1 同根修探针（裁定-7，BoundWorld 绑定部署形态）：显式 repo=绑定仓自身
project_id 与省略 repo 走绑定存储两口径一致——基线分裂实证（task-draft §7-N1：
显式 pid 走注册表克隆路由，绑定仓克隆滞后即 task.not_found，省略则绑定存储直返）。

基线红面：repo.no_active_project（submission/blocks/status 直通 None）、
enhancements/collaborations 仅 workspace 通道（422）、N1 显式 pid 404 分裂。
routes_pages.py 全族豁免不入面（裁定-3）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    BoundWorld, Checker, RegistryWorld, error_code, fixture_fail, http_multipart,
    load_module, report, write_report,
)

EXECUTOR = "agent-t36x"


def probe_write_endpoints(world, checker):
    """纯令牌写端点探针组：每探针独立任务（submit 改状态，不可复用）。"""
    base = world.service.base_url
    pid = world.project_id

    # ① submission：sigt 单凭据（无 workspace/无显式 repo）→ 应 200（sigt.repo 权威通道）。
    task_submit = world.new_task("t36-ac01-submit")
    claim = world.authoritative_claim(task_submit, EXECUTOR)
    sigt = claim["handoff_token"]
    report_bytes = write_report(world.root / "report-1.json").read_bytes()
    status, payload = http_multipart(
        f"{base}/api/tasks/{task_submit}/submission",
        fields={"on_behalf_of": EXECUTOR},
        files=[("report", "report.json", report_bytes)],
        bearer=sigt)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "① submission sigt-only 应 200（sigt.repo 权威通道）",
                   actual=(status, error_code(payload)))

    # ② submission 显式 repo 参数：未知 pid 显式优先（404 repo.not_found，零副作用）
    #    → 显式=任务所属 pid 应 200。
    task_explicit = world.new_task("t36-ac01-explicit")
    claim2 = world.authoritative_claim(task_explicit, EXECUTOR)
    sigt2 = claim2["handoff_token"]
    status, payload = http_multipart(
        f"{base}/api/tasks/{task_explicit}/submission",
        fields={"on_behalf_of": EXECUTOR, "repo": "project-t36bogus00"},
        files=[("report", "report.json", report_bytes)],
        bearer=sigt2)
    checker.expect(status == 404 and error_code(payload) == "repo.not_found",
                   "② 显式 repo=未知 pid 应优先于 sigt.repo（404 repo.not_found）",
                   actual=(status, error_code(payload)))
    status, payload = http_multipart(
        f"{base}/api/tasks/{task_explicit}/submission",
        fields={"on_behalf_of": EXECUTOR, "repo": pid},
        files=[("report", "report.json", report_bytes)],
        bearer=sigt2)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "② submission 显式 repo=任务所属 pid 应 200",
                   actual=(status, error_code(payload)))

    # ③ blocks（json 形态）+ enhancements + collaborations + status：同任务链
    #    （block/enhancement 不改状态）。
    task_chain = world.new_task("t36-ac01-chain")
    task_peer = world.new_task("t36-ac01-peer")
    claim3 = world.authoritative_claim(task_chain, EXECUTOR)
    sigt3 = claim3["handoff_token"]
    status, payload = world.api("POST", f"/api/tasks/{task_chain}/blocks",
                                {"reason": "t36 ac01 探针", "on_behalf_of": EXECUTOR},
                                bearer=sigt3)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "③ blocks(json) sigt-only 应 200",
                   actual=(status, error_code(payload)))
    status, payload = world.api("POST", f"/api/tasks/{task_chain}/enhancements",
                                {"title": "t36 ac01 改进点", "details": "sigt 权威通道探针",
                                 "on_behalf_of": EXECUTOR},
                                bearer=sigt3)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "③ enhancements sigt-only 应 200（不再仅 workspace 通道）",
                   actual=(status, error_code(payload)))
    status, payload = world.api("POST", f"/api/tasks/{task_chain}/collaborations",
                                {"type": "new-scope", "to_task": task_peer,
                                 "summary": "t36 ac01 协作探针", "details": "sigt 权威通道",
                                 "on_behalf_of": EXECUTOR},
                                bearer=sigt3)
    checker.expect(status == 200 and payload.get("ok") is True,
                   "③ collaborations sigt-only 应 200（不再仅 workspace 通道）",
                   actual=(status, error_code(payload)))
    message_id = None
    if isinstance(payload, dict) and isinstance(payload.get("result"), dict):
        result = payload["result"]
        message_id = result.get("message_id") or (result.get("message") or {}).get("message_id")
    status, payload = world.api(
        "POST", f"/api/collaborations/{message_id or 'msg-t36none'}/answers",
        {"action": "accept", "note": "t36 ac01 应答探针", "on_behalf_of": EXECUTOR},
        bearer=sigt3)
    checker.expect(status == 200 or (400 <= status < 500 and error_code(payload) != "request.invalid"),
                   "③ collab_answers 应受理 sigt 权威通道（200 或协作域 4xx；非 workspace 必填校验拒/非 5xx）",
                   actual=(status, error_code(payload)))
    status, payload = world.api("GET", f"/api/tasks/{task_chain}/status", bearer=sigt3)
    checker.expect(status == 200 and isinstance(payload, dict)
                   and (payload.get("result") or {}).get("authoritative") is True,
                   "③ status sigt-only（无 workspace 无 repo）应 200 权威读面",
                   actual=(status, error_code(payload)))


def probe_verify_sigt_project_guard(world, checker):
    """_verify_sigt_project 拒绝面零回退（in-proc 直调，先于任务查找，零副作用）。"""
    claims = load_module("aidev.service.claims")
    errors = load_module("aidev.errors")
    clone = world.project_clone()
    try:
        claims.claim_with_sigt(str(clone), "task-t36-guard", world.owner,
                               sigt_repo="project-t36bogus00")
        checker.expect(False, "④ sigt.repo 不符应拒 authz.project_denied（实际放行）")
    except errors.AuthorizationError as error:
        checker.expect(getattr(error, "code", None) == "authz.project_denied",
                       "④ sigt.repo 不符拒绝码应=authz.project_denied",
                       actual=getattr(error, "code", None))
    except Exception as error:  # noqa: BLE001
        checker.expect(False, f"④ 拒绝面异常类型非 AuthorizationError：{error!r}")


def probe_n1_bound_consistency(checker):
    """N1 同根修探针（BoundWorld）：显式 repo=绑定仓自身 pid 与省略 repo 口径一致。

    时序钉死基线分裂：服务起→显式 pid 读（物化注册表克隆快照）→绑定存储建任务
    （省略 repo 通道）→显式 pid 读同一任务——基线克隆滞后 404 task.not_found，
    省略 200；修后两口径一致（显式 pid=绑定仓自身 → 绑定存储）。"""
    world = BoundWorld()
    try:
        pid = world.BOUND_PID
        status, _ = world.api("GET", "/api/tasks", bearer=world.token)
        checker.expect(status == 200, "⑤ 绑定世界显式快照物化读应 200", actual=status)
        status, payload = world.api("GET", f"/api/tasks?repo={pid}", bearer=world.token)
        checker.expect(status == 200, "⑤ 显式 pid 首次读应 200（物化克隆）", actual=status)
        task_id = world.new_task("t36-n1-task")
        status_omitted, payload_omitted = world.api(
            "GET", f"/api/tasks/{task_id}/events", bearer=world.token)
        status_explicit, payload_explicit = world.api(
            "GET", f"/api/tasks/{task_id}/events?repo={pid}", bearer=world.token)
        checker.expect(status_omitted == 200, "⑤ N1 省略 repo（绑定存储）应 200",
                       actual=(status_omitted, error_code(payload_omitted)))
        checker.expect(status_explicit == 200 and payload_explicit == payload_omitted,
                       "⑤ N1 显式 repo=绑定仓自身 pid 应与省略口径一致（同 200 同载荷）",
                       actual=(status_explicit, error_code(payload_explicit)))
    finally:
        world.close()


def main():
    started = time.monotonic()
    case = "case-write-endpoint-repo-resolution"
    checker = Checker()
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        try:
            probe_write_endpoints(world, checker)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"写端点探针夹具异常：{error!r}", started, case)
        try:
            probe_verify_sigt_project_guard(world, checker)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"拒绝面探针夹具异常：{error!r}", started, case)
    finally:
        world.close()
    try:
        probe_n1_bound_consistency(checker)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"N1 绑定世界探针夹具异常：{error!r}", started, case)
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
            ensure_ascii=False))
        sys.exit(1)
