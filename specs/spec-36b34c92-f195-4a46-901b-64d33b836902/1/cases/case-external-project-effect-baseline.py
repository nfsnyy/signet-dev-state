# -*- coding: utf-8 -*-
"""case-external-project-effect-baseline：外部假 SUT 端到端效果基准（REQ-1~3 / AC-01~03 汇总红）。

REQ-1 的「效果基准」条款——外部项目模板不再原样发出致假 404——的可机检形态：
走 **verify 的真实装载链路**（signet_client.local_verify.run_conformance_locally
+ CONFORMANCE_BOOTSTRAP 子进程），被测 worktree 为外部项目形态（无 aidev 包，
假 SUT 模块自载），surface=kind=http 指 in-proc uvicorn 临时端口实例。

外部假 SUT 三类红案（修复前红=规格目标、修复后绿，两态证据）：
① 未知参数名合成（REQ-1 效果基准）：GET /api/v1/items/{itemId}/tags/{tag_name}/meta
   四族按矩阵放行 → 修复前占位符原样发出 → 假 404 findings → 阶段红；
② 按声明合成探测体（REQ-2）：POST /api/v1/orders 携 request.body 声明 →
   修复前不识别声明发空体 → 活体面 422 撞缺省 → 红；
③ 无声明空体 4xx 容纳（REQ-2 缺省面）：POST /api/v1/legacy 无声明、活体面对空体
   返 400（声明缺省 [200]）→ 修复前判 mismatch → 红；修复后容纳 → 全绿；
④ 探测账号作用域（REQ-3）：GET /api/v1/thing/{user}/meta 无供给钩子 →
   修复前 _probe_account 直写 signet 服务端 users.json（临时 HOME 下凭据存储
   出现 = 污染被测面语义错位实害）+ 发出合成账号名 → 假 404 红；修复后显式
   降级留痕零 findings、零存储写入；
⑤ 全绿合案：四端点声明合装一份契约，修复后 run_conformance_locally 零抛异常
   （findings 为空即不 raise）——即「修后外部项目无需为检查器缺陷在契约中自证
   404/422」的验收面。
"""
import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path

from t40_probe import (PLATFORM, contract_with_interfaces, isolate_home, settle)

