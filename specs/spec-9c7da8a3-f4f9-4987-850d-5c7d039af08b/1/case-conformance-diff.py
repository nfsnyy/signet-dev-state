"""case-conformance-diff：verify conformance 阶段 diff 语义（AC-02/REQ-2，规格目标红）。

对账入口钉名：aidev.conformance.check_contract(interfaces, surface, repository=None)
  → finding 字典列表（空 = 全合）。surface=ASGI app（in-proc）或 base URL；
  repository=状态仓路径（事件对账用，None 时事件项跳过）。
in-proc 构造 stub ASGI 活体面（凭据族按请求形态分流，与中间件同优先级：
Authorization 优先，其次会话 cookie）：
  无 Authorization 且无 cookie → anonymous；"sigt " 前缀 → sigt；
  "Bearer " 前缀 → user_token；Cookie signet_session=… → session_cookie。
钉扎断言——
  全合面 → findings == []；
  缺字段 → c8.conformance_field_missing（含 declaration_id/field）；
  多字段 → c8.conformance_field_unexpected；
  类型漂移 → c8.conformance_type_drift（含 field/期望/实际类型）；
  状态码 ∉ 声明集合（允许位不变）→ c8.conformance_status_mismatch（含
    credential_family/expected/actual）；
  允许/拒绝位反转 → c8.conformance_auth_mismatch；
  表单字段不符（stub 页面删字段/加字段/改类型）→ 同组字段级错误码且指向
    表单声明 id 与字段；
  事件 payload 不符 → 字段级错误码（repository 内 events.jsonl 该类型
    全量校验）；该类型零事件 → 该项零输出跳过；
  interfaces 为 None → 零输出跳过（findings == []，且不产生任何记录）。
本用例起草期对现行平台为规格目标红：aidev.conformance 模块尚不存在
（ImportError 即红态理由，入 submit 报告）。
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

ERROR_DECL = {
    "type": "object",
    "required": ["ok", "error"],
    "properties": {
        "ok": {"const": False},
        "error": {"type": "object", "required": ["code"],
                  "properties": {"code": {"type": "string"}}},
    },
}

INTERFACES = {
    "version": 1,
    "endpoints": [
        {
            "id": "EP-01", "method": "GET", "path": "/api/probe",
            "auth": {"anonymous": [401], "user_token": [200], "sigt": [200], "session_cookie": [200]},
            "responses": {
                "success": {
                    "type": "object", "required": ["ok", "data"],
                    "properties": {
                        "ok": {"const": True},
                        "data": {"type": "object", "required": ["value"],
                                 "properties": {"value": {"type": "integer"}}},
                    },
                },
                "rejection": ERROR_DECL,
            },
        }
    ],
    "forms": [
        {"id": "FORM-01", "page": "/probe/form", "fields": [
            {"name": "label", "type": "text", "required": True},
            {"name": "scope", "type": "select", "required": True},
        ]}
    ],
    "events": [
        {"id": "EVT-01", "event_type": "probe.event",
         "payload": {"type": "object", "required": ["value"],
                     "properties": {"value": {"type": "integer"}}}}
    ],
}


def make_surface(endpoint_handler, form_html=None):
    """endpoint_handler(family, method, path) → (status, dict)；form_html → GET 页面字节。"""
    async def app(scope, receive, send):
        method, path = scope["method"], scope["path"]
        headers = {key.decode("latin-1"): value.decode("latin-1")
                   for key, value in scope.get("headers", [])}
        authorization = headers.get("authorization", "")
        cookie = headers.get("cookie", "")
        if authorization.startswith("sigt "):
            family = "sigt"
        elif authorization.startswith("Bearer "):
            family = "user_token"
        elif "signet_session=" in cookie:
            family = "session_cookie"
        else:
            family = "anonymous"
        if path == "/probe/form" and form_html is not None:
            body = form_html.encode("utf-8")
            await send({"type": "http.response.start", "status": 200,
                        "headers": [(b"content-type", b"text/html; charset=utf-8")]})
            await send({"type": "http.response.body", "body": body, "more_body": False})
            return
        status, payload = endpoint_handler(family, method, path)
        raw = json.dumps(payload).encode("utf-8")
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": raw, "more_body": False})
    return app


def conformant(family, method, path):
    if family == "anonymous":
        return 401, {"ok": False, "error": {"code": "auth.required", "message": "m", "details": {}}}
    return 200, {"ok": True, "data": {"value": 7}}


def expect_findings(check_contract, label, surface, failures, want):
    """want: list of (code, declaration_id, field_or_none)。"""
    findings = check_contract(INTERFACES, surface, None)
    got = [(f.get("code"), f.get("declaration_id"), f.get("field")) for f in findings]
    want_pairs = [(c, d, fld) for c, d, fld in want]
    if not bool(sorted(got) == sorted(want_pairs)):
        failures.append(f"{label}: findings 期望 {sorted(want_pairs)}，实际 {sorted(got)}")
    return findings


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    try:
        from aidev.conformance import check_contract
    except ImportError:
        failures.append("aidev.conformance 模块不存在（conformance 阶段未实现，规格目标红）")
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)

    with tempfile.TemporaryDirectory(prefix="aidev-t12-diff-") as temporary:
        os.environ["HOME"] = temporary
        os.environ["USERPROFILE"] = temporary
        os.environ["HOMEDRIVE"] = "C:"
        os.environ["HOMEPATH"] = temporary

        # 全合面 → 零 findings
        findings = check_contract(INTERFACES, make_surface(conformant), None)
        if not bool(findings == []):
            failures.append(f"全合面应零 findings，实际 {findings}")

        # 缺字段：data 缺 value
        def missing_field(family, method, path):
            if family == "anonymous":
                return 401, {"ok": False, "error": {"code": "auth.required", "message": "m", "details": {}}}
            return 200, {"ok": True, "data": {}}
        expect_findings(check_contract, "missing-field", make_surface(missing_field), failures,
                        [("c8.conformance_field_missing", "EP-01", "data.value")])

        # 多字段：data 多出 extra
        def extra_field(family, method, path):
            if family == "anonymous":
                return 401, {"ok": False, "error": {"code": "auth.required", "message": "m", "details": {}}}
            return 200, {"ok": True, "data": {"value": 7, "extra": True}}
        expect_findings(check_contract, "extra-field", make_surface(extra_field), failures,
                        [("c8.conformance_field_unexpected", "EP-01", "data.extra")])

        # 类型漂移：value 成字符串
        def drift(family, method, path):
            if family == "anonymous":
                return 401, {"ok": False, "error": {"code": "auth.required", "message": "m", "details": {}}}
            return 200, {"ok": True, "data": {"value": "7"}}
        findings = expect_findings(check_contract, "type-drift", make_surface(drift), failures,
                                   [("c8.conformance_type_drift", "EP-01", "data.value")])
        if findings:
            detail = findings[0]
            if not (bool("expected" in detail) and bool("actual" in detail)):
                failures.append(f"type-drift finding 应含 expected/actual，实际 {detail}")

        # 状态码不符（允许位不变）：user_token 实际 403 ∉ [200]
        def status_mismatch(family, method, path):
            if family == "anonymous":
                return 401, {"ok": False, "error": {"code": "auth.required", "message": "m", "details": {}}}
            if family == "user_token":
                return 403, {"ok": False, "error": {"code": "authz.no", "message": "m", "details": {}}}
            return 200, {"ok": True, "data": {"value": 7}}
        findings = expect_findings(check_contract, "status-mismatch", make_surface(status_mismatch), failures,
                                   [("c8.conformance_status_mismatch", "EP-01", None)])
        if findings:
            detail = findings[0]
            if not (bool(detail.get("credential_family") == "user_token")
                    and bool(200 in (detail.get("expected") or []))
                    and bool(str(detail.get("actual")) == "403")):
                failures.append(f"status-mismatch finding 应含 family=user_token/expected 含 200/actual=403，实际 {detail}")

        # 允许/拒绝位反转：anonymous 实际 200（声明拒实际可访）
        def auth_inversion(family, method, path):
            return 200, {"ok": True, "data": {"value": 7}}
        expect_findings(check_contract, "auth-inversion", make_surface(auth_inversion), failures,
                        [("c8.conformance_auth_mismatch", "EP-01", None)])

        # 表单：活体面删 label 字段（忠实复演 T9 方向）
        form_one_field = ('<form method="post" action="/probe/form">'
                          '<label>范围：<select name="scope" required></select></label>'
                          '<button type="submit">提交</button></form>')
        expect_findings(check_contract, "form-missing", make_surface(conformant, form_one_field), failures,
                        [("c8.conformance_field_missing", "FORM-01", "label")])

        # 表单：活体面加字段
        form_extra = ('<form method="post" action="/probe/form">'
                      '<input name="label" type="text" required>'
                      '<select name="scope" required></select>'
                      '<input name="ghost" type="text"></form>')
        expect_findings(check_contract, "form-extra", make_surface(conformant, form_extra), failures,
                        [("c8.conformance_field_unexpected", "FORM-01", "ghost")])

        # 表单：字段类型漂移（label 成 password）
        form_drift = ('<form method="post" action="/probe/form">'
                      '<input name="label" type="password" required>'
                      '<select name="scope" required></select></form>')
        expect_findings(check_contract, "form-drift", make_surface(conformant, form_drift), failures,
                        [("c8.conformance_type_drift", "FORM-01", "label")])

        # 事件：repository 内该类型事件 payload 类型漂移
        repo = Path(temporary) / "repo"
        repo.mkdir()
        init = subprocess.run(["git", "init", str(repo)], capture_output=True, text=True)
        if init.returncode != 0:
            print(json.dumps({"ok": False, "failures": ["git init 失败: " + init.stderr]}, ensure_ascii=False))
            sys.exit(1)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "t12-probe"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t12-probe@example.invalid"], check=True)
        events_dir = repo / "events"
        events_dir.mkdir()
        (events_dir / "events.jsonl").write_text(
            json.dumps({"event_type": "probe.event", "payload": {"value": "oops"}},
                       ensure_ascii=False) + "\n",
            encoding="utf-8", newline="\n")
        findings = check_contract(INTERFACES, make_surface(conformant), str(repo))
        got = [(f.get("code"), f.get("declaration_id"), f.get("field")) for f in findings]
        if not bool(got == [("c8.conformance_type_drift", "EVT-01", "value")]):
            failures.append(f"event-drift: findings 期望 c8.conformance_type_drift/EVT-01/value，实际 {got}")

        # 事件：零事件 → 该项零输出跳过
        empty_repo = Path(temporary) / "repo-empty"
        empty_repo.mkdir()
        (empty_repo / "events").mkdir()
        (empty_repo / "events" / "events.jsonl").write_text(
            json.dumps({"event_type": "other.event", "payload": {}}, ensure_ascii=False) + "\n",
            encoding="utf-8", newline="\n")
        findings = check_contract(INTERFACES, make_surface(conformant), str(empty_repo))
        if not bool(findings == []):
            failures.append(f"零事件仓库应跳过事件项且其余全合，实际 {findings}")

        # null interfaces → 零输出跳过
        findings = check_contract(None, make_surface(conformant), None)
        if not bool(findings == []):
            failures.append(f"null interfaces 应零输出跳过，实际 {findings}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
