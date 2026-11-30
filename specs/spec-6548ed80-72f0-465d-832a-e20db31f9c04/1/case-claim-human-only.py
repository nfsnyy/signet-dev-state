"""AC-01（safety-veto 提案）：权威 claim 人本人授权主体门禁。

探针（in-proc TestClient；目标红=编排账号 403 缺失）：
1. 匿名 POST claims → 401（未变）。
2. 编排账号 agent-t28a Bearer claim Ready 任务 → 403 authz.claim_human_only（目标；
   基线 200 受理），且账本零副作用（事件行数/metadata/git HEAD 三不变）。
3. 编排账号 spec-t28b Bearer claim Draft 任务 → 403 同码（目标；基线 200）。
4. owner/operator 交互会话 op-t28 claim Ready → 200，handoff_token 可解析且
   payload actor=凭据身份、task/repo 对账；响应恰七键（T27 后）语义在场。
5. op-t28 claim Draft（T6 编排预冻结领取）→ 200 携 sigt（人本人授权主体保留面）。
6. PAT（需求起草 scope）打 claims → 403 authz.pat_scope_denied（矩阵未授保持面）。
"""
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import (  # noqa: E402
    FOREIGN_PROJECT, OPERATOR_PASSWORD, OPERATOR_USER, ORCH_AGENT_USER,
    ORCH_SPEC_USER, bearer, claim_task, events_line_count, git_head,
    load_aidev, login_token, make_account, make_bound_repo, make_operator,
    make_task, rehome_private_home, report, task_metadata,
)

SEVEN_KEYS = ("task_id", "state", "lease", "handoff_token", "package",
              "authoritative", "commit")


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-claim-home-")
    root = Path(tempfile.mkdtemp(prefix="t28-claim-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    make_account(ORCH_AGENT_USER, "orch-pass-1")
    make_account(ORCH_SPEC_USER, "orch-pass-2")
    app = create_app(str(bound))
    client = TestClient(app)
    anonymous = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = bearer(token)

    ready_task = make_task(bound, aidev, "t28-claim-ready", state="Ready")
    draft_task = make_task(bound, aidev, "t28-claim-draft", state="Draft")

    # 探针 1：匿名 401（未变）。
    response = anonymous.post(f"/api/tasks/{ready_task}/claims", json={})
    if response.status_code != 401:
        failures.append(f"匿名 claims 应 401，实际 {response.status_code}")

    # 探针 2/3：编排账号 403 + 零副作用。
    for label, user, password, task_id, state_expected in (
        ("agent-* 编排账号 claim Ready", ORCH_AGENT_USER, "orch-pass-1", ready_task, "Ready"),
        ("spec-* 编排账号 claim Draft", ORCH_SPEC_USER, "orch-pass-2", draft_task, "Draft"),
    ):
        before = (events_line_count(bound, aidev),
                  dict(task_metadata(bound, task_id)), git_head(bound))
        orch_token = login_token(client, user, password)
        if not orch_token:
            return report(False, [f"夹具编排账号 {user} 登录失败"], started, stage="fixture")
        response = claim_task(client, bearer(orch_token), task_id)
        error_code = ((response.json() or {}).get("error") or {}).get("code")
        if not bool(response.status_code == 403 and error_code == "authz.claim_human_only"):
            failures.append(f"{label} 应 403 authz.claim_human_only，实际 "
                            f"{response.status_code} {error_code}")
        after = (events_line_count(bound, aidev),
                 dict(task_metadata(bound, task_id)), git_head(bound))
        if after != before:
            failures.append(f"{label} 拒绝后账本有副作用：events {before[0]}→{after[0]}、"
                            f"state {before[1].get('state')}→{after[1].get('state')}、"
                            f"HEAD {before[2][:8]}→{after[2][:8]}")

    # 探针 4：人本人 claim Ready → 200 + sigt 对账 + 七键。
    response = claim_task(client, headers, ready_task)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"人本人 claim Ready 应 200：{response.status_code} {response.text[:200]}")
    else:
        result = response.json()["result"]
        for key in SEVEN_KEYS:
            if key not in result:
                failures.append(f"响应缺键 {key}")
        sigt = result.get("handoff_token")
        parsed = authn.parse_sigt(sigt) if isinstance(sigt, str) else None
        if parsed is None:
            failures.append("handoff_token 不可解析")
        else:
            payload = parsed["payload"]
            if payload.get("actor") != OPERATOR_USER:
                failures.append(f"sigt actor 应={OPERATOR_USER}，实际 {payload.get('actor')}")
            if payload.get("task") != ready_task:
                failures.append("sigt task 与所 claim 任务不符")
            if payload.get("repo") != "project-t28-fixture":
                failures.append(f"sigt repo 应=project-t28-fixture，实际 {payload.get('repo')}")
        if result.get("authoritative") is not True:
            failures.append("authoritative 应为 True")

    # 探针 5：人本人 claim Draft（T6 预冻结保留面）。
    response = claim_task(client, headers, draft_task)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"人本人 claim Draft 应 200：{response.status_code} {response.text[:200]}")
    elif not response.json()["result"].get("handoff_token"):
        failures.append("人本人 claim Draft 响应缺 handoff_token")

    # 探针 6：PAT（需求起草 scope）打 claims → 403 pat_scope_denied。
    pat = authn.mint_pat(OPERATOR_USER, ["requirement:create"], OPERATOR_USER,
                         datetime.now(timezone.utc) + timedelta(hours=1))
    authn.register_pat(OPERATOR_USER, "t28-probe", ["requirement:create"], OPERATOR_USER, "24h", pat)
    response = claim_task(client, bearer(pat), ready_task)
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.pat_scope_denied"):
        failures.append(f"PAT 打 claims 应 403 authz.pat_scope_denied，实际 "
                        f"{response.status_code} {error_code}")

    return report(not failures, failures, started, stage="assert", case="case-claim-human-only")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # 意外异常按 §2.4 归 fixture 失败
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
