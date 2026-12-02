"""AC-02（#78）：sync duplicate 守卫收窄——历史拒绝事件不再占用 processed，
被拒提案在窗口条件满足后可补收（重估），已受理提案幂等语义不回退。

债务（T32 close 实证，提案 c025873e）：_synchronize_core 的 processed 集合=
任何携带 proposal_id 的既有事件——修门（#74 形态 A'）前的拒绝事件使旧提案
永远 duplicate 不可补收（实证两次 sync 均 duplicate、零新事件）。

探针（in-proc + 真 sync 通道 service.synchronize_uploaded；案级绑定仓真实写、
随案即弃）：
D1（目标红/修后绿）：claim → 登记 enhancement P（base=In Progress）→ 任务被
   block（Blocked）→ sync#1 拒收（enhancement.invalid_state，拒绝事件携
   proposal_id 落账）→ 窗口恢复（In Progress）→ sync#2 同一 P → 必须受理
   （accepted=True + enhancement.recorded 事件落账）〔基线红=duplicate〕。
D2（守护，基线即绿）：已受理提案重 sync → duplicate=True 且零新事件
   （幂等语义不回退）。
D3（防过度受理守护，目标红）：Blocked 任务 + 伪造 base=In Progress 提案 →
   sync#1 拒收 → sync#2 同一提案 → 仍拒收（accepted=False，不得 duplicate
   也不得受理）〔基线红=duplicate〕——拒绝事件不占 processed 后，重估必须
   仍按现态拒收，不得放宽为受理。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    AGENT_LABEL, OPERATOR_PASSWORD, OPERATOR_USER, bearer, fixture_fail,
    land_workspace, load_aidev, login_token, make_account, make_bound_repo,
    make_task, read_task_meta, rehome_private_home, report, set_task_state,
    write_task_meta,
)


def _sync(aidev, bound, proposals, actor=OPERATOR_USER):
    from aidev.service.sync import synchronize_uploaded
    return synchronize_uploaded(str(bound), proposals, {}, actor)


def _result_for(sync_result, proposal_id):
    for item in sync_result.get("results", []):
        if item.get("proposal_id") == proposal_id:
            return item
    return None


def _register_enhancement(bound, task_id, workspace, title, created_at):
    from aidev.service import submissions
    result = submissions.enhancement(str(workspace), OPERATOR_USER, AGENT_LABEL, title, "t33-resync details")
    proposal_path = workspace / "outbox" / f"{result['proposal_id']}.json"
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    proposal["created_at"] = created_at
    return proposal


def _forged_enhancement(task_id, title, created_at):
    return {
        "proposal_id": f"proposal-t33-forged-{task_id[:13]}-{title}", "task_id": task_id,
        "operation": "enhancement", "actor": OPERATOR_USER, "on_behalf_of": AGENT_LABEL,
        "created_at": created_at,
        "base": {"state": "In Progress", "spec_pin": None, "updated_at": "forge-window"},
        "parameters": {"title": title, "details": "forged base window probe"},
    }


def _block_task(bound, task_id):
    from aidev import domain
    metadata = read_task_meta(bound, task_id)
    _events, _outcome = domain.apply_block({
        "proposal_id": f"proposal-t33-block-{task_id[:13]}", "task_id": task_id,
        "actor": OPERATOR_USER, "on_behalf_of": AGENT_LABEL,
        "base": domain.proposal_base(metadata),
        "parameters": {"reason": "t33 resync fixture block",
                       "evidence": [{"path": "block-evidence.log", "sha256": "0" * 64}]},
    }, metadata)
    write_task_meta(bound, task_id, metadata)


def _events(bound):
    from aidev.domain import event_path
    from aidev.jsonio import read_jsonl
    return read_jsonl(event_path(bound))


def main():
    started = time.monotonic()
    case = "case-sync-rejected-resync"
    failures = []
    rehome_private_home("t33-resync-home-")
    root = Path(tempfile.mkdtemp(prefix="t33-resync-"))
    try:
        bound = make_bound_repo(root)
        aidev = load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    try:
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        client = TestClient(create_app(str(bound)))
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
        headers = bearer(token)

        def claim(task_id):
            response = client.post(f"/api/tasks/{task_id}/claims", headers=headers,
                                   json={"on_behalf_of": AGENT_LABEL})
            if not bool(response.status_code == 200 and response.json().get("ok") is True):
                raise RuntimeError(f"夹具 claim 失败：{response.status_code} {response.text[:200]}")

        # D1：拒绝事件不占 processed——窗口恢复后旧拒绝提案可补收（目标红）。
        task_a = make_task(bound, aidev, "t33-resync-main")
        claim(task_a)
        ws_a = root / "ws-a"
        land_workspace(bound, task_a, ws_a)
        proposal_p = _register_enhancement(bound, task_a, ws_a, "D1-rejected-then-accepted", "2026-12-01T00:00:01Z")
        if not bool(proposal_p.get("base", {}).get("state") == "In Progress"):
            return fixture_fail(f"夹具：登记提案 base.state 应为 In Progress，实际 {proposal_p.get('base')}", started, case)
        _block_task(bound, task_a)
        if not bool(read_task_meta(bound, task_a).get("state") == "Blocked"):
            return fixture_fail("夹具 block 后权威态非 Blocked", started, case)
        sync1 = _sync(aidev, bound, [proposal_p])
        d1_first = _result_for(sync1, proposal_p["proposal_id"])
        if not bool(d1_first and d1_first.get("accepted") is False
                    and d1_first.get("code") == "enhancement.invalid_state"):
            return fixture_fail(f"夹具 sync#1 应拒收（enhancement.invalid_state）：{d1_first}", started, case)
        rejection_events = [item for item in _events(bound)
                            if item.get("event_type") == "proposal.rejected"
                            and item.get("proposal_id") == proposal_p["proposal_id"]]
        if not bool(rejection_events):
            return fixture_fail("夹具：sync#1 拒绝事件未落账（proposal.rejected 缺席）", started, case)
        set_task_state(bound, task_a, state="In Progress")
        sync2 = _sync(aidev, bound, [proposal_p])
        d1_second = _result_for(sync2, proposal_p["proposal_id"])
        if not bool(d1_second and d1_second.get("accepted") is True):
            failures.append(
                f"D1 补收目标未达：窗口恢复后旧拒绝提案应受理，实际 {d1_second}"
                f"（duplicate=历史拒绝事件占用 processed 的债务形态）")
        recorded = [item for item in _events(bound)
                    if item.get("event_type") == "enhancement.recorded"
                    and item.get("proposal_id") == proposal_p["proposal_id"]]
        if not bool(recorded):
            failures.append("D1 补收后 enhancement.recorded 事件未落账")

        # D2：已受理提案重 sync → duplicate 幂等不回退（守护）。
        task_b = make_task(bound, aidev, "t33-resync-idempotent")
        claim(task_b)
        ws_b = root / "ws-b"
        land_workspace(bound, task_b, ws_b)
        proposal_q = _register_enhancement(bound, task_b, ws_b, "D2-accepted-idempotent", "2026-12-01T00:01:01Z")
        sync_q1 = _sync(aidev, bound, [proposal_q])
        d2_first = _result_for(sync_q1, proposal_q["proposal_id"])
        if not bool(d2_first and d2_first.get("accepted") is True):
            return fixture_fail(f"夹具 D2 sync#1 应受理：{d2_first}", started, case)
        events_before = len(_events(bound))
        sync_q2 = _sync(aidev, bound, [proposal_q])
        d2_second = _result_for(sync_q2, proposal_q["proposal_id"])
        if not bool(d2_second and d2_second.get("duplicate") is True
                    and d2_second.get("accepted") is None):
            failures.append(f"D2 幂等守护未达：已受理提案重 sync 应 duplicate，实际 {d2_second}")
        if not bool(len(_events(bound)) == events_before):
            failures.append("D2 幂等守护未达：duplicate 重 sync 产生了新事件")

        # D3：仍无效提案重 sync → 仍拒收（防过度受理守护，目标红）。
        task_c = make_task(bound, aidev, "t33-resync-still-invalid")
        claim(task_c)
        _block_task(bound, task_c)
        forged = _forged_enhancement(task_c, "D3", "2026-12-01T00:02:01Z")
        sync_f1 = _sync(aidev, bound, [forged])
        d3_first = _result_for(sync_f1, forged["proposal_id"])
        if not bool(d3_first and d3_first.get("accepted") is False):
            return fixture_fail(f"夹具 D3 sync#1 应拒收：{d3_first}", started, case)
        sync_f2 = _sync(aidev, bound, [forged])
        d3_second = _result_for(sync_f2, forged["proposal_id"])
        if not bool(d3_second and d3_second.get("accepted") is False
                    and d3_second.get("code") == "enhancement.invalid_state"
                    and d3_second.get("duplicate") is not True):
            failures.append(
                f"D3 重估守护未达：仍无效提案重 sync 应再次拒收（非 duplicate 非受理），"
                f"实际 {d3_second}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具执行异常：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
