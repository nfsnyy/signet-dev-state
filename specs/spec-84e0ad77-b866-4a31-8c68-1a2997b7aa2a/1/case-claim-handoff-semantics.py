"""AC-03（must）：claim 链路语义——F-04 落地步口径一致 + F-05 续期防回归。

① F-04（基线红）：纯令牌形态（RegistryWorld：unbound 服务 + 注册表项目，无绑定
默认仓、无会话活动项目）下 agent 客户端 `claim --handoff`（凭票零登录，独立
临时 HOME）应全链成功——接管步（claims 服务端注册表全局定位）与落地步
（projection.handoff_claim → _land_package_files 资产/任务包拉取）项目解析口径
一致，不得以 repo.no_active_project 假失败。基线红面：接管步 claims 直通 None
（F-01 同根）即拒；即便接管成功，落地步资产拉取 repo=None 亦假失败（§7-N2）。

② F-05（现行即绿守护）：同 actor 持 sigt 重 claim = 幂等续期——第二次
claim --handoff 退出 0，账本落 lease.renewed 事件且 expires_at 顺延（基线
100b800 服务端分支已在，task-draft §7-C1/偏差-1；本案钉死防回归）。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    Checker, RegistryWorld, fixture_fail, jout, report, run_cli,
)

EXECUTOR = "agent-t36x"


def main():
    started = time.monotonic()
    case = "case-claim-handoff-semantics"
    checker = Checker()
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        task_id = world.new_task("t36-ac03-handoff")
        claim = world.authoritative_claim(task_id, EXECUTOR)
        sigt = claim["handoff_token"]
        first_expiry = (claim.get("lease") or {}).get("expires_at")

        # agent 干净客户端：独立临时 HOME、零登录、sigt 文件接力（派活卡 $(cat) 同型）。
        agent_home = world.root / "agent-home"
        agent_home.mkdir()
        sigt_file = world.root / "dispatch.sigt"
        sigt_file.write_bytes(sigt.encode("utf-8"))
        workspace = world.root / "ws-agent"

        # ① F-04：claim --handoff 全链（接管+落地）应成功。
        rc, out, err = run_cli("agent", [
            "claim", "--handoff", f"@{sigt_file}",
            "--workspace", str(workspace),
            "--on-behalf-of", EXECUTOR,
        ], home=agent_home, base_url=world.service.base_url)
        document = jout(out)
        checker.expect(rc == 0 and document.get("ok") is True,
                       "① F-04 claim --handoff 纯令牌形态应全链成功（接管+落地）",
                       actual=(rc, document.get("error") or (err or out)[-200:]))
        checker.expect((workspace / "task.md").is_file(),
                       "① 落地步应落 task.md 投影", actual=str(workspace))
        checker.expect((workspace / ".signet-token").is_file(),
                       "① 落地步应落 .signet-token", actual=str(workspace))
        checker.expect((workspace / "contract").is_dir(),
                       "① 落地步应建 contract/ 目录", actual=str(workspace))

        # ② F-05：同 actor 重 claim = 幂等续期（lease.renewed + expires_at 顺延）。
        rc2, out2, err2 = run_cli("agent", [
            "claim", "--handoff", f"@{sigt_file}",
            "--workspace", str(workspace),
            "--on-behalf-of", EXECUTOR,
        ], home=agent_home, base_url=world.service.base_url)
        document2 = jout(out2)
        checker.expect(rc2 == 0 and document2.get("ok") is True,
                       "② F-05 同 actor 重 claim 应幂等续期成功",
                       actual=(rc2, document2.get("error") or (err2 or out2)[-200:]))
        try:
            events = world.events(task_id, bearer=world.token, repo=world.project_id)
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"事件读取夹具失败：{error!r}", started, case)
        renewed = [event for event in events if event.get("event_type") == "lease.renewed"]
        checker.expect(len(renewed) >= 1,
                       "② 重 claim 应落 lease.renewed 事件（F-05 防回归）",
                       actual=[event.get("event_type") for event in events])
        second_expiry = ((document2.get("result") or {}).get("lease") or {}).get("expires_at")
        checker.expect(bool(second_expiry) and bool(first_expiry)
                       and str(second_expiry) >= str(first_expiry),
                       "② 续期后 expires_at 应顺延（不早于首 claim）",
                       actual=(first_expiry, second_expiry))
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
