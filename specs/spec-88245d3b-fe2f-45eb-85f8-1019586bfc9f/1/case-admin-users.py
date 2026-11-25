"""case-admin-users：AC-04——账号日常生命周期授权远程通道（规格目标红）。

in-proc TestClient（私有 HOME + 临时绑定仓）。探针全集：
  1. 匿名 GET/POST /api/users → 401（无远程 bootstrap：首个 owner 初始化仍属带外运维）；
  2. operator 本人登录后 GET /api/users → 200 列表含本人；
  3. POST /api/users 建号 → 200，新账号即可登录（服务实时读账号表）；
  4. POST /api/users/{user}/disable → 200，停用后登录 401；
  5. POST /api/users/{user}/password → 200，重置后新口令可登录且解除停用（镜像 aidev-admin）；
  6. 错误面：重复建号 400 admin.user_exists、未知账号 disable/reset 400 admin.user_missing、
     空口令 400 admin.password_required；
  7. 凭据族：sigt 打 GET/POST /api/users → 403；PAT → 403；
  8. 审计：远程建/停/重置落 service-audit.jsonl（action=create-user/disable-user/reset-password，
     actor=操作 operator，source="api"）；
  9. 本地回归：aidev-admin.py create-user/list-users 可用，审计 actor=local-admin、
     source="aidev-admin" 不回归。
基线红：四端点不存在（带凭据 404），探针 2-8 失败理由即缺失能力本身。
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-users-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import (  # noqa: E402
    PROJECT_ID, bearer, load_aidev, login_token, make_bound_repo, make_operator,
    make_ready_task, platform_root, report,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t23-users-")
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
    pat = authn.mint_pat("op-t23", ["requirement:create"], "agent-t23",
                         authn.pat_expires_at("24h"), project_id=PROJECT_ID)
    authn.register_pat("op-t23", "agent-t23", ["requirement:create"], "agent-t23", "24h", pat,
                       project_id=PROJECT_ID)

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

    # 1. 匿名：无远程 bootstrap（独立无 cookie 客户端，防登录会话串扰）。
    expect("匿名 GET /api/users", anonymous.get("/api/users"), 401, "auth.required")
    expect("匿名 POST /api/users", anonymous.post("/api/users", json={"user": "agent-t23a", "password": "pw-one"}),
           401, "auth.required")

    # 2. 列表。
    document = expect("GET /api/users", client.get("/api/users", headers=bearer(token)), 200)
    if document is not None:
        users = ((document.get("result") or {}).get("users"))
        if not bool(isinstance(users, list) and "op-t23" in users):
            failures.append(f"GET /api/users 列表应含 op-t23，实际 {users}")

    # 3. 建号即可登录。
    document = expect("POST /api/users 建号",
                      client.post("/api/users", json={"user": "agent-t23a", "password": "pw-one"},
                                  headers=bearer(token)), 200)
    if document is not None:
        if not bool((document.get("result") or {}).get("user") == "agent-t23a"):
            failures.append(f"建号响应 result.user 应 agent-t23a，实际 {document.get('result')}")
    if login_token(client, "agent-t23a", "pw-one") is None:
        failures.append("新建账号 agent-t23a 登录失败（建号未实时生效）")

    # 4. 停用即不可登录。
    expect("disable", client.post("/api/users/agent-t23a/disable", headers=bearer(token)), 200)
    denied = client.post("/api/login", json={"user": "agent-t23a", "password": "pw-one"})
    if not bool(denied.status_code == 401):
        failures.append(f"停用后登录应 401，实际 {denied.status_code}：{denied.text[:160]}")

    # 5. 重置口令可登录且解除停用。
    expect("reset-password", client.post("/api/users/agent-t23a/password",
                                         json={"password": "pw-two"}, headers=bearer(token)), 200)
    if login_token(client, "agent-t23a", "pw-two") is None:
        failures.append("重置口令后新口令登录失败（重置未生效或未解除停用）")

    # 6. 错误面。
    expect("重复建号", client.post("/api/users", json={"user": "agent-t23a", "password": "pw-x"},
                                   headers=bearer(token)), 400, "admin.user_exists")
    expect("未知账号 disable", client.post("/api/users/ghost-t23/disable", headers=bearer(token)),
           400, "admin.user_missing")
    expect("未知账号 reset", client.post("/api/users/ghost-t23/password",
                                         json={"password": "pw-x"}, headers=bearer(token)),
           400, "admin.user_missing")
    expect("空口令建号", client.post("/api/users", json={"user": "agent-t23b", "password": ""},
                                     headers=bearer(token)), 400, "admin.password_required")

    # 7. 凭据族：sigt / PAT 一律 403。
    expect("sigt GET /api/users", client.get("/api/users", headers={"Authorization": "sigt " + sigt}), 403)
    expect("sigt POST /api/users", client.post("/api/users", json={"user": "agent-t23c", "password": "pw"},
                                               headers={"Authorization": "sigt " + sigt}), 403)
    expect("PAT GET /api/users", client.get("/api/users", headers=bearer(pat)), 403)

    # 9. 本地 aidev-admin 回归（先执行，审计断言在最后统一核对）。
    env = dict(os.environ)
    completed = subprocess.run(
        [sys.executable, str(platform_root() / "aidev-admin.py"), "create-user",
         "--user", "local-t23", "--password", "pw-local"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if not bool(completed.returncode == 0 and '"ok": true' in completed.stdout):
        failures.append(f"aidev-admin create-user 本地回归失败：{completed.stdout[:160]} {completed.stderr[:160]}")
    completed = subprocess.run(
        [sys.executable, str(platform_root() / "aidev-admin.py"), "list-users"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if not bool(completed.returncode == 0 and "local-t23" in completed.stdout):
        failures.append(f"aidev-admin list-users 本地回归失败：{completed.stdout[:160]}")

    # 8. 审计：远程动作 actor=操作者/source=api；本地动作 actor=local-admin/source=aidev-admin。
    audit_file = authn.audit_path()
    entries = []
    if audit_file.is_file():
        for line in audit_file.read_text(encoding="utf-8").splitlines():
            try:
                entries.append(json.loads(line))
            except ValueError:
                continue
    for action in ("create-user", "disable-user", "reset-password"):
        if not any(e.get("action") == action and e.get("actor") == "op-t23" and e.get("source") == "api"
                   for e in entries):
            failures.append(f"审计缺远程条目 action={action} actor=op-t23 source=api（实际 {entries[-6:]}）")
    if not any(e.get("action") == "create-user" and e.get("actor") == "local-admin"
               and e.get("source") == "aidev-admin" for e in entries):
        failures.append("审计缺本地条目 action=create-user actor=local-admin source=aidev-admin（本地回归）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
