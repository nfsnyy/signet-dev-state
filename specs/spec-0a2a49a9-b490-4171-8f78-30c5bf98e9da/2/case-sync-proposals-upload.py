"""case-sync-proposals-upload：AC-08——sync 提案内容上传。

POST /api/sync {repo?: 逻辑 id, actor, push, proposals: [...]}：
  · claim 提案上传应用 → 任务 In Progress；重复提交同 proposal_id → duplicate:true 且不重复落事件；
  · submit 提案的证据字节随 multipart 文件上传（按文件名匹配），服务端不按 client 路径读证据；
  · 证据未随件 → 该提案拒收 submit.evidence_missing（整批其余提案不受影响）；
  · proposals 缺失 → 400 request.invalid；全程不读 client 工作区路径。
提案构造用 aidev.domain.proposal_base / read_task（平台代码经 SIGNET_PLATFORM_REPO env 定位——
目标形态自身示范）。起草态：现行 sync 只认 workspace 路径列表、无 proposals 概念 → 红=目标。
"""
import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, base_url, encode_multipart, login, platform_root,
                             ready_task, report_doc, request, sha256_bytes, state_repo, unique)

sys.path.insert(0, str(platform_root()))
from aidev.domain import proposal_base  # noqa: E402
from aidev.taskfile import read_task  # noqa: E402


def proposal_for(task_id, operation, parameters):
    metadata, _body = read_task(state_repo() / "tasks" / task_id / "task.md")
    return {
        "proposal_id": unique("proposal"),
        "task_id": task_id,
        "operation": operation,
        "actor": "t16-orch",
        "on_behalf_of": "t16-orch",
        "created_at": "2026-11-16T00:00:00.000Z",
        "base": proposal_base(metadata),
        "parameters": parameters,
        "workspace": None,
        "local_validation": {"result": "passed", "checked_at": "2026-11-16T00:00:00.000Z"},
    }


def sync_post(bearer, proposals, evidence_files=None):
    """sync 上传：无证据走 JSON，有证据走 multipart。"""
    if evidence_files:
        body, content_type = encode_multipart(
            {"actor": "t16-orch", "push": "false",
             "proposals": json.dumps(proposals, ensure_ascii=False)}, evidence_files)
    else:
        body = json.dumps({"actor": "t16-orch", "push": "false", "proposals": proposals},
                          ensure_ascii=False).encode("utf-8")
        content_type = "application/json"
    req = urllib.request.Request(
        base_url() + "/api/sync", data=body, method="POST",
        headers={"Content-Type": content_type, "Authorization": "Bearer " + bearer})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", errors="replace")
        try:
            return error.code, json.loads(raw)
        except ValueError:
            return error.code, {"unparsed": raw[:200]}


def main():
    checker = Checker()
    bearer = login()

    # 缺 proposals → 400 request.invalid
    status, payload = request("POST", "/api/sync", bearer=bearer,
                              fields={"actor": "t16-orch", "push": "false"})
    checker.expect(status == 400, f"缺 proposals 应 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "request.invalid", f"缺 proposals 应 request.invalid，实际 {code!r}", payload)

    # claim 提案：应用 + 幂等重放
    task_claim, _card = ready_task(bearer, unique("t16 sync claim 夹具"))
    claim_proposal = proposal_for(task_claim, "claim", {})
    status, payload = sync_post(bearer, [claim_proposal])
    checker.expect(status == 200 and payload.get("ok"), f"sync 应用 claim 提案应 200，实际 {status}", payload)
    results = (payload.get("result") or {}).get("results") or []
    checker.expect(any(r.get("proposal_id") == claim_proposal["proposal_id"] and r.get("accepted")
                       for r in results), "claim 提案应被接受", results)
    status, payload = request("GET", f"/api/tasks/{task_claim}")
    checker.expect(payload.get("result", {}).get("state") == "In Progress",
                   "sync 后任务应 In Progress", payload.get("result", {}).get("state"))

    status, payload = sync_post(bearer, [claim_proposal])
    checker.expect(status == 200 and payload.get("ok"), f"幂等重放应 200，实际 {status}", payload)
    results = (payload.get("result") or {}).get("results") or []
    dup = [r for r in results if r.get("proposal_id") == claim_proposal["proposal_id"]]
    checker.expect(bool(dup) and dup[0].get("duplicate") is True, "重放应标记 duplicate:true", dup)

    # submit 提案：先编排 claim（In Progress + 租约），提案基线与当前态一致，证据随件上传
    task_submit, _card2 = ready_task(bearer, unique("t16 sync submit 夹具"))
    status, payload = request("POST", f"/api/tasks/{task_submit}/claims", bearer=bearer, fields={})
    checker.expect(status == 200 and payload.get("ok"), f"编排 claim 失败: {payload}")
    evidence_bytes = b"t16 sync evidence\n"
    submit_proposal = proposal_for(task_submit, "submit", {
        "report": report_doc(),
        "evidence": [{"path": "t16-sync-evidence.txt", "sha256": sha256_bytes(evidence_bytes),
                      "size": len(evidence_bytes)}],
    })
    status, payload = sync_post(bearer, [submit_proposal],
                                evidence_files=[("evidence", "t16-sync-evidence.txt", evidence_bytes)])
    checker.expect(status == 200 and payload.get("ok"), f"sync 应用 submit 提案应 200，实际 {status}", payload)
    status, payload = request("GET", f"/api/tasks/{task_submit}")
    checker.expect(payload.get("result", {}).get("state") == "Implemented",
                   "sync submit 后任务应 Implemented", payload.get("result", {}).get("state"))
    landed = state_repo() / "tasks" / task_submit / "evidence" / "t16-sync-evidence.txt"
    checker.expect(landed.is_file() and landed.read_bytes() == evidence_bytes,
                   "证据应随件落仓且字节一致", None)

    # 证据未随件 → 该提案拒收 submit.evidence_missing，任务状态不变
    task_missing, _card3 = ready_task(bearer, unique("t16 sync missing-evidence 夹具"))
    status, payload = request("POST", f"/api/tasks/{task_missing}/claims", bearer=bearer, fields={})
    checker.expect(status == 200 and payload.get("ok"), f"编排 claim 失败: {payload}")
    missing_proposal = proposal_for(task_missing, "submit", {
        "report": report_doc(),
        "evidence": [{"path": "ghost-not-uploaded.txt", "sha256": sha256_bytes(b"x"), "size": 1}],
    })
    status, payload = sync_post(bearer, [missing_proposal])
    checker.expect(status == 200 and payload.get("ok"), f"缺证据批次整体应受理（单提案拒收），实际 {status}", payload)
    results = (payload.get("result") or {}).get("results") or []
    rejected = [r for r in results if r.get("proposal_id") == missing_proposal["proposal_id"]]
    checker.expect(bool(rejected) and rejected[0].get("accepted") is False
                   and rejected[0].get("code") == "submit.evidence_missing",
                   "缺证据提案应拒收 submit.evidence_missing", rejected)
    status, payload = request("GET", f"/api/tasks/{task_missing}")
    checker.expect(payload.get("result", {}).get("state") == "In Progress",
                   "被拒提案不应改变任务状态", payload.get("result", {}).get("state"))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
