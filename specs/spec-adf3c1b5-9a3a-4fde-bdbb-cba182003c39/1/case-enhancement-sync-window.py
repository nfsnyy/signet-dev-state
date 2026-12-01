"""AC-02（#74）：enhancement sync 时序门——sync 校验提案 base 态（登记时钉死的
在飞窗口）而非权威现态，且防滥用语义（提案对准在飞窗口）不回退。

债务场景（T25×4/T30 起草×5/T30 实现×1 连续实证）：agent 在 In Progress 窗口内
登记的提案（base.state=In Progress），operator submit 后 sync 撞
enhancement.invalid_state 拒收。

探针（in-proc TestClient + 真 sync 通道 service.synchronize_uploaded；案级绑定仓
真实写、随案即弃）：
M2（目标红/修后绿）：claim → 登记 enhancement（base=In Progress）→ sync#1 应用
   submit（权威态→Implemented）→ sync#2 补同步 enhancement 提案 → 必须 accepted。
M1（守护，基线即绿）：窗口内登记的 enhancement 在 In Progress 时 sync → accepted。
M3（防绕过守护，基线即绿）：从未 In Progress（Ready）任务 + 伪造 base.state=
   In Progress 提案 → 仍拒收（accepted 不得为 true）。
M4（防绕过守护，基线即绿）：In Progress 后被 block（Blocked 态）任务 + base.state=
   In Progress 提案 → 仍拒收。
M5（登记端门守护，基线即绿）：对 Implemented 任务再登记 enhancement →
   enhancement.invalid_state（登记端校验不回退）。
M6（载荷守护，基线即绿）：空 title 提案 → enhancement.invalid_payload。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    AGENT_LABEL, OPERATOR_PASSWORD, OPERATOR_USER, bearer, five_section_report,
    fixture_fail, land_workspace, load_aidev, make_account, make_bound_repo, make_task,
    read_task_meta, rehome_private_home, report, write_task_meta,
)

EVIDENCE_NAME = "case-sync-window-evidence.log"
EVIDENCE_BYTES = b"t32 sync window fixture evidence\n"


def _sync(aidev, bound, proposals, actor=OPERATOR_USER):
    """真 sync 通道：上传形态（无证据随件，enhancement 类无需证据字节）。"""
    from aidev.service.sync import synchronize_uploaded
    evidence_lookup = {}
    for proposal in proposals:
        for item in (proposal.get("parameters") or {}).get("evidence") or []:
            evidence_lookup[item["path"]] = EVIDENCE_BYTES
    return synchronize_uploaded(str(bound), proposals, evidence_lookup, actor)


def _submit_proposal(aidev, bound, task_id, created_at):
    from aidev import domain
    metadata = read_task_meta(bound, task_id)
    return {
        "proposal_id": f"proposal-t32-submit-{task_id[:13]}", "task_id": task_id,
        "operation": "submit", "actor": OPERATOR_USER, "on_behalf_of": AGENT_LABEL,
        "created_at": created_at,
        "base": domain.proposal_base(metadata),
        "parameters": {"report": five_section_report(),
                       "evidence": [{"path": EVIDENCE_NAME,
                                     "sha256": aidev_auth_digest()}]},
    }


def aidev_auth_digest():
    import hashlib
    return hashlib.sha256(EVIDENCE_BYTES).hexdigest()


def _register_enhancement(bound, task_id, workspace, title, created_at, actor=OPERATOR_USER):
    """经登记端写 outbox 提案（真实登记通道），返回提案 dict。"""
    from aidev.service import submissions
    result = submissions.enhancement(str(workspace), actor, AGENT_LABEL, title, "t32-sync-window details")
    proposal_path = workspace / "outbox" / f"{result['proposal_id']}.json"
    proposal = json.loads(proposal_path.read_text(encoding="utf-8"))
    proposal["created_at"] = created_at
    return proposal


def _forged_enhancement(task_id, title, created_at):
    return {
        "proposal_id": f"proposal-t32-forged-{task_id[:13]}-{title}", "task_id": task_id,
        "operation": "enhancement", "actor": OPERATOR_USER, "on_behalf_of": AGENT_LABEL,
        "created_at": created_at,
        "base": {"state": "In Progress", "spec_pin": None, "updated_at": "forge-window"},
        "parameters": {"title": title, "details": "forged base window probe"},
    }


def _result_for(sync_result, proposal_id):
    for item in sync_result.get("results", []):
        if item.get("proposal_id") == proposal_id:
            return item
    return None


def main():
    started = time.monotonic()
    case = "case-enhancement-sync-window"
    failures = []
    rehome_private_home("t32-sync-window-home-")
    root = Path(tempfile.mkdtemp(prefix="t32-sync-window-"))
    try:
        bound = make_bound_repo(root)
        aidev = load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    try:
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        app = create_app(str(bound))
        client = TestClient(app)
        from case_t32_common import login_token
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
        headers = bearer(token)

        # M2：债务场景全链。
        task_a = make_task(bound, aidev, "t32-window-main")
        response = client.post(f"/api/tasks/{task_a}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            return fixture_fail(f"夹具 claim 失败：{response.status_code} {response.text[:200]}", started, case)
        ws_a = root / "ws-a"
        land_workspace(bound, task_a, ws_a)
        proposal_e = _register_enhancement(bound, task_a, ws_a, "M2-inflight-idea", "2026-12-01T00:00:01Z")
        if not bool(proposal_e.get("base", {}).get("state") == "In Progress"):
            failures.append(f"M2 夹具：登记提案 base.state 应为 In Progress，实际 {proposal_e.get('base')}")
        proposal_s = _submit_proposal(aidev, bound, task_a, "2026-12-01T00:00:02Z")
        sync1 = _sync(aidev, bound, [proposal_s])
        submit_result = _result_for(sync1, proposal_s["proposal_id"])
        if not bool(submit_result and submit_result.get("accepted") is True):
            return fixture_fail(f"夹具 submit 未受理：{sync1}", started, case)
        if not bool(read_task_meta(bound, task_a).get("state") == "Implemented"):
            return fixture_fail("夹具 submit 后权威态非 Implemented", started, case)
        sync2 = _sync(aidev, bound, [proposal_e])
        m2 = _result_for(sync2, proposal_e["proposal_id"])
        if not bool(m2 and m2.get("accepted") is True):
            failures.append(f"M2 修门目标未达：窗口内登记、submit 后补 sync 的提案应受理，实际 {m2}")

        # M1：窗口内当场 sync（守护）。
        task_b = make_task(bound, aidev, "t32-window-inflight")
        response = client.post(f"/api/tasks/{task_b}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            return fixture_fail(f"夹具 claim(B) 失败：{response.status_code}", started, case)
        ws_b = root / "ws-b"
        land_workspace(bound, task_b, ws_b)
        proposal_e1 = _register_enhancement(bound, task_b, ws_b, "M1-inflight-idea", "2026-12-01T00:01:01Z")
        sync_m1 = _sync(aidev, bound, [proposal_e1])
        m1 = _result_for(sync_m1, proposal_e1["proposal_id"])
        if not bool(m1 and m1.get("accepted") is True):
            failures.append(f"M1 守护未达：在飞窗口内 sync 应受理，实际 {m1}")

        # M3：从未在飞（Ready）任务 + 伪造 base → 拒收（防绕过）。
        task_c = make_task(bound, aidev, "t32-window-never-ready")
        forged_c = _forged_enhancement(task_c, "M3", "2026-12-01T00:02:01Z")
        sync_m3 = _sync(aidev, bound, [forged_c])
        m3 = _result_for(sync_m3, forged_c["proposal_id"])
        if not bool(m3 and m3.get("accepted") is False):
            failures.append(f"M3 防绕过失守：Ready 任务伪造窗口提案被受理：{m3}")

        # M4：在飞后被 block（Blocked）→ 拒收（防绕过）。
        task_d = make_task(bound, aidev, "t32-window-blocked")
        response = client.post(f"/api/tasks/{task_d}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            return fixture_fail(f"夹具 claim(D) 失败：{response.status_code}", started, case)
        from aidev import domain
        metadata_d = read_task_meta(bound, task_d)
        _events, _outcome = domain.apply_block({
            "proposal_id": "proposal-t32-block-d", "task_id": task_d, "actor": OPERATOR_USER,
            "on_behalf_of": AGENT_LABEL, "base": domain.proposal_base(metadata_d),
            "parameters": {"reason": "M4 fixture block",
                           "evidence": [{"path": "m4-block-evidence.log",
                                         "sha256": "0" * 64}]},
        }, metadata_d)
        write_task_meta(bound, task_d, metadata_d)
        if not bool(read_task_meta(bound, task_d).get("state") == "Blocked"):
            return fixture_fail("夹具 block 后权威态非 Blocked", started, case)
        forged_d = _forged_enhancement(task_d, "M4", "2026-12-01T00:03:01Z")
        sync_m4 = _sync(aidev, bound, [forged_d])
        m4 = _result_for(sync_m4, forged_d["proposal_id"])
        if not bool(m4 and m4.get("accepted") is False):
            failures.append(f"M4 防绕过失守：Blocked 任务窗口提案被受理：{m4}")

        # M5：登记端门不回退（对已 Implemented 任务登记 → invalid_state）。
        from aidev.errors import PlatformError
        ws_a2 = root / "ws-a2"
        land_workspace(bound, task_a, ws_a2)
        try:
            from aidev.service import submissions
            submissions.enhancement(str(ws_a2), OPERATOR_USER, AGENT_LABEL, "M5-late-idea", "details")
            failures.append("M5 登记端门失守：Implemented 任务登记 enhancement 未拒")
        except PlatformError as error:
            if not bool(error.code == "enhancement.invalid_state"):
                failures.append(f"M5 错误码不符：{error.code}")

        # M6：空 title 提案 → invalid_payload（守护）。
        task_e = make_task(bound, aidev, "t32-window-payload")
        response = client.post(f"/api/tasks/{task_e}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            return fixture_fail(f"夹具 claim(E) 失败：{response.status_code}", started, case)
        empty_title = _forged_enhancement(task_e, "M6", "2026-12-01T00:04:01Z")
        empty_title["base"] = {"state": "In Progress", "spec_pin": None,
                               "updated_at": read_task_meta(bound, task_e).get("updated_at")}
        empty_title["parameters"] = {"title": "", "details": "x"}
        sync_m6 = _sync(aidev, bound, [empty_title])
        m6 = _result_for(sync_m6, empty_title["proposal_id"])
        if not bool(m6 and m6.get("accepted") is False and m6.get("code") == "enhancement.invalid_payload"):
            failures.append(f"M6 载荷守护未达：{m6}")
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
