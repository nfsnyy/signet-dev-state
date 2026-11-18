"""case-credentials-issue：AC-10 平台 API PAT 项目级签发（must，目标形态，起草红/实现绿）。

平台 API PAT 只携带 project_id + 现有操作 scope，不携带 Git 权限、无 repo_kind（凭据模型
三族分离：API PAT / 服务端 Git 凭据 / agent Git 凭据，AC-19）。

探针：
  1. POST /api/pats 必填 project_id：缺 project_id → 400 project.required（钉名保持）；
  2. 未知项目 → 404 project.not_found；停用项目 → 409 project.disabled；
  3. 成功：响应恰七键 pat_id/label/obo/scope/project_id/expires_at/token（无 repo_kind）；
     完整令牌仅当次回显（GET /api/pats 列表与项目 credentials 列表均不含 token 字段值）；
  4. pat.issued 事件落**该凭据所属项目**状态仓：经 sink 克隆断言 payload 恰六键
     pat_id/label/obo/scope/expires_at/project_id 且 project_id 正确；
  5. 服务端只存散列与元数据（存储直读，不以列表不回显代替）：pats.json 记录含
     token_sha256=sha256(完整令牌) 与 project_id 元数据（无 repo_kind），完整令牌串不得
     出现于存储文件字节。
"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_issue_pat, api_project_credentials, api_project_disable,
    api_register, Checker, clone_remote, login, request, unique,
)

ISSUED_KEYS = {"pat_id", "label", "obo", "scope", "expires_at", "project_id", "token"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("cred-state.git")
        code = repos.make_bare("cred-code.git")
        status, payload = api_register(bearer, unique("t17-cred"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)

        # 1) 缺 project_id（scope 为现有操作数组语义，project_id 必填）
        status, payload = request("POST", "/api/pats", bearer=bearer,
                                  fields={"label": unique("t17-cred"),
                                          "scope": ["requirement:create"], "expires_in": "24h"})
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == "project.required",
                       "缺 project_id 应 400 project.required",
                       actual={"status": status, "payload": payload})

        # 2) 未知项目 / 停用项目
        status, payload = api_issue_pat(bearer, unique("t17-cred"), "project-0000deadbeef")
        checker.expect(status == 404 and (payload.get("error") or {}).get("code") == "project.not_found",
                       "未知项目签发应 404 project.not_found",
                       actual={"status": status, "payload": payload})
        status, payload = api_project_disable(bearer, pid)
        checker.expect(status == 200, "停用应成功（夹具准备）", actual=payload)
        status, payload = api_issue_pat(bearer, unique("t17-cred"), pid)
        checker.expect(status == 409 and (payload.get("error") or {}).get("code") == "project.disabled",
                       "停用项目签发应 409 project.disabled",
                       actual={"status": status, "payload": payload})
        request("POST", f"/api/projects/{pid}/enable", bearer=bearer, fields={})

        # 3) 成功签发：响应恰七键（无 repo_kind）、令牌当次唯一回显
        status, payload = api_issue_pat(bearer, unique("t17-cred-main"), pid)
        result = (payload.get("result") or {})
        checker.expect(status == 200 and payload.get("ok") is True,
                       "签发应 200", actual={"status": status, "payload": payload})
        checker.expect(set(result.keys()) == ISSUED_KEYS,
                       "响应应恰七键（无 repo_kind）", actual=sorted(result.keys()))
        checker.expect(result.get("project_id") == pid,
                       "应回显 project_id", actual=result.get("project_id"))
        token = str(result.get("token") or "")
        checker.expect(bool(token.startswith("pat-")),
                       "应回显完整令牌（当次唯一）", actual=result.get("token"))

        # 令牌不在任何列表回显
        status, payload = request("GET", "/api/pats", bearer=bearer)
        pats = (payload.get("result") or {}).get("pats") or []
        leaked = [p for p in pats if any(str(v) == token for v in p.values())]
        checker.expect(not leaked, "GET /api/pats 不得回显完整令牌", actual=pats)
        status, payload = api_project_credentials(bearer, pid)
        creds = (payload.get("result") or {}).get("credentials") or []
        leaked2 = [c for c in creds if any(str(v) == token for v in c.values())]
        checker.expect(not leaked2, "credentials 列表不得回显完整令牌", actual=creds)

        # 4) pat.issued 事件落项目状态仓（sink 克隆断言六键）
        with tempfile.TemporaryDirectory(prefix="aidev-t17-cred-") as tmp:
            work = clone_remote(state, "probe", tmp)
            events_path = work / "events" / "events.jsonl"
            checker.expect(events_path.is_file(), "项目远端应有 events.jsonl", actual=None)
            if events_path.is_file():
                issued = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines()
                          if ln.strip() and json.loads(ln).get("event_type") == "pat.issued"]
                matched = [e for e in issued
                           if (e.get("payload") or {}).get("pat_id") == result.get("pat_id")]
                checker.expect(bool(matched), "远端应有本凭据的 pat.issued 事件", actual=len(issued))
                for event in matched:
                    payload_keys = set((event.get("payload") or {}).keys())
                    checker.expect(payload_keys == {"pat_id", "label", "obo", "scope", "expires_at",
                                                    "project_id"},
                                   "pat.issued payload 应恰六键（无 repo_kind）", actual=sorted(payload_keys))
                    checker.expect((event.get("payload") or {}).get("project_id") == pid,
                                   "issued 事件 project_id 应正确", actual=event.get("payload"))
        # 5) 存储散列断言：服务端只存散列与 project_id 元数据（不以列表不回显代替存储检查）
        pats_store = Path(os.environ["USERPROFILE"]) / ".signet" / "pats.json"
        checker.expect(pats_store.is_file(), "服务端 pats.json 应存在", actual=str(pats_store))
        if pats_store.is_file():
            raw = pats_store.read_bytes()
            checker.expect(token.encode() not in raw,
                           "完整令牌串不得出现于服务端存储字节", actual=None)
            store = json.loads(raw.decode("utf-8"))
            record = store.get(result.get("pat_id")) or {}
            checker.expect(record.get("token_sha256") == hashlib.sha256(token.encode()).hexdigest(),
                           "存储记录 token_sha256 应=sha256(完整令牌)",
                           actual={k: record.get(k) for k in ("token_sha256", "project_id")})
            checker.expect(record.get("project_id") == pid,
                           "存储记录应含 project_id 元数据（无 repo_kind）",
                           actual={k: record.get(k) for k in ("project_id", "repo_kind")})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
