"""case-agent-regression：AC-10（agent 远程能力不回归——现行即绿护栏）。

sigt 接管任务包完整（workspace_files/skill/assets/lease）；submit 直回流 → Implemented；
资产下载字节一致 + 穿越名 4xx；handoff-inspect 本地验签 valid:true；package 读面匿名 401、
三凭据族 200；跨任务 sigt 403。本案在现行平台上即应全绿（REQ-4 不回退的机测锚）。
"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, base_url, login, login_cookie, platform_root, ready_task,
                             report_doc, request, sha256_bytes, unique)


def main():
    checker = Checker()
    bearer = login()
    task, card = ready_task(bearer, unique("t16 agent-regression 夹具"))
    card_bytes = json.dumps(card, ensure_ascii=False, indent=1).encode("utf-8")

    # sigt 通道接管 → 任务包（编排 claim 先签发 sigt，sigt 接管响应携完整任务包）
    status, payload = request("POST", f"/api/tasks/{task}/claims", bearer=bearer, fields={})
    checker.expect(status == 200 and payload.get("ok"), f"编排 claim 应 200，实际 {status}", payload)
    sigt = (payload.get("result") or {}).get("handoff_token") or ""
    checker.expect(bool(sigt.startswith("sigt-")), "应签发 sigt handoff_token", sigt[:24])
    status, payload = request("POST", f"/api/tasks/{task}/claims", sigt=sigt,
                              fields={"actor": "t16-orch", "on_behalf_of": "t16-orch"})
    checker.expect(status == 200 and payload.get("ok"), f"sigt 接管应 200，实际 {status}", payload)
    result = payload.get("result") or {}
    checker.expect(bool((result.get("package") or {}).get("workspace_files")),
                   "sigt 接管响应应含完整任务包 workspace_files", list((result.get("package") or {}).keys()))
    package = result.get("package") or {}
    checker.expect(bool((package.get("skill") or {}).get("content")), "任务包应含 skill content", None)
    checker.expect(isinstance(package.get("assets"), list), "任务包应含资产清单", None)
    checker.expect(bool(result.get("lease")), "应持活跃租约", None)

    # submit 直回流（sigt，无 workspace）
    evidence = b"t16 regression evidence\n"
    files = [("report", "report.json", json.dumps(report_doc(), ensure_ascii=False).encode("utf-8")),
             ("evidence", "evidence.txt", evidence)]
    status, payload = request("POST", f"/api/tasks/{task}/submission", sigt=sigt,
                              fields={"actor": "t16-orch", "on_behalf_of": "t16-orch"}, files=files)
    checker.expect(status == 200 and payload.get("ok"), f"直回流 submit 应 200，实际 {status}", payload)
    status, payload = request("GET", f"/api/tasks/{task}")
    checker.expect(payload.get("result", {}).get("state") == "Implemented",
                   "submit 后应 Implemented", payload.get("result", {}).get("state"))

    # 资产下载：字节一致 + 穿越 4xx
    status, payload = request("GET", f"/api/tasks/{task}/assets/acceptance-card.json", bearer=bearer)
    checker.expect(status == 200, f"资产下载应 200，实际 {status}", None)
    status, body, _headers = raw_get(f"/api/tasks/{task}/assets/acceptance-card.json", bearer=bearer)
    checker.expect(status == 200 and sha256_bytes(body) == sha256_bytes(card_bytes),
                   "资产下载字节应与冻结卡一致", status)
    status, _payload = request("GET", f"/api/tasks/{task}/assets/..%2f..%2fproject.json", bearer=bearer)
    checker.expect(status in (400, 404), f"穿越名应 4xx，实际 {status}", status)

    # package 读面：匿名 401 / 三凭据族 200
    status, _payload = request("GET", f"/api/tasks/{task}/package")
    checker.expect(status == 401, f"package 匿名应 401，实际 {status}", status)
    status, _payload = request("GET", f"/api/tasks/{task}/package", bearer=bearer)
    checker.expect(status == 200, f"package user_token 应 200，实际 {status}", status)
    cookie = login_cookie()
    checker.expect(bool(cookie), "应能拿会话 cookie", cookie[:30])
    status, _payload = request("GET", f"/api/tasks/{task}/package", cookie=cookie)
    checker.expect(status == 200, f"package session_cookie 应 200，实际 {status}", status)
    status, _payload = request("GET", f"/api/tasks/{task}/package", sigt=sigt)
    checker.expect(status == 200, f"package sigt 应 200，实际 {status}", status)

    # 跨任务 sigt → 403
    other, _ = ready_task(bearer, unique("t16 agent-regression 另一夹具"))
    status, _payload = request("GET", f"/api/tasks/{other}/package", sigt=sigt)
    checker.expect(status == 403, f"跨任务 sigt 应 403，实际 {status}", status)

    # handoff-inspect 本地验签（临时 USERPROFILE，密钥经 HOMEDRIVE/HOMEPATH 回落本机）
    with tempfile.TemporaryDirectory(prefix="aidev-t16-inspect-") as temp:
        env = dict(os.environ)
        env["USERPROFILE"] = temp
        result = subprocess.run(
            [sys.executable, str(platform_root() / "aidev-agent.py"), "handoff-inspect", sigt],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60, env=env)
        checker.expect(result.returncode == 0, f"handoff-inspect 应 rc=0: {result.stdout[:200]}",
                       result.returncode)
        try:
            inspected = json.loads(result.stdout)
            checker.expect(inspected.get("result", {}).get("valid") is True,
                           "handoff-inspect 应 valid:true", inspected)
        except ValueError:
            checker.expect(False, f"handoff-inspect 输出非 JSON: {result.stdout[:200]}")
    return checker.emit()


def raw_get(path, bearer=None, sigt=None):
    headers = {}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    if sigt:
        headers["Authorization"] = "sigt " + sigt
    req = urllib.request.Request(base_url() + path, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status, resp.read(), dict(resp.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers)


if __name__ == "__main__":
    sys.exit(main())
