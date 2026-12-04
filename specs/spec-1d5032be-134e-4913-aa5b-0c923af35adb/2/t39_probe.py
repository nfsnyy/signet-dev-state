# -*- coding: utf-8 -*-
"""T39 冻结探针公共夹具：临时 worktree/uvicorn 假 SUT/HTTP 客户端/统一结算。

被测平台仓一律从环境变量 SIGNET_PLATFORM_REPO 定位（规范 §2，禁硬编码绝对路径）。
全部用例零外部服务依赖：不连 8000、不写真实状态仓、不碰真实 HOME；
uvicorn 一律 port=0 临时端口。探针结局统一 JSON 结算：ok:true 仅 stage=assert；
fixture 前置失败 ok:false+stage=fixture（规范 §2.4 假绿纪律）。
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

PLATFORM = os.environ.get("SIGNET_PLATFORM_REPO")
if not PLATFORM:
    print(json.dumps({"ok": False, "stage": "fixture",
                      "failures": ["SIGNET_PLATFORM_REPO 未注入，无法定位被测平台仓"]},
                     ensure_ascii=False))
    sys.exit(1)
sys.path.insert(0, PLATFORM)

_SERVERS = []


def isolate_home(temporary):
    """进程内临时 HOME（Windows 读 USERPROFILE、Linux 读 HOME，双覆盖）。"""
    os.environ["HOME"] = str(temporary)
    os.environ["USERPROFILE"] = str(temporary)


def serve(app):
    """in-proc uvicorn 临时端口托管任意 ASGI app；返回 base_url。"""
    import uvicorn

    config = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    server = uvicorn.Server(config)
    thread = threading.Thread(target=server.run, daemon=True, name="t39-probe-sut")
    thread.start()
    deadline = time.time() + 15
    while not server.started:
        if time.time() > deadline:
            raise RuntimeError("假 SUT 15s 内未就绪")
        time.sleep(0.02)
    _SERVERS.append(server)
    port = server.servers[0].sockets[0].getsockname()[1]
    return f"http://127.0.0.1:{port}"


def stop_services():
    for server in _SERVERS:
        server.should_exit = True
    _SERVERS.clear()


def http(method, url, headers=None, body=None, timeout=30):
    """极简 HTTP 客户端（stdlib）。返回 (status, headers, bytes)。"""
    data = None
    headers = dict(headers or {})
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, dict(response.headers), response.read()
    except urllib.error.HTTPError as error:
        return error.code, dict(error.headers or {}), error.read()


def write_json(path, document):
    Path(path).write_text(json.dumps(document, ensure_ascii=False, indent=1),
                          encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# 假外部 SUT（novel_platform 替身）：源码落临时 worktree，子进程经 surface 声明装载。
# worktree 内无 aidev 包——正是 F-12 现场形态。
# ---------------------------------------------------------------------------

FAKE_SUT_MODULE = '''# -*- coding: utf-8 -*-
"""假外部 SUT：零 aidev 依赖的最小 ASGI 应用 + 凭据钩子（surface 声明装载目标）。"""

PING_BODY = b\'{"ok": true}\'
ME_BODY = b\'{"ok": true}\'
DENY_BODY = b\'{"ok": false, "error": {"code": "auth.required"}}\'
REQUIRED_TOKEN = "t39-probe-user-token"


def _respond(status, body):
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": status,
                    "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": body})
    return app


def build_app(repository):
    """ASGI 工厂（裁决 C：factory(repository: str)，外部项目忽略实参）。"""
    async def app(scope, receive, send):
        path = scope.get("path", "")
        headers = {k.decode("latin-1").lower(): v.decode("latin-1")
                   for k, v in scope.get("headers", [])}
        if path == "/api/v1/ping":
            inner = _respond(200, PING_BODY)
        elif path == "/api/v1/me":
            bearer = headers.get("authorization", "")
            if bearer == "Bearer " + REQUIRED_TOKEN:
                inner = _respond(200, ME_BODY)
            else:
                inner = _respond(401, DENY_BODY)
        else:
            inner = _respond(404, DENY_BODY)
        await inner(scope, receive, send)
    return app


def probe_credentials(task_id, repository):
    """凭据钩子（裁决 C：hook(task_id, repository) -> dict，值 None=该族占位）。"""
    return {"user_token": REQUIRED_TOKEN, "sigt": None, "session_cookie": None}
'''


def make_external_worktree(temporary, label="sut"):
    """临时外部项目 worktree：仅假 SUT 模块，无 aidev 包（F-12 现场形态）。"""
    worktree = Path(temporary) / ("worktree-" + label)
    worktree.mkdir(parents=True, exist_ok=True)
    (worktree / "fake_sut.py").write_text(FAKE_SUT_MODULE, encoding="utf-8", newline="\n")
    return worktree


PING_ENDPOINT = {
    "id": "EP-01",
    "method": "GET",
    "path": "/api/v1/ping",
    "auth": {"anonymous": 200, "user_token": 200, "sigt": 200, "session_cookie": 200},
    "responses": {
        "success": {"type": "object", "required": ["ok"], "properties": {"ok": {"const": True}}},
        "rejection": {"type": "object", "required": ["ok"], "properties": {"ok": {"const": False}}},
    },
}

ME_ENDPOINT = {
    "id": "EP-02",
    "method": "GET",
    "path": "/api/v1/me",
    "auth": {"anonymous": 401, "user_token": 200, "sigt": 401, "session_cookie": 401},
    "responses": {
        "success": {"type": "object", "required": ["ok"], "properties": {"ok": {"const": True}}},
        "rejection": {"type": "object", "required": ["ok"], "properties": {"ok": {"const": False}}},
    },
}


def interfaces_document(endpoints, surface=None):
    document = {"version": 1, "endpoints": endpoints, "forms": [], "events": []}
    if surface is not None:
        document["surface"] = surface
    return document


def contract_with_interfaces(interfaces):
    return {
        "contract_id": "t39-probe-contract",
        "contract_type": "target",
        "operation_set": None,
        "interfaces": interfaces,
        "environment": {
            "runner": "python",
            "allowed_env": ["PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP"],
            "dependency_files": [],
            "endpoints": {},
        },
        "assets": {},
        "cases": [],
    }


def run_conformance(contract, task_id, worktree, temporary, **kwargs):
    """调被测 run_conformance_locally；返回 (None|ClientInputError, 其他异常)。"""
    from signet_client import local_verify

    Path(temporary).mkdir(parents=True, exist_ok=True)
    try:
        local_verify.run_conformance_locally(contract, task_id, worktree, str(temporary), **kwargs)
        return None, None
    except local_verify.ClientInputError as error:
        return error, None
    except Exception as error:  # noqa: BLE001 —— 非 ClientInputError 的异常同样计红
        return None, error


def settle(failures):
    """统一 JSON 结算：末行终态 verdict，ok:true 仅 assert 阶段。"""
    stop_services()
    if failures:
        print(json.dumps({"ok": False, "stage": "assert", "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "stage": "assert"}, ensure_ascii=False))
