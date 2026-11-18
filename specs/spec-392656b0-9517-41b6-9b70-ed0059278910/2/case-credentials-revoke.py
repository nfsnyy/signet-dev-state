"""case-credentials-revoke：AC-11 可吊销可审计（must，目标形态，起草红/实现绿）。

探针：
  1. 签发 A 项目 PAT → 吊销 → 该令牌对一切端点（读/写/A 项目/B 项目）立即 401
     auth.pat_revoked；
  2. pat.revoked 事件落 A 项目状态仓：payload 恰两键 pat_id/project_id（sink 克隆断言）；
  3. 吊销记录仍列于 A 项目 credentials（status=revoked）供审计；
  4. 同一用户跨项目持有凭据互不影响：吊销 A 的 PAT 后，B 项目 PAT 在其已授权需求端点仍 200
     （正对照不写「同项目 PAT 读任务一定 200」——PAT 无任务操作权限，任务读应为
     403 authz.pat_scope_denied，锚在 case-cross-project-denial）。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_issue_pat, api_project_credentials, api_register,
    api_revoke_pat, Checker, clone_remote, git, login, request, unique,
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        def reg(label):
            st = repos.make_bare(f"{label}-state.git")
            co = repos.make_bare(f"{label}-code.git")
            status, payload = api_register(bearer, unique(f"t17-{label}"), BareRepos.url(st), BareRepos.url(co))
            pid = (payload.get("result") or {}).get("project", {}).get("project_id")
            return pid, st

        pid_a, state_a = reg("revk-a")
        pid_b, _state_b = reg("revk-b")

        status, payload = api_issue_pat(bearer, unique("t17-revk-a"), pid_a)
        token_a = (payload.get("result") or {}).get("token")
        pat_a = (payload.get("result") or {}).get("pat_id")
        checker.expect(bool(token_a) and bool(pat_a), "A PAT 应签发成功", actual=payload)
        status, payload = api_issue_pat(bearer, unique("t17-revk-b"), pid_b)
        token_b = (payload.get("result") or {}).get("token")
        checker.expect(bool(token_b), "B PAT 应签发成功", actual=payload)

        # 吊销前正对照：A-PAT 在其已授权需求端点（create）应 200
        status, payload = request("POST", "/api/requirements", bearer=token_a,
                                  fields={"requirement_id": unique("t17-revk-ctl"), "title": "t17 revoke ctl",
                                          "body": "ctl\n", "entries": [{"id": "REQ-1", "text": "t17 吊销正对照"}],
                                          "repo": pid_a})
        checker.expect(status == 200, "吊销前 A-PAT 已授权需求端点应 200（正对照）",
                       actual={"status": status, "payload": payload})

        status, payload = api_revoke_pat(bearer, pat_a)
        checker.expect(status == 200 and (payload.get("result") or {}).get("status") == "revoked",
                       "吊销应 200 status=revoked", actual=payload)

        # 1) 吊销后立即 401（A 读、A 写、B 读三方向）
        for label, method, path in [
            ("A 读 A", "GET", f"/api/tasks?repo={pid_a}"),
            ("A 写 A", "POST", "/api/tasks"),
            ("A 读 B", "GET", f"/api/tasks?repo={pid_b}"),
        ]:
            fields = {"title": unique("t17-revk"), "requirement": "x", "repo": pid_a} if method == "POST" else None
            status, payload = request(method, path, bearer=token_a, fields=fields)
            checker.expect(status == 401 and (payload.get("error") or {}).get("code") == "auth.pat_revoked",
                           f"吊销后 {label} 应 401 auth.pat_revoked",
                           actual={"status": status, "payload": payload})

        # 2) pat.revoked 事件落 A 项目仓（恰两键）
        with tempfile.TemporaryDirectory(prefix="aidev-t17-revk-") as tmp:
            work = clone_remote(state_a, "probe", tmp)
            events_path = work / "events" / "events.jsonl"
            checker.expect(events_path.is_file(), "A 远端应有 events.jsonl", actual=None)
            if events_path.is_file():
                revoked = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines()
                           if ln.strip() and json.loads(ln).get("event_type") == "pat.revoked"]
                hit = [e for e in revoked if (e.get("payload") or {}).get("pat_id") == pat_a]
                checker.expect(bool(hit), "A 远端应有 pat.revoked 事件", actual=revoked)
                if hit:
                    checker.expect(set((hit[0].get("payload") or {}).keys()) == {"pat_id", "project_id"},
                                   "pat.revoked payload 应恰两键", actual=hit[0].get("payload"))
                    checker.expect((hit[0].get("payload") or {}).get("project_id") == pid_a,
                                   "pat.revoked project_id 应=A", actual=hit[0].get("payload"))

        # 3) 吊销记录仍可审计
        status, payload = api_project_credentials(bearer, pid_a)
        creds = (payload.get("result") or {}).get("credentials") or []
        revoked_record = [c for c in creds if c.get("pat_id") == pat_a and c.get("status") == "revoked"]
        checker.expect(bool(revoked_record), "credentials 应含 status=revoked 记录", actual=creds)

        # 4) B 项目 PAT 不受影响（正对照=同项目已授权需求端点 200）
        status, payload = request("POST", "/api/requirements", bearer=token_b,
                                  fields={"requirement_id": unique("t17-revk-ctlb"), "title": "t17 revoke ctl b",
                                          "body": "ctl\n", "entries": [{"id": "REQ-1", "text": "t17 互不影响正对照"}],
                                          "repo": pid_b})
        checker.expect(status == 200, "B-PAT 已授权需求端点仍应 200（互不影响）",
                       actual={"status": status, "payload": payload})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
