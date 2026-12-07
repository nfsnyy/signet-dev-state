# -*- coding: utf-8 -*-
"""T40 冻结探针公共夹具：假 SUT（模板路由/凭据族/请求体观测）、临时 HOME 隔离、统一结算。

被测平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（规范 §2，禁硬编码绝对路径）。
全部用例零外部服务依赖：不连 8000、不写真实状态仓、不碰真实 HOME；
假 SUT 全部 in-proc ASGI 直调（aidev.conformance 的 str surface 通道本已通用，
http 面复用同一路由内核）。探针结局统一 JSON 结算：ok:true 仅 stage=assert；
fixture 前置失败 ok:false+stage=fixture（规范 §2.4 假绿纪律）。
"""
import json
import os
import re
import sys
from pathlib import Path

PLATFORM = os.environ.get("SIGNET_PLATFORM_REPO")
if not PLATFORM:
    print(json.dumps({"ok": False, "stage": "fixture",
                      "failures": ["SIGNET_PLATFORM_REPO 未注入，无法定位被测平台仓"]},
                     ensure_ascii=False))
    sys.exit(1)
sys.path.insert(0, PLATFORM)

_SEGMENT = re.compile(r"^\{([A-Za-z_][A-Za-z0-9_]*)(:([^{}]*))?\}$")
# 动态段仅接受合法 id 形态（真实路由器的最小语义）：修复前占位符字面 "{itemId}"
# 原样发出必须不匹配 → 404 假 mismatch 红——这是 REQ-1 效果基准的活体面模型。
_DYNAMIC_SEGMENT = r"[A-Za-z0-9][A-Za-z0-9._-]{5,63}"
ALL_FAMILIES = ("anonymous", "user_token", "sigt", "session_cookie")


def isolate_home(temporary):
    """进程内临时 HOME（Windows 读 USERPROFILE、Linux 读 HOME，双覆盖）。"""
    os.environ["HOME"] = str(temporary)
    os.environ["USERPROFILE"] = str(temporary)
    os.environ["HOMEDRIVE"] = str(temporary)[:2] if os.name == "nt" else "/"
    os.environ["HOMEPATH"] = str(temporary)


def compile_path(template, loose=False):
    """路径模板 → 正则：静态段字面匹配，`{param}` 段捕获。

    loose=True 时动态段匹配任意非空段（FastAPI/Starlette 真实路由器语义：字面
    占位符同样能入参）——存量 signet 面 oracle 用此形态；strict（缺省）仅接受
    合法 id 形态，外部面「原样发出必 404」的效果基准用此形态。
    """
    parts = []
    names = []
    dynamic = r"[^/]+" if loose else _DYNAMIC_SEGMENT
    for segment in template.strip("/").split("/"):
        match = _SEGMENT.match(segment)
        if match:
            names.append(match.group(1))
            parts.append("(" + dynamic + ")")
        else:
            parts.append(re.escape(segment))
    return re.compile("^/" + "/".join(parts) + "$"), names


class FakeSut:
    """假 SUT：路由表按 (method, template) 注册处理器。

    handler(family, params, body) -> (status, payload|bytes|None)
    body 为解析后的 JSON dict（无体/非 JSON 时为 None）。
    全程记录 requests：{"method","path","family","body","headers"}——用例据此
    钉「实际发出的路径形态」与「请求体形态」，这是探测通用化的可观测面。
    """

    def __init__(self):
        self.routes = []
        self.requests = []

    def route(self, method, template, handler, loose=False):
        regex, names = compile_path(template, loose=loose)
        self.routes.append((method.upper(), template, regex, names, handler))
        return self

    def seen(self, method=None, template_prefix=None):
        out = []
        for item in self.requests:
            if method and item["method"] != method.upper():
                continue
            if template_prefix and not item["path"].startswith(template_prefix):
                continue
            out.append(item)
        return out

    def app(self):
        routes = self.routes
        requests = self.requests

        async def asgi(scope, receive, send):
            method = scope.get("method", "GET")
            path = scope.get("path", "")
            headers = {key.decode("latin-1").lower(): value.decode("latin-1")
                       for key, value in scope.get("headers", [])}
            raw = b""
            while True:
                message = await receive()
                raw += message.get("body", b"")
                if not message.get("more_body", False):
                    break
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
            body = None
            if raw:
                try:
                    parsed = json.loads(raw.decode("utf-8"))
                    body = parsed if isinstance(parsed, dict) else None
                except (ValueError, UnicodeDecodeError):
                    body = None
            for route_method, _template, regex, names, handler in routes:
                if route_method != method:
                    continue
                match = regex.match(path)
                if not match:
                    continue
                requests.append({"method": method, "path": path, "family": family,
                                 "body": body, "headers": headers})
                params = dict(zip(names, match.groups()))
                status, payload = handler(family, params, body)
                if isinstance(payload, (bytes, bytearray)):
                    raw_body = bytes(payload)
                    media = b"application/octet-stream"
                else:
                    raw_body = json.dumps(payload if payload is not None else {},
                                          ensure_ascii=False).encode("utf-8")
                    media = b"application/json"
                await send({"type": "http.response.start", "status": status,
                            "headers": [(b"content-type", media)]})
                await send({"type": "http.response.body", "body": raw_body})
                return
            requests.append({"method": method, "path": path, "family": family,
                             "body": body, "headers": headers})
            denied = {"ok": False, "error": {"code": "route.not_found", "message": "m",
                                             "details": {}}}
            await send({"type": "http.response.start", "status": 404,
                        "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": json.dumps(denied).encode("utf-8")})
        return asgi


