"""case-docs-whitelist：AC-06——hints/设计稿白名单文档带版本更新（规格目标红）。

in-proc TestClient（私有 HOME + 临时绑定仓，仓内含 hints.md 与 design/迭代0-夹具.md）。
探针全集：
  1. GET /api/docs/hints.md 与 /api/docs/design/迭代0-夹具.md → 200，
     result.name/sha256/content 与状态仓现行字节一致；
  2. POST /api/docs/hints.md（base_sha256=现行）→ 200：LF 落盘、状态仓 commit 留痕
     （HEAD 前进、末笔提交含 hints.md）、响应 {name,sha256,commit} 与新字节一致；
  3. 并发覆盖防护：stale base_sha256 → 409 doc.version_conflict，盘字节与 HEAD 均不变；
  4. base_sha256 缺省（null）= 仅创建：design/新稿-t23.md 创建 200，重复创建 409；
  5. 白名单边界：project.json / requirements/... / design/子目录/文件 → 404
     doc.not_found；%2E%2E 穿越与空名 → 400 doc.invalid_name——不开放任意状态仓写；
  6. 匿名 → 401；sigt → 403；
  7. 审计：成功落盘恰好 2 条 update-doc（actor=操作 operator，source="api"），
     被拒探针零审计。
基线红：端点不存在（带凭据 404），探针 1-5、7 失败理由即缺失能力本身。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-docs-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import (  # noqa: E402
    PROJECT_ID, bearer, git, load_aidev, login_token, make_bound_repo, make_operator,
    make_ready_task, report, sha256_bytes,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t23-docs-")
    bound = make_bound_repo(Path(temporary.name))
    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    anonymous = TestClient(app)  # 无 cookie 会话的匿名探针客户端
    token = login_token(client, "op-t23", "op-t23-pass")
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    task_id = make_ready_task(bound, aidev)
    sigt = authn.mint_sigt(task_id, "agent-t23", PROJECT_ID)

    def expect(label, response, status, code=None):
        if not bool(response.status_code == status):
            failures.append(f"{label} 应 HTTP {status}，实际 {response.status_code}：{response.text[:200]}")
            return None
        try:
            document = response.json()
        except ValueError:
            failures.append(f"{label} 响应不是 JSON")
            return None
        if code is not None:
            actual = ((document.get("error") or {}).get("code"))
            if not bool(document.get("ok") is False and actual == code):
                failures.append(f"{label} 错误码应 {code}，实际 {actual}：{str(document)[:200]}")
        return document

    # 1. 读面：hints.md 与中文名设计稿逐字节一致。
    hints_disk = (bound / "hints.md").read_bytes()
    document = expect("GET hints.md", client.get("/api/docs/hints.md", headers=bearer(token)), 200)
    if document is not None:
        result = document.get("result") or {}
        if not bool(result.get("name") == "hints.md"
                    and result.get("sha256") == sha256_bytes(hints_disk)
                    and result.get("content") == hints_disk.decode("utf-8")):
            failures.append(f"GET hints.md 与盘字节不符：{str(result)[:200]}")
    design_disk = (bound / "design" / "迭代0-夹具.md").read_bytes()
    document = expect("GET design 设计稿", client.get("/api/docs/design/迭代0-夹具.md", headers=bearer(token)), 200)
    if document is not None:
        result = document.get("result") or {}
        if not bool(result.get("sha256") == sha256_bytes(design_disk)
                    and result.get("content") == design_disk.decode("utf-8")):
            failures.append(f"GET design 设计稿与盘字节不符：{str(result)[:200]}")

    # 2. 带版本更新：LF 落盘 + commit 留痕 + 响应一致。
    new_content = "# t23 夹具 hints\n\n- 夹具经验行\n- 远程更新行\n"
    new_bytes = new_content.encode("utf-8")
    head_before = git(bound, "rev-parse", "HEAD").stdout.strip()
    document = expect("POST hints.md 更新",
                      client.post("/api/docs/hints.md",
                                  json={"base_sha256": sha256_bytes(hints_disk), "content": new_content},
                                  headers=bearer(token)), 200)
    head_after = git(bound, "rev-parse", "HEAD").stdout.strip()
    if document is not None:
        result = document.get("result") or {}
        if not bool(result.get("name") == "hints.md" and result.get("sha256") == sha256_bytes(new_bytes)
                    and isinstance(result.get("commit"), str) and result.get("commit")):
            failures.append(f"POST hints.md 响应不符（name/sha256/commit）：{str(result)[:200]}")
    if not bool((bound / "hints.md").read_bytes() == new_bytes):
        failures.append("POST hints.md 后盘字节与新内容（LF）不符")
    if not bool(head_after != head_before):
        failures.append("POST hints.md 后状态仓 HEAD 未前进（缺 commit 留痕）")
    last_files = git(bound, "log", "-1", "--pretty=format:", "--name-only").stdout
    if not bool("hints.md" in last_files):
        failures.append(f"POST hints.md 末笔提交未含 hints.md：{last_files[:160]}")

    # 3. 并发覆盖防护：stale base → 409 零副作用。
    stale = expect("stale base 更新", client.post("/api/docs/hints.md",
                                                  json={"base_sha256": sha256_bytes(hints_disk),
                                                        "content": "# 并发覆盖\n"},
                                                  headers=bearer(token)), 409, "doc.version_conflict")
    if stale is not None:
        if not bool((bound / "hints.md").read_bytes() == new_bytes):
            failures.append("stale base 被拒后盘字节被改动（非零副作用）")
        if not bool(git(bound, "rev-parse", "HEAD").stdout.strip() == head_after):
            failures.append("stale base 被拒后 HEAD 变动（非零副作用）")

    # 4. base 缺省=仅创建；重复创建 409。
    created_content = "# 新稿 t23\n"
    document = expect("创建新设计稿", client.post("/api/docs/design/新稿-t23.md",
                                                  json={"base_sha256": None, "content": created_content},
                                                  headers=bearer(token)), 200)
    if not bool((bound / "design" / "新稿-t23.md").is_file()
                and (bound / "design" / "新稿-t23.md").read_bytes() == created_content.encode("utf-8")):
        failures.append("创建新设计稿后盘字节不符")
    expect("重复创建", client.post("/api/docs/design/新稿-t23.md",
                                   json={"base_sha256": None, "content": "# 覆盖\n"},
                                   headers=bearer(token)), 409, "doc.version_conflict")

    # 5. 白名单边界：不开放任意状态仓写。
    expect("读 project.json", client.get("/api/docs/project.json", headers=bearer(token)),
           404, "doc.not_found")
    expect("读需求正文", client.get("/api/docs/requirements/remote-platform-usage/requirement.md",
                                    headers=bearer(token)), 404, "doc.not_found")
    expect("读多级设计稿", client.get("/api/docs/design/sub/夹具.md", headers=bearer(token)),
           404, "doc.not_found")
    expect("写事件流水", client.post("/api/docs/events/events.jsonl",
                                     json={"base_sha256": None, "content": "{}\n"},
                                     headers=bearer(token)), 404, "doc.not_found")
    expect("穿越名", client.get("/api/docs/%2E%2E%2Fproject.json", headers=bearer(token)),
           400, "doc.invalid_name")
    expect("空名", client.get("/api/docs/", headers=bearer(token)), 400, "doc.invalid_name")

    # 6. 凭据族。
    expect("匿名读", anonymous.get("/api/docs/hints.md"), 401, "auth.required")
    expect("sigt 读", client.get("/api/docs/hints.md", headers={"Authorization": "sigt " + sigt}), 403)

    # 7. 审计：成功落盘恰好 2 条 update-doc；被拒探针零审计。
    audit_file = authn.audit_path()
    entries = []
    if audit_file.is_file():
        for line in audit_file.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    updates = [e for e in entries if e.get("action") == "update-doc"]
    if not bool(len(updates) == 2 and all(e.get("actor") == "op-t23" and e.get("source") == "api"
                                          for e in updates)):
        failures.append(f"审计 update-doc 应恰 2 条（actor=op-t23 source=api），实际 {updates}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
