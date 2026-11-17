"""case-repo-id-reject：AC-01——repo 路径形态拒绝（变更面全端点）。

路径形态 repo（盘符/POSIX 绝对/相对）打 16 路 operator 面端点 → 一律 400 且
error.code 恰为 repo.invalid_identifier；零副作用抽查：夹具任务状态与事件数不变。
起草态：现行 resolve_repo 采用可用路径仓/透传 → 端点多返回 200/404 而非该码（红=目标）。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_init_task, login, read_events, request, unique)

PATH_REPOS = [r"C:\no-such-state-repo", "/no/such/state/repo", "some/relative/repo", "..\\escape\\repo"]


def expect_rejected(checker, label, status, payload):
    checker.expect(status == 400, f"{label}: 期望 400，实际 {status}", payload)
    code = (payload or {}).get("error", {}).get("code") if isinstance(payload, dict) else None
    checker.expect(code == "repo.invalid_identifier", f"{label}: 期望 repo.invalid_identifier，实际 {code!r}", payload)


def main():
    checker = Checker()
    bearer = login()
    fixture = api_init_task(bearer, unique("t16 repo-id-reject 夹具"))
    before_states = {fixture: "Draft"}
    events_before = len(read_events())

    for repo in PATH_REPOS:
        suffix = repo.replace("\\", "_").replace("/", "_").replace(":", "")[:18]
        # GET 查询参数面（携带编排凭据——匿名 401 是守卫语义、非本探针对象）
        status, payload = request("GET", f"/api/tasks/{fixture}/events?repo={repo}", bearer=bearer)
        expect_rejected(checker, f"events?repo={suffix}", status, payload)
        status, payload = request("GET", f"/api/inbox?repo={repo}", bearer=bearer)
        expect_rejected(checker, f"inbox?repo={suffix}", status, payload)
        if repo != PATH_REPOS[0]:
            continue
        # JSON body 面
        for verb, path, body in [
            ("init-task", "/api/tasks", {"repo": repo, "title": unique("t16 x"), "requirement": "t16-fixture"}),
            ("init-repository", "/api/repositories", {"repo": repo, "actor": "t16-orch"}),
            ("reject", f"/api/tasks/{fixture}/reject", {"repo": repo, "category": "implementation", "reason": "t16 probe", "actor": "t16-orch"}),
            ("close", f"/api/tasks/{fixture}/close", {"repo": repo, "decision": "accept", "actor": "t16-orch"}),
            ("ship", f"/api/tasks/{fixture}/ship", {"repo": repo, "commit_hash": "deadbeef"}),
            ("void", f"/api/tasks/{fixture}/void", {"repo": repo, "reason": "cancel", "actor": "t16-orch"}),
            ("adjudication", f"/api/tasks/{fixture}/adjudication", {"repo": repo, "category": "implementation", "reason": "t16 probe", "actor": "t16-orch"}),
            ("sync", "/api/sync", {"repo": repo, "workspace": [], "actor": "t16-orch"}),
        ]:
            status, payload = request("POST", path, bearer=bearer, fields=body)
            expect_rejected(checker, f"{verb} repo={suffix}", status, payload)
        # multipart 表单面（三件套最小集：摘要字段与文件齐全，repo 为路径形态）
        fields = {"repo": repo, "h1_actor": "t16-h1", "h2_actor": "t16-h2",
                  "card_sha256": "0" * 64, "contract_sha256": "0" * 64, "mapping_sha256": "0" * 64}
        files = [("card", "acceptance-card.json", b"{}"), ("contract", "contract.json", b"{}"),
                 ("mapping", "mapping.json", b"{}")]
        status, payload = request("POST", f"/api/tasks/{fixture}/freeze", bearer=bearer, fields=fields, files=files)
        expect_rejected(checker, f"freeze repo={suffix}", status, payload)
        status, payload = request("POST", f"/api/tasks/{fixture}/refreeze", bearer=bearer,
                                  fields={**fields, "reason": "t16 probe"}, files=files)
        expect_rejected(checker, f"refreeze repo={suffix}", status, payload)
        status, payload = request("POST", f"/api/tasks/{fixture}/verify", bearer=bearer,
                                  fields={"repo": repo, "verifier": "t16-v", "confirmed_by": "t16-c",
                                          "execute": "false", "push": "false"})
        expect_rejected(checker, f"verify repo={suffix}", status, payload)
        status, payload = request("POST", "/api/vetoes", bearer=bearer,
                                  fields={"repo": repo, "actor": "t16-orch", "propose": "true",
                                          "task_id": fixture, "asset_manifest": "[]"},
                                  files=files)
        expect_rejected(checker, f"veto-propose repo={suffix}", status, payload)

    # 零副作用抽查：夹具任务状态未变、无新事件
    status, payload = request("GET", f"/api/tasks/{fixture}")
    checker.expect(status == 200 and payload.get("result", {}).get("state") == before_states[fixture],
                   f"零副作用：夹具任务应保持 Draft，实际 {payload.get('result', {}).get('state')}", payload)
    checker.expect(len(read_events()) == events_before, "零副作用：事件数不应增加",
                   {"before": events_before, "after": len(read_events())})
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
