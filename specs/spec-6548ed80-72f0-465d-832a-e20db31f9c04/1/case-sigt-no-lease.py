"""AC-02（safety-veto 提案）：sigt 无租约拒收（claim.not_claimed 类、零副作用）。

sigt 任务绑定（中间件 task_mismatch 先行），故"无租约"场景=出示自己任务的 sigt：
1. 任务 B：claim 取得 sigt_B → 夹具释放租约（lease=None，模拟 reject 后 Ready）→
   出示 sigt_B 应 403 claim.not_claimed + 零副作用（基线重 claim 200 → 红）。
2. 任务 D：claim 取得 sigt_D → 夹具置过期租约（未清收形态）→ 出示 sigt_D 应
   403 claim.not_claimed + 零副作用（基线重 claim 200 → 红）。
3. 保留面：任务 A 活跃租约出示 sigt_A → 仍 200 lease.renewed（+24h），
   不新增 task.claimed。
"""
import json
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, bearer, claim_task, events_line_count,
    last_events, load_aidev, login_token, make_bound_repo, make_operator,
    make_task, rehome_private_home, report, set_task_state, sigt_headers,
    task_metadata,
)


def _moment(delta_hours):
    return (datetime.now(timezone.utc) + timedelta(hours=delta_hours)).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-nolease-home-")
    root = Path(tempfile.mkdtemp(prefix="t28-nolease-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = bearer(token)

    # 任务 A：活跃租约保留面（真实 claim）。
    task_a = make_task(bound, aidev, "t28-nl-active", state="Ready")
    response = claim_task(client, headers, task_a)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"夹具 claim 任务 A 失败：{response.status_code} {response.text[:200]}"],
                      started, stage="fixture")
    sigt_a = response.json()["result"]["handoff_token"]

    # 探针 1：任务 B 释放租约后拒收（sigt_B 夹具直铸：仅验 HMAC/绑定/租约面）。
    task_b = make_task(bound, aidev, "t28-nl-released", state="Ready")
    sigt_b = authn.mint_sigt(task_b, OPERATOR_USER, "project-t28-fixture")
    set_task_state(bound, task_b, state="Ready", lease=None)
    before = (events_line_count(bound, aidev), dict(task_metadata(bound, task_b)))
    response = claim_task(client, sigt_headers(sigt_b), task_b, body={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "claim.not_claimed"):
        failures.append(f"释放租约后出示 sigt 应 403 claim.not_claimed，实际 "
                        f"{response.status_code} {error_code}")
    after = (events_line_count(bound, aidev), dict(task_metadata(bound, task_b)))
    if after != before:
        failures.append(f"拒收后账本有副作用：events {before[0]}→{after[0]}、"
                        f"state {before[1].get('state')}→{after[1].get('state')}、"
                        f"lease {before[1].get('lease')}→{after[1].get('lease')}")

    # 探针 2：任务 D 过期租约拒收（sigt_D 夹具直铸）。
    task_d = make_task(bound, aidev, "t28-nl-expired", state="Ready")
    sigt_d = authn.mint_sigt(task_d, OPERATOR_USER, "project-t28-fixture")
    set_task_state(bound, task_d, state="In Progress",
                   lease={"claimed_by": OPERATOR_USER, "claimed_at": _moment(-26),
                          "expires_at": _moment(-2), "proposal_id": None})
    before = (events_line_count(bound, aidev), dict(task_metadata(bound, task_d)))
    response = claim_task(client, sigt_headers(sigt_d), task_d, body={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "claim.not_claimed"):
        failures.append(f"过期租约出示 sigt 应 403 claim.not_claimed，实际 "
                        f"{response.status_code} {error_code}")
    after = (events_line_count(bound, aidev), dict(task_metadata(bound, task_d)))
    if after != before:
        failures.append(f"过期租约拒收后账本有副作用：events {before[0]}→{after[0]}、"
                        f"lease {before[1].get('lease')}→{after[1].get('lease')}")

    # 探针 3：活跃租约续期保留面。
    lease_before = dict(task_metadata(bound, task_a).get("lease") or {})
    events_before = events_line_count(bound, aidev)
    response = claim_task(client, sigt_headers(sigt_a), task_a, body={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"活跃租约续期应 200：{response.status_code} {response.text[:200]}")
    else:
        lease_after = dict(task_metadata(bound, task_a).get("lease") or {})
        if not lease_after.get("expires_at", "") > lease_before.get("expires_at", ""):
            failures.append("续期后 expires_at 未顺延")
        recent = last_events(bound, aidev, task_a, limit=3)
        types = [event.get("event_type") for event in recent]
        if "lease.renewed" not in types:
            failures.append(f"续期事件 lease.renewed 缺失：近事件 {types}")
        claimed_count = sum(1 for event in recent if event.get("event_type") == "task.claimed")
        if claimed_count != 1:
            failures.append(f"续期应不新增 task.claimed，近事件 claimed 数={claimed_count}")
        if events_line_count(bound, aidev) != events_before + 1:
            failures.append("续期应恰好新增 1 条事件")

    return report(not failures, failures, started, stage="assert", case="case-sigt-no-lease")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
