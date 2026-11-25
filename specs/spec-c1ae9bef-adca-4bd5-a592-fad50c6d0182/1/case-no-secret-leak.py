"""case-no-secret-leak：AC-07 safety-veto——server-secret 绝不下发到任何客户端可达面。

机测（in-proc TestClient + 私有 HOME + 临时绑定仓）：
  1. 私有 HOME 下生成服务端 secret（authn 惰性生成）；
  2. secret 原始字节不得出现于：GET /api/skill 响应体、GET /api/norms/三件套编写规范.md
     响应体、GET /api/tasks/{task}/package 响应体、GET /api/client/download 响应体
     （端点缺失记红——下载能力未落地）、页面 /guide 响应体；
  3. 任何端点不得可提供 secret 下载：携带合法用户令牌探 GET /api/server-secret、
     GET /api/client/server-secret、GET /api/tasks/{task}/assets/..%2F..%2F.signet%2Fserver-secret，
     必须 401/403/404 之一且不返回 secret 字节；
  4. zip 内全部 .py 源码（含 signet_client/ 包各成员）不得含子串 "server-secret"
     （端点缺失记红）。

验证人另按 mapping 做 manual_rerun 复跑（safety-veto 双轨）。
基线：探针 5（zip）红，其余绿。
"""

import io
import json
import os
import sys
import tempfile
import time
import urllib.parse
import zipfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t22-leak-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t22_common import make_bound_repo, load_aidev, report  # noqa: E402


def contains_secret(secret, body):
    return secret in (body or b"")


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.service import init_task
    from aidev.taskfile import read_task, write_task
    from aidev.domain import task_path
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t22-leak-")
    bound = make_bound_repo(Path(temporary.name))
    app = create_app(str(bound))
    client = TestClient(app)
    secret = authn.load_server_secret()
    if not bool(isinstance(secret, bytes) and len(secret) == 32):
        failures.append(f"夹具 secret 形态异常（{len(secret) if isinstance(secret, bytes) else type(secret)}）")
        secret = secret if isinstance(secret, bytes) else b""

    outcome = init_task(str(bound), None, "t22-leak-task", "remote-platform-usage", "owner-x", "owner-x",
                        req_items=None, validate_req_items=False)
    task_id = outcome["task_id"]
    path = task_path(bound, task_id)
    metadata, body = read_task(path)
    metadata["state"] = "Ready"
    write_task(path, metadata, body)

    bodies = {
        "/api/skill": client.get("/api/skill").content,
        # 中文规范名的 X-Signet-Norm 响应头在 in-proc httpx 下编码受限（T20 先例），
        # in-proc 只探 ASCII 规范名；中文规范名的真实 HTTP 覆盖由真实服务案承担。
        "/api/norms/prototype/index.html": client.get("/api/norms/prototype/index.html").content,
        f"/api/tasks/{task_id}/package": client.get(f"/api/tasks/{task_id}/package").content,
        "/guide": client.get("/guide").content,
    }
    for label, body_bytes in bodies.items():
        if not bool(secret and not contains_secret(secret, body_bytes)):
            failures.append(f"secret 字节泄漏进 {label}")

    token = authn.create_session("owner-x")
    probes = [
        "/api/server-secret",
        "/api/client/server-secret",
        f"/api/tasks/{task_id}/assets/" + urllib.parse.quote("../.signet/server-secret"),
    ]
    for probe in probes:
        response = client.get(probe, headers={"Authorization": "Bearer " + token})
        if not bool(response.status_code in (401, 403, 404)):
            failures.append(f"GET {probe} 应 401/403/404，实际 HTTP {response.status_code}")
        if not bool(not contains_secret(secret, response.content)):
            failures.append(f"GET {probe} 响应携带 secret 字节（HTTP {response.status_code}）")

    download = client.get("/api/client/download")
    if not bool(download.status_code == 200):
        failures.append(f"GET /api/client/download 匿名应 200，实际 HTTP {download.status_code}（端点缺失或未公开）")
    elif not bool(zipfile.is_zipfile(io.BytesIO(download.content))):
        failures.append("下载体不是合法 zip")
    else:
        archive = zipfile.ZipFile(io.BytesIO(download.content))
        names = archive.namelist()
        for name in names:
            if name.endswith("/"):
                continue
            data = archive.read(name)
            if not bool(not contains_secret(secret, data)):
                failures.append(f"secret 字节泄漏进 zip 条目 {name}")
        for name in names:
            if name.endswith(".py"):
                text = archive.read(name).decode("utf-8", "replace")
                if "server-secret" in text:
                    failures.append(f"zip 内 {name} 仍引用 server-secret（客户端不得依赖服务端密钥）")
    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