OK_BODY = {"ok": True}
ERROR_DECL = {
    "type": "object",
    "required": ["ok", "error"],
    "properties": {
        "ok": {"const": False},
        "error": {"type": "object", "required": ["code"],
                  "properties": {"code": {"type": "string"}}},
    },
}
OK_DECL = {"type": "object", "required": ["ok"], "properties": {"ok": {"const": True}}}


def endpoint(decl_id, method, path, auth=None, success=None, rejection=None, request=None):
    """interfaces 端点声明构造器：auth 缺省=四族全 200。

    request 为 T40 新范式可选键（{"body": <schema 子集>}）——None 时不写该键，
    以便零回归案复用「存量声明形态」（仅 id/method/path/auth/responses 五键）。
    """
    families = ("anonymous", "user_token", "sigt", "session_cookie")
    item = {
        "id": decl_id,
        "method": method.upper(),
        "path": path,
        "auth": dict(auth or {family: [200] for family in families}),
        "responses": {"success": success or OK_DECL, "rejection": rejection or ERROR_DECL},
    }
    if request is not None:
        item["request"] = request
    return item


def interfaces_document(endpoints, forms=None, events=None, surface=None):
    document = {"version": 1, "endpoints": list(endpoints),
                "forms": list(forms or []), "events": list(events or [])}
    if surface is not None:
        document["surface"] = surface
    return document


def contract_with_interfaces(interfaces, allowed_env=None):
    return {
        "contract_id": "t40-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "interfaces": interfaces,
        "environment": {
            "runner": "python",
            "allowed_env": allowed_env or ["SIGNET_PLATFORM_REPO", "PATH", "SYSTEMROOT",
                                           "SYSTEMDRIVE", "WINDIR", "USERPROFILE", "HOMEDRIVE",
                                           "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "assets": {},
        "cases": [],
    }


def guard(granted=("user_token",), deny_code=401):
    """按凭据族放行/拒绝的通用 SUT 处理器（与声明 auth 矩阵对齐，零路径依赖）。"""
    granted = set(granted)

    def handler(family, params, body):
        if family in granted:
            return 200, {"ok": True}
        return deny_code, {"ok": False, "error": {"code": "auth.denied", "message": "m",
                                                   "details": {}}}
    return handler


def load_engine():
    """导入被测引擎（修复后形态）；缺席即 fixture 红，不做假绿结算。"""
    try:
        from aidev import conformance
    except ImportError as error:
        print(json.dumps({"ok": False, "stage": "fixture",
                          "failures": [f"aidev.conformance 不可导入: {error}"]},
                         ensure_ascii=False))
        sys.exit(1)
    return conformance


def probe(conformance, interfaces, surface, repository=None, probe_supplies=None, **kwargs):
    """复位探测态 → check_contract → 返回 (findings, notes)。

    目标形态通道：check_contract 携 skips=list（降级留痕出参）与 probe_supplies=
    （REQ-3 探测资源供给钩子）。修复前形态两参皆无——本函数剥参复跑并补记
    probe.channel_absent 留痕（附被测真实签名自证），使调用方以断言级红态收场
    （规范 §2.4：不吞异常、不以 traceback 代 verdict）。
    """
    import inspect

    conformance.configure_probes()
    notes = []
    try:
        try:
            findings = conformance.check_contract(interfaces, surface, repository,
                                                  skips=notes, probe_supplies=probe_supplies,
                                                  **kwargs)
        except TypeError as error:
            text = str(error)
            if "skips" not in text and "probe_supplies" not in text:
                raise
            signature = str(inspect.signature(conformance.check_contract))
            findings = conformance.check_contract(interfaces, surface, repository, **kwargs)
            notes.append({"code": "probe.channel_absent",
                          "reason": f"check_contract 目标形态参数缺席: {error}",
                          "actual_signature": signature})
    finally:
        conformance.configure_probes()
    return findings, notes


_SERVERS = []


def serve(app, host="127.0.0.1"):
    """in-proc uvicorn 临时端口托管任意 ASGI app；返回 base_url。"""
    import threading
    import time

    import uvicorn

    config = uvicorn.Config(app, host=host, port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True, name="t40-probe-sut")
    thread.start()
    deadline = time.time() + 20
    while not server.started:
        if time.time() > deadline:
            raise RuntimeError("假 SUT 20s 内未就绪")
        time.sleep(0.02)
    _SERVERS.append(server)
    port = server.servers[0].sockets[0].getsockname()[1]
    return f"http://127.0.0.1:{port}"


def stop_services():
    for server in _SERVERS:
        server.should_exit = True
    _SERVERS.clear()


def settle(failures):
    """统一 JSON 结算：末行终态 verdict，ok:true 仅 assert 阶段。"""
    stop_services()
    if failures:
        print(json.dumps({"ok": False, "stage": "assert", "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "stage": "assert"}, ensure_ascii=False))


def reset_probe_store(temporary):
    """净室凭据存储路径（users.json 落点）——作用域案的污染检测锚点。"""
    return Path(temporary) / ".signet" / "users.json"
