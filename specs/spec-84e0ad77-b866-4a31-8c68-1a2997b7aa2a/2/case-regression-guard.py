"""AC-07（must-not，现行即绿守护）：既有行为与计数钉零回退。

守护面：
① 计数钉（裁定-8 修订）：tests/test_skill.py=10、tests/test_operator_skill.py=13、
   快速层 collect=34、agent CLI 动词集 12 逐名一致；operator 动词集两态钉——
   AC-04 债务（release-lease/renew-lease）落地前=23 钉、落地后=25 钉（恰多该两枚），
   其余任何增删即红（基线绿 / 实现轮落地后仍绿，漂移即红）。
② 正面参照面零回退：claims 端点 body.repo 权威通道（RegistryWorld 构建链本身即
   实证——显式 repo 权威 claim 200 + handoff_token 铸票）；requirements/lifecycle
   接受 body.repo 的解析面静态锚。
③ sigt 项目绑定拒绝面零回退：claim_with_sigt sigt_repo 不符 → 403
   authz.project_denied（in-proc 直调，先于任务查找零副作用）。
④ REQ-10 凭票零登录门禁族零回退：无租约任务 sigt 重 claim → claim.not_claimed；
   权威 claim 编排账号（agent-*）Bearer → 403 authz.claim_human_only。
⑤ 读端点凭据矩阵零回退：任务详情匿名 200（T6 公开读面）、任务包匿名 401。
⑥ 未绑定部署本地 workspace 双轨保留面（裁定-1）静态锚零回退。
⑦ sigt-reissue 双 CLI 硬拒 --actor（exit 2，T35 钉值沿用）。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t36_common import (  # noqa: E402
    Checker, RegistryWorld, assert_tokens, cli_run, cli_verbs, error_code,
    fixture_fail, load_module, method_count, platform_root, read_platform_text, report,
)

OPERATOR_PIN_23 = {"login", "init-repository", "init-task", "freeze", "refreeze", "verify",
                   "reject", "close", "void", "adjudicate", "sync", "veto", "inbox",
                   "user-create", "user-disable", "user-reset-password", "user-list",
                   "sigt-reissue", "doc-get", "doc-put", "health", "log", "requirement-closeout"}
OPERATOR_PIN_25 = OPERATOR_PIN_23 | {"release-lease", "renew-lease"}
AGENT_PIN_12 = {"login", "handoff-inspect", "claim", "submit", "block", "enhancement", "status",
                "collab-send", "collab-answer", "sigt-reissue", "health", "log"}


def guard_counts(checker):
    if not bool(method_count("tests/test_skill.py") == 10):
        checker.expect(False, "① tests/test_skill.py 方法计数非 10",
                       actual=method_count("tests/test_skill.py"))
    if not bool(method_count("tests/test_operator_skill.py") == 13):
        checker.expect(False, "① tests/test_operator_skill.py 方法计数非 13",
                       actual=method_count("tests/test_operator_skill.py"))
    result = subprocess.run(
        [sys.executable, "-m", "tests.run", "quick", "--collect-only"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, check=False, cwd=str(platform_root()))
    last_line = ""
    for line in (result.stdout or "").splitlines():
        if line.strip():
            last_line = line.strip()
    document = json.loads(last_line)
    checker.expect(result.returncode == 0 and document.get("ok") is True
                   and document.get("count") == 34,
                   "① 快速层 collect 钉非 34", actual=(result.returncode, last_line))
    operator_verbs = cli_verbs("operator")
    checker.expect(operator_verbs in (OPERATOR_PIN_23, OPERATOR_PIN_25),
                   "① operator 动词集两态钉外漂移（23 钉=AC-04 落地前 / 25 钉=落地后）",
                   actual=sorted(operator_verbs))
    agent_verbs = cli_verbs("agent")
    checker.expect(agent_verbs == AGENT_PIN_12,
                   "① agent 动词集与 12 钉不符", actual=sorted(agent_verbs))
    for role in ("aidev-operator.py", "aidev-agent.py"):
        rc, _out, err = cli_run([role, "sigt-reissue", "--task-id", "task-x", "--actor", "mallory"])
        checker.expect(rc == 2 and "unrecognized arguments" in err,
                       f"⑦ {role} sigt-reissue 应硬拒 --actor（exit 2）", actual=rc)


def guard_positive_reference(world, checker):
    """② 正面参照面：claims body.repo 权威通道（世界构建链=权威 claim 200 实证）。"""
    task_id = world.new_task("t36-ac07-claims-ref")
    claim = world.authoritative_claim(task_id, "agent-t36x")
    checker.expect(bool(claim.get("handoff_token")) and claim.get("authoritative") is True,
                   "② claims body.repo 权威通道应 200 + 铸票（正面参照零回退）",
                   actual=sorted(claim))
    routes_text = read_platform_text("aidev/web/routes_tasks.py")
    assert_tokens(routes_text, ["body.repo if body else None"], [],
                  "② claims body.repo 通道静态锚", checker.failures)
    requirements_text = read_platform_text("aidev/web/routes_requirements.py")
    assert_tokens(requirements_text, ["repo"], [],
                  "② requirements body.repo 解析面静态锚", checker.failures)
    lifecycle_text = read_platform_text("aidev/web/routes_lifecycle.py")
    assert_tokens(lifecycle_text, ["repo"], [],
                  "② lifecycle init body.repo 解析面静态锚", checker.failures)


def guard_sigt_rejection_faces(world, checker):
    """③④ 拒绝面/门禁族零回退（in-proc 直调 + HTTP 门禁）。"""
    claims = load_module("aidev.service.claims")
    errors = load_module("aidev.errors")
    clone = world.project_clone()
    # ③ sigt.repo 不符 → authz.project_denied。
    try:
        claims.claim_with_sigt(str(clone), "task-t36-guard", world.owner,
                               sigt_repo="project-t36bogus00")
        checker.expect(False, "③ sigt.repo 不符应拒 authz.project_denied（实际放行）")
    except errors.AuthorizationError as error:
        checker.expect(getattr(error, "code", None) == "authz.project_denied",
                       "③ 拒绝码应=authz.project_denied", actual=getattr(error, "code", None))
    except Exception as error:  # noqa: BLE001
        checker.expect(False, f"③ 拒绝面异常类型非 AuthorizationError：{error!r}")
    # ④ 无租约任务 sigt 重 claim → claim.not_claimed（REQ-10 拒收面）。
    task_free = world.new_task("t36-ac07-free")
    try:
        claims.claim_with_sigt(str(clone), task_free, world.owner, sigt_repo=world.project_id)
        checker.expect(False, "④ 无租约 sigt 重 claim 应拒 claim.not_claimed（实际放行）")
    except errors.AuthorizationError as error:
        checker.expect(getattr(error, "code", None) == "claim.not_claimed",
                       "④ 无租约拒收码应=claim.not_claimed", actual=getattr(error, "code", None))
    except Exception as error:  # noqa: BLE001
        checker.expect(False, f"④ 门禁族异常类型非 AuthorizationError：{error!r}")
    # ④ 权威 claim 编排账号 Bearer → authz.claim_human_only。
    world.create_user("agent-t36guard", "t36-pass-guard")
    orch_token = world.login("agent-t36guard", "t36-pass-guard")
    status, payload = world.api("POST", f"/api/tasks/{task_free}/claims",
                                {"on_behalf_of": "agent-t36x", "repo": world.project_id},
                                bearer=orch_token)
    checker.expect(status == 403 and error_code(payload) == "authz.claim_human_only",
                   "④ 权威 claim 编排账号应 403 authz.claim_human_only",
                   actual=(status, error_code(payload)))


def guard_read_matrix(world, checker):
    """⑤ 读端点凭据矩阵零回退：详情匿名 200 / 任务包匿名 401。"""
    task_id = world.new_task("t36-ac07-read")
    status, _ = world.api("GET", f"/api/tasks/{task_id}?repo={world.project_id}")
    checker.expect(status == 200, "⑤ 任务详情匿名应 200（T6 公开读面）", actual=status)
    status, payload = world.api("GET", f"/api/tasks/{task_id}/package?repo={world.project_id}")
    checker.expect(status == 401,
                   "⑤ 任务包匿名应 401（凭据矩阵零回退）",
                   actual=(status, error_code(payload)))


def guard_dual_track_static(checker):
    """⑥ 未绑定部署 workspace 双轨保留面静态锚（裁定-1 保留面）。"""
    context_text = read_platform_text("aidev/web/context.py")
    assert_tokens(context_text, ["def require_workspace_lease", "def workspace_task_id"], [],
                  "⑥ 双轨保留面 context.py", checker.failures)
    projection_text = read_platform_text("signet_client/projection.py")
    assert_tokens(projection_text, ["def handoff_claim", "def land_handoff_workspace"], [],
                  "⑥ 客户端 handoff 投影面", checker.failures)


def main():
    started = time.monotonic()
    case = "case-regression-guard"
    checker = Checker()
    try:
        guard_counts(checker)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"① 计数钉/动词面探针失败：{error!r}", started, case)
    try:
        world = RegistryWorld()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"注册表世界构建失败：{error!r}", started, case)
    try:
        for label, probe in (("②", guard_positive_reference),
                             ("③④", guard_sigt_rejection_faces),
                             ("⑤", guard_read_matrix)):
            try:
                probe(world, checker)
            except Exception as error:  # noqa: BLE001
                return fixture_fail(f"{label} 探针夹具异常：{error!r}", started, case)
    finally:
        world.close()
    try:
        guard_dual_track_static(checker)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"⑥ 静态锚探针夹具异常：{error!r}", started, case)
    return report(not checker.failures, checker.failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
