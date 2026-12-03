"""AC-04（must，基线红=动词与端点不存在）：operator 租约救济动词（E-03，裁定-4 形态）。

形态钉死（裁定-4）：CLI 双动词 release-lease / renew-lease + 服务端单端点动作体
POST /api/tasks/{id}/lease（JSON 体 {"action": "release"|"renew", "repo": <pid 可选>}）：
- operator Bearer 会话对 In Progress 任务释放租约 → 200 + 落 lease.released 事件，
  事件 actor=操作 operator；任务租约清空；
- 续期 → 200 + 落 lease.renewed 事件，expires_at 顺延约 24h；
- 拒止面：无租约任务动作 → 4xx（非 2xx/5xx）；sigt 凭据 → 403；编排账号
  （agent-* 标签）Bearer → 403（REQ-10 门禁族同口径）；
- CLI 双动词注册（--help 动词集含 release-lease/renew-lease）且端到端可用。

基线红面：动词缺席（argparse exit 2）+ 端点缺席（404/405）。
"""
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    Checker, RegistryWorld, cli_verbs, error_code, fixture_fail, jout, report, run_cli,
)

EXECUTOR = "agent-t36x"


def main():
    started = time.monotonic()
    case = "case-operator-lease-verbs"
    checker = Checker()
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        pid = world.project_id
        base = world.service.base_url

        # ① CLI 动词注册面。
        try:
            operator_verbs = cli_verbs("operator")
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"CLI 动词集提取失败：{error!r}", started, case)
        checker.expect("release-lease" in operator_verbs,
                       "① operator CLI 应注册 release-lease 动词",
                       actual=sorted(operator_verbs))
        checker.expect("renew-lease" in operator_verbs,
                       "① operator CLI 应注册 renew-lease 动词",
                       actual=sorted(operator_verbs))

        # ② HTTP 端点：释放（lease.released + 租约清空 + actor=operator）。
        task_release = world.new_task("t36-ac04-release")
        world.authoritative_claim(task_release, EXECUTOR)
        status, payload = world.api("POST", f"/api/tasks/{task_release}/lease",
                                    {"action": "release", "repo": pid}, bearer=world.token)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "② POST /lease action=release 应 200",
                       actual=(status, error_code(payload)))
        try:
            events = world.events(task_release, bearer=world.token, repo=pid)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"事件读取夹具失败：{error!r}", started, case)
        released = [event for event in events if event.get("event_type") == "lease.released"]
        checker.expect(len(released) == 1,
                       "② 释放应恰落一条 lease.released 事件",
                       actual=[event.get("event_type") for event in events])
        if released:
            checker.expect(released[0].get("actor") == world.owner,
                           "② lease.released 事件 actor 应=操作 operator",
                           actual=released[0].get("actor"))
        status, detail = world.api("GET", f"/api/tasks/{task_release}?repo={pid}",
                                   bearer=world.token)
        lease_after = ((detail or {}).get("result") or {}).get("lease")
        checker.expect(status == 200 and not lease_after,
                       "② 释放后任务租约应清空",
                       actual=(status, lease_after))

        # ③ HTTP 端点：续期（lease.renewed + expires_at 顺延约 24h）。
        task_renew = world.new_task("t36-ac04-renew")
        claim = world.authoritative_claim(task_renew, EXECUTOR)
        before_expiry = (claim.get("lease") or {}).get("expires_at")
        moment = datetime.now(timezone.utc)
        status, payload = world.api("POST", f"/api/tasks/{task_renew}/lease",
                                    {"action": "renew", "repo": pid}, bearer=world.token)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "③ POST /lease action=renew 应 200",
                       actual=(status, error_code(payload)))
        try:
            events = world.events(task_renew, bearer=world.token, repo=pid)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"事件读取夹具失败：{error!r}", started, case)
        renewed = [event for event in events if event.get("event_type") == "lease.renewed"]
        checker.expect(len(renewed) >= 1,
                       "③ 续期应落 lease.renewed 事件",
                       actual=[event.get("event_type") for event in events])
        after_expiry = (((renewed[-1].get("payload") or {}).get("lease") or {}).get("expires_at")
                        if renewed else None)
        extended = False
        if after_expiry:
            try:
                delta = datetime.fromisoformat(str(after_expiry).replace("Z", "+00:00")) - moment
                extended = delta.total_seconds() > 23 * 3600
            except ValueError:
                extended = False
        checker.expect(extended,
                       "③ 续期后 expires_at 应顺延约 24h",
                       actual=(before_expiry, after_expiry))

        # ④ 拒止面：无租约任务 / sigt 凭据 / 编排账号 Bearer。
        task_free = world.new_task("t36-ac04-free")
        status, payload = world.api("POST", f"/api/tasks/{task_free}/lease",
                                    {"action": "release", "repo": pid}, bearer=world.token)
        checker.expect(400 <= status < 500,
                       "④ 无租约任务释放应 4xx 拒止",
                       actual=(status, error_code(payload)))
        sigt = world.authoritative_claim(task_free, EXECUTOR)["handoff_token"]
        status, payload = world.api("POST", f"/api/tasks/{task_free}/lease",
                                    {"action": "release", "repo": pid}, bearer=sigt)
        checker.expect(status == 403,
                       "④ sigt 凭据动作应 403（operator 面端点）",
                       actual=(status, error_code(payload)))
        world.create_user("agent-t36orch", "t36-pass-orch")
        orch_token = world.login("agent-t36orch", "t36-pass-orch")
        status, payload = world.api("POST", f"/api/tasks/{task_renew}/lease",
                                    {"action": "release", "repo": pid}, bearer=orch_token)
        checker.expect(status == 403,
                       "④ 编排账号（agent-*）Bearer 应 403（REQ-10 门禁族同口径）",
                       actual=(status, error_code(payload)))

        # ⑤ CLI 端到端：release-lease / renew-lease 双动词可用（client.json 凭据）。
        op_home = world.root / "op-home"
        op_home.mkdir()
        world.write_client_json(op_home, world.token)
        rc, out, err = run_cli("operator", [
            "renew-lease", "--repo", pid, "--task-id", task_renew,
        ], home=op_home, base_url=base)
        checker.expect(rc == 0 and jout(out).get("ok") is True,
                       "⑤ CLI renew-lease 应端到端可用",
                       actual=(rc, (err or out)[-200:]))
        rc, out, err = run_cli("operator", [
            "release-lease", "--repo", pid, "--task-id", task_renew,
        ], home=op_home, base_url=base)
        checker.expect(rc == 0 and jout(out).get("ok") is True,
                       "⑤ CLI release-lease 应端到端可用",
                       actual=(rc, (err or out)[-200:]))
    finally:
        world.close()
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
            ensure_ascii=False))
        sys.exit(1)
