"""AC-02（must，基线红=债务本体）：服务端不读客户端文件系统路径（裁定-1 双轨）。

绑定/注册表部署形态（RegistryWorld，unbound+注册表项目）下，写端点携
「不存在的客户端路径」workspace 字段不得触发服务端 FileNotFoundError 族 5xx——
绑定/注册表部署一律权威通道，workspace 字段不出网、不被服务端读盘（B1/B3/B4/B5
逐点行为探针；B7 sync workspace_paths 远程化另立 §15 #100，不入本案）。

未绑定老部署本地 workspace 双轨保留面（裁定-1 保留面守护，静态锚）：
require_workspace_lease 通道与 submission workspace Form 参数、客户端
requests.py workspace 字段构造面均不得被「收口」误删。

基线红面：B1 status?workspace 服务端直读（500）、B3 submission form workspace
require_workspace_lease 服务端读盘（500）、B5 enhancements/collaborations
workspace 唯一通道服务端读盘（500/422）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    Checker, RegistryWorld, assert_tokens, error_code, fixture_fail,
    http_multipart, read_platform_text, report, write_report,
)

EXECUTOR = "agent-t36x"
GHOST_WORKSPACE = "C:/t36-nonexistent-client-path-9f8e7d6c"  # 客户端本地路径，服务端文件系统不存在


def probe_no_server_fs_read(world, checker):
    base = world.service.base_url
    report_bytes = write_report(world.root / "report-ac02.json").read_bytes()

    # B3：submission multipart 携不存在 workspace + sigt → 不得 5xx（权威通道 200）。
    task = world.new_task("t36-ac02-submit")
    sigt = world.authoritative_claim(task, EXECUTOR)["handoff_token"]
    status, payload = http_multipart(
        f"{base}/api/tasks/{task}/submission",
        fields={"workspace": GHOST_WORKSPACE, "on_behalf_of": EXECUTOR},
        files=[("report", "report.json", report_bytes)],
        bearer=sigt)
    checker.expect(status < 500,
                   "B3 submission 携不存在 workspace 不得触发服务端 FileNotFoundError 族 5xx",
                   actual=(status, error_code(payload)))
    checker.expect(status == 200 and payload.get("ok") is True,
                   "B3 submission 绑定/注册表部署应走权威通道（200）",
                   actual=(status, error_code(payload)))

    # B4：blocks json 携不存在 workspace + sigt → 不得 5xx，权威通道 200。
    task2 = world.new_task("t36-ac02-block")
    sigt2 = world.authoritative_claim(task2, EXECUTOR)["handoff_token"]
    status, payload = world.api("POST", f"/api/tasks/{task2}/blocks",
                                {"workspace": GHOST_WORKSPACE, "reason": "t36 ac02 探针",
                                 "on_behalf_of": EXECUTOR},
                                bearer=sigt2)
    checker.expect(status < 500,
                   "B4 blocks 携不存在 workspace 不得 5xx",
                   actual=(status, error_code(payload)))
    checker.expect(status == 200 and payload.get("ok") is True,
                   "B4 blocks 绑定/注册表部署应走权威通道（200）",
                   actual=(status, error_code(payload)))

    # B1：status?workspace=不存在路径 + sigt → 不得 5xx，权威读面 200。
    status, payload = world.api(
        "GET", f"/api/tasks/{task2}/status?workspace={GHOST_WORKSPACE}", bearer=sigt2)
    checker.expect(status < 500,
                   "B1 status?workspace=不存在路径不得触发服务端读盘 5xx",
                   actual=(status, error_code(payload)))
    checker.expect(status == 200 and isinstance(payload, dict)
                   and (payload.get("result") or {}).get("authoritative") is True,
                   "B1 status 绑定/注册表部署应落权威读面（200 authoritative）",
                   actual=(status, error_code(payload)))

    # B5：enhancements / collaborations 携不存在 workspace + sigt → 不得 5xx/422。
    task3 = world.new_task("t36-ac02-enh")
    task4 = world.new_task("t36-ac02-peer")
    sigt3 = world.authoritative_claim(task3, EXECUTOR)["handoff_token"]
    status, payload = world.api("POST", f"/api/tasks/{task3}/enhancements",
                                {"workspace": GHOST_WORKSPACE, "title": "t36 ac02",
                                 "details": "权威通道探针", "on_behalf_of": EXECUTOR},
                                bearer=sigt3)
    checker.expect(status < 500 and status != 422,
                   "B5 enhancements 携不存在 workspace 不得 5xx/422（workspace 服务端不读）",
                   actual=(status, error_code(payload)))
    checker.expect(status == 200 and payload.get("ok") is True,
                   "B5 enhancements 绑定/注册表部署应走权威通道（200）",
                   actual=(status, error_code(payload)))
    status, payload = world.api("POST", f"/api/tasks/{task3}/collaborations",
                                {"workspace": GHOST_WORKSPACE, "type": "new-scope",
                                 "to_task": task4, "summary": "t36 ac02",
                                 "details": "权威通道探针", "on_behalf_of": EXECUTOR},
                                bearer=sigt3)
    checker.expect(status < 500 and status != 422,
                   "B5 collaborations 携不存在 workspace 不得 5xx/422",
                   actual=(status, error_code(payload)))


def probe_dual_track_retained(checker):
    """未绑定老部署本地 workspace 双轨保留面守护（裁定-1 保留面，静态锚）。"""
    context_text = read_platform_text("aidev/web/context.py")
    assert_tokens(context_text, ["def require_workspace_lease"], [],
                  "双轨保留面 context.py", checker.failures)
    routes_text = read_platform_text("aidev/web/routes_tasks.py")
    assert_tokens(routes_text, ["workspace"], [], "双轨保留面 routes_tasks.py", checker.failures)
    requests_text = read_platform_text("signet_client/requests.py")
    assert_tokens(requests_text, ['"workspace": arguments.workspace'], [],
                  "双轨保留面 signet_client/requests.py（客户端 workspace 构造面）", checker.failures)


def main():
    started = time.monotonic()
    case = "case-no-client-fs-path"
    checker = Checker()
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        try:
            probe_no_server_fs_read(world, checker)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"行为探针夹具异常：{error!r}", started, case)
    finally:
        world.close()
    try:
        probe_dual_track_retained(checker)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"静态锚探针夹具异常：{error!r}", started, case)
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
            ensure_ascii=False))
        sys.exit(1)
