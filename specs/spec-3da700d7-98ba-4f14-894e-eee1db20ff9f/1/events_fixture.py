"""T7 机测夹具：人读渲染覆盖事件集（每条 payload 取平台真实落账形态）。

覆盖集 = AC-01 人读渲染的机器验收对象；平台新增事件类型时在此补样例，
并同步 acceptance-card AC-01 与 case-caption-coverage 的 EXPECT_FRAGMENTS。
"""
import json

TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
TITLE = "T7 页面事件流人读渲染"
LEASE = {"claimed_at": "2026-11-10T06:46:21Z", "claimed_by": "agent-t6",
         "expires_at": "2026-11-11T06:46:21Z", "proposal_id": "proposal-p1"}

REPORT = {
    "implemented": "实现事件流人读渲染与时间线",
    "executed": [{"command": ["python", "case-caption-coverage.py"],
                  "output": "{\"ok\": true}"}],
    "not_executed": [],
    "deviations": [],
    "collaboration_requests": [],
}
EVIDENCE = [
    {"path": "evidence/coverage.log",
     "sha256": "3f2a19c0d8b14e67a9c25d1f06e83b54a1c7d9e20f5b6a3c8d14e72f9a06c31b"},
    {"path": "evidence/render-fields.log",
     "sha256": "9b1d4e72c3a58f06d21e94b7a5c30f8e6d2c49a15b7f03e86c4d29a7b51e83f0"},
]
VERIFY_DOC = {
    "verifier": "verifier-t1",
    "results": [
        {"criterion_id": "AC-01", "passed": True,
         "evidence": ["case-caption-coverage: exit 0"]},
        {"criterion_id": "AC-02", "passed": True,
         "evidence": ["case-render-fields: exit 0"]},
    ],
}


def ev(event_type, payload=None, before=None, after=None, actor="nfsnyy", obo=None):
    return {"event_id": "event-fixture", "event_type": event_type, "actor": actor,
            "on_behalf_of": obo or actor, "before": before, "after": after,
            "task_id": TASK, "project_id": "project-x", "proposal_id": None,
            "timestamp": "2026-11-10T07:22:25Z", "payload": payload or {}}


FIXTURE_EVENTS = [
    ev("task.initialized", {"spec_id": "spec-x"}),
    ev("repository.initialized", {"project": "signet"}),
    ev("specification.frozen", {"spec_id": "spec-x", "version": 1}),
    ev("specification.content_confirmed", {"spec_id": "spec-x", "version": 2, "sha256": "ab12"}),
    ev("specification.consistency_confirmed", {"spec_id": "spec-x", "version": 2,
                                               "contract_sha256": "cd34", "mapping_sha256": "ef56"}),
    ev("specification.refrozen", {"spec_id": "spec-x", "old_version": 2, "version": 3,
                                  "reason": "夹具断言修复"}, before="Ready", after="Ready"),
    ev("task.ready", {"spec_id": "spec-x", "version": 1}, before="Draft", after="Ready"),
    ev("task.claimed", {"lease": LEASE}, before="Ready", after="In Progress",
       actor="agent-t6", obo="agent-t6"),
    ev("lease.renewed", {"lease": LEASE, "previous_expires_at": "2026-11-10T06:46:21Z"},
       actor="agent-t6", obo="agent-t6"),
    ev("lease.expired", {"lease": LEASE}),
    ev("task.submitted", {"report": REPORT, "evidence": EVIDENCE},
       before="In Progress", after="Implemented", actor="agent-t6", obo="agent-t6"),
    ev("verification.initial", {"results": VERIFY_DOC, "executed": True,
                                "workspace_fingerprint": "cecd1e45"},
       actor="verifier-t1", obo="verifier-t1"),
    ev("verification.confirm", {"confirmed_by": "nfsnyy", "workspace_fingerprint": "cecd1e45"}),
    ev("task.verified", {}, before="Implemented", after="Verified"),
    ev("task.closed", {"decision": "accept"}, before="Verified", after="Done"),
    ev("task.shipped", {"commit_hash": "6580ddf3badc4708065d5f810639c769ea7e3dcf",
                        "via": "close --ship", "workspace_fingerprint": "cecd1e45"},
       before="Done", after="Done"),
    ev("task.rejected", {"category": "implementation", "reason": "机验三案未过"},
       before="Implemented", after="Ready"),
    ev("task.void", {"category": "input", "reason": "冻结件缺陷"}, before="Ready", after="Void"),
    ev("task.blocked", {"reason": "等待 operator sync", "evidence": ["status.log"]},
       before="In Progress", after="Blocked", actor="agent-t6", obo="agent-t6"),
    ev("proposal.rejected", {"operation": "claim", "code": "claim.not_ready",
                             "reason": "任务状态为 Void", "actor": "agent-t6"}),
    ev("enhancement.recorded", {"title": "refreeze 前 fixture 冒烟", "details": "详情"}),
    ev("discussion.opened", {"topic": "返场路径", "reason": "Void 后如何继续"}),
]

if __name__ == "__main__":
    print(json.dumps({"count": len(FIXTURE_EVENTS)}, ensure_ascii=False))