EXTERNAL_SUT_MODULE = '''# -*- coding: utf-8 -*-
"""T40 假外部 SUT：novel_platform 替身——路径/请求体零先验的最小 ASGI 应用。

路由按 (method, 模板) 逐段匹配（动态段 [A-Za-z0-9._-]{7,} 合法 id 形态），
并记录实际收到的请求路径与体——用例据此钉「原样发出 vs 通用合成」。
"""
import json
import re

TOKEN = "t40-probe-user-token"

SEEN = []


def _match(template, path):
    tsegs = template.strip("/").split("/")
    psegs = path.strip("/").split("/")
    if len(tsegs) != len(psegs):
        return None
    params = {}
    for tseg, pseg in zip(tsegs, psegs):
        if tseg.startswith("{") and tseg.endswith("}"):
            if not re.match(r"^[A-Za-z0-9][A-Za-z0-9._-]{6,63}$", pseg):
                return None
            params[tseg[1:-1]] = pseg
        elif tseg != pseg:
            return None
    return params


ROUTES = [
    ("GET", "/api/v1/items/{itemId}/tags/{tag_name}/meta", "authorized"),
    ("POST", "/api/v1/orders", "declared_body"),
    ("POST", "/api/v1/legacy", "empty_body_reject"),
    ("GET", "/api/v1/thing/{user}/meta", "authorized"),
]


def _app_factory():
    async def app(scope, receive, send):
        method, path = scope["method"], scope["path"]
        headers = {k.decode("latin-1").lower(): v.decode("latin-1")
                   for k, v in scope.get("headers", [])}
        raw = b""
        while True:
            msg = await receive()
            raw += msg.get("body", b"")
            if not msg.get("more_body", False):
                break
        auth = headers.get("authorization", "")
        cookie = headers.get("cookie", "")
        if auth.startswith("sigt "):
            family = "sigt"
        elif auth.startswith("Bearer "):
            family = "user_token"
        elif "signet_session=" in cookie:
            family = "session_cookie"
        else:
            family = "anonymous"
        body = None
        if raw:
            try:
                body = json.loads(raw.decode("utf-8"))
            except ValueError:
                body = "RAW:" + raw.decode("latin-1")[:80]
        for template in ROUTES:
            params = _match(template[1], path)
            if template[0] == method and params is not None:
                SEEN.append({"method": method, "path": path, "family": family, "body": body})
                status, payload = dispatch(template[2], family, params, body)
                await respond(send, status, payload)
                return
        SEEN.append({"method": method, "path": path, "family": family, "body": body,
                     "miss": True})
        await respond(send, 404, {"ok": False, "error": {"code": "route.not_found",
                                                          "message": "m", "details": {}}})
    return app


def dispatch(kind, family, params, body):
    if kind == "authorized":
        if family in ("user_token", "session_cookie"):
            return 200, {"ok": True}
        return 401, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                            "details": {}}}
    if kind == "declared_body":
        if family not in ("user_token", "session_cookie"):
            return 401, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                                "details": {}}}
        if isinstance(body, dict) and isinstance(body.get("name"), str) \\
                and isinstance(body.get("qty"), int):
            return 200, {"ok": True}
        return 422, {"ok": False, "error": {"code": "order.invalid", "message": "m",
                                            "details": {}}}
    if kind == "empty_body_reject":
        if family not in ("user_token", "session_cookie"):
            return 401, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                                "details": {}}}
        # 外部项目对空体/无效体正确返 400——检查器不得据此判 mismatch
        return 400, {"ok": False, "error": {"code": "legacy.bad_request", "message": "m",
                                            "details": {}}}
    return 500, {"ok": False, "error": {"code": "handler.bug", "message": "m", "details": {}}}


async def respond(send, status, payload):
    await send({"type": "http.response.start", "status": status,
                "headers": [(b"content-type", b"application/json")]})
    await send({"type": "http.response.body",
                "body": json.dumps(payload, ensure_ascii=False).encode("utf-8")})


def build_app(repository):
    """ASGI 工厂（T39 裁决 C 签名）。"""
    return _app_factory()


def probe_credentials(task_id, repository):
    """凭据钩子：仅 user_token 族给真值（裁决 C 键形）。"""
    return {"user_token": TOKEN, "sigt": None, "session_cookie": TOKEN}
'''

INTERFACES = {
    "version": 1,
    "endpoints": [
        {"id": "EP-01", "method": "GET", "path": "/api/v1/items/{itemId}/tags/{tag_name}/meta",
         "auth": {"anonymous": [401], "user_token": [200], "sigt": [401],
                  "session_cookie": [200]},
         "responses": {"success": {"type": "object", "required": ["ok"],
                                   "properties": {"ok": {"const": True}}},
                       "rejection": {"type": "object", "required": ["ok", "error"],
                                     "properties": {"ok": {"const": False},
                                                    "error": {"type": "object",
                                                              "required": ["code"]}}}}},
        {"id": "EP-02", "method": "POST", "path": "/api/v1/orders",
         "auth": {"anonymous": [401], "user_token": [200], "sigt": [401],
                  "session_cookie": [200]},
         "request": {"body": {"type": "object", "required": ["name", "qty"],
                              "properties": {"name": {"type": "string"},
                                             "qty": {"type": "integer"}}}},
         "responses": {"success": {"type": "object", "required": ["ok"],
                                   "properties": {"ok": {"const": True}}},
                       "rejection": {"type": "object", "required": ["ok", "error"],
                                     "properties": {"ok": {"const": False},
                                                    "error": {"type": "object",
                                                              "required": ["code"]}}}}},
        {"id": "EP-03", "method": "POST", "path": "/api/v1/legacy",
         "auth": {"anonymous": [401], "user_token": [200], "sigt": [401],
                  "session_cookie": [200]},
         "responses": {"success": {"type": "object", "required": ["ok"],
                                   "properties": {"ok": {"const": True}}},
                       "rejection": {"type": "object", "required": ["ok", "error"],
                                     "properties": {"ok": {"const": False},
                                                    "error": {"type": "object",
                                                              "required": ["code"]}}}}},
        {"id": "EP-04", "method": "GET", "path": "/api/v1/thing/{user}/meta",
         "auth": {"anonymous": [401], "user_token": [200], "sigt": [401],
                  "session_cookie": [200]},
         "responses": {"success": {"type": "object", "required": ["ok"],
                                   "properties": {"ok": {"const": True}}},
                       "rejection": {"type": "object", "required": ["ok", "error"],
                                     "properties": {"ok": {"const": False},
                                                    "error": {"type": "object",
                                                              "required": ["code"]}}}}},
    ],
    "forms": [],
    "events": [],
}


def serve(app):
    import uvicorn
    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True, name="t40-e2e-sut")
    thread.start()
    deadline = time.time() + 20
    while not server.started:
        if time.time() > deadline:
            raise RuntimeError("假 SUT 未就绪")
        time.sleep(0.02)
    port = server.servers[0].sockets[0].getsockname()[1]
    return server, f"http://127.0.0.1:{port}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    saved = {name: os.environ.get(name)
             for name in ("SIGNET_CONFORMANCE_SURFACE", "SIGNET_CONFORMANCE_USER_TOKEN")}
    try:
        with tempfile.TemporaryDirectory(prefix="aidev-t40-e2e-") as temporary:
            tmp = Path(temporary)
            isolate_home(tmp)
            worktree = tmp / "worktree-ext"
            worktree.mkdir()
            (worktree / "fake_sut.py").write_text(EXTERNAL_SUT_MODULE, encoding="utf-8",
                                                  newline="\n")
            sys.path.insert(0, str(worktree))
            try:
                import fake_sut
            finally:
                sys.path.remove(str(worktree))
            server, base_url = serve(fake_sut.build_app(None))
            try:
                # kind=http 面 c2 仅容 {kind, base_url}（凭据经 user_token 注入通道）
                contract = contract_with_interfaces(dict(INTERFACES, surface={
                    "kind": "http", "base_url": base_url}))
                error = None
                try:
                    from signet_client import local_verify
                    local_verify.run_conformance_locally(
                        contract, "task-t40-e2e", worktree, tmp / "run",
                        user_token="t40-probe-user-token")
                except Exception as exc:  # noqa: BLE001
                    error = exc
                if error is not None:
                    text = str(getattr(error, "message", error))[:400]
                    findings = (getattr(error, "details", {}) or {}).get("findings") or []
                    codes = sorted({f.get("code") for f in findings}) if findings else []
                    brief = f"{getattr(error, 'code', type(error).__name__)} codes={codes} :: {text}"
                    failures.append(f"外部项目端到端（http surface + 假 SUT）应全绿（不抛），实际红：{brief}"
                                    "（修复前红态=三类缺陷合集：占位符原样发出假 404 / 空体撞缺省 4xx /"
                                    " {user} 造号语义错位）")
                else:
                    seen = fake_sut.SEEN
                    leaked = sorted({r["path"] for r in seen if "{" in r["path"]})
                    if leaked:
                        failures.append(f"全绿但请求路径仍残留占位符: {leaked}")
                    orders = [r for r in seen if r["path"].startswith("/api/v1/orders")]
                    bad_body = [r["body"] for r in orders
                                if not (isinstance(r["body"], dict)
                                        and isinstance(r["body"].get("name"), str)
                                        and isinstance(r["body"].get("qty"), int))]
                    if bad_body:
                        failures.append(f"声明体未按声明合成: {bad_body[:3]}")
                    things = [r["path"] for r in seen if r["path"].startswith("/api/v1/thing/")]
                    if any("{user}" in p for p in things):
                        failures.append(f"{{user}} 仍原样发出: {sorted(set(things))}")
            finally:
                server.should_exit = True
            store = tmp / "run" / "conformance-home" / ".signet" / "users.json"
            if store.exists():
                failures.append(f"外部面探测污染本机凭据存储: {store}（REQ-3 作用域违例）")
    finally:
        for name, value in saved.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
    settle(failures)


if __name__ == "__main__":
    main()
