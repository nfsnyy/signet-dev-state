"""case-ship-credential：AC-08——服务端 ship 凭据选用（规格目标红）。

in-proc TestClient（内置项目夹具：project.json 携 code_repo=file:// 远端 + code_class
任务；红态降级直造 code pin）。探针全集：
  1. 内置项目凭据供给通道：POST /api/projects/{id}/configure 携 credentials.code
     → 200（基线红：409 project.builtin_protected——内置不可配凭据，服务端 ship
     无凭据来源）；configure 携 name 改绑仍 409 project.builtin_protected
     （护栏：凭据放行不扩大内置保护面，两态均应为绿）；
  2. 凭据读面：GET credentials 200（护栏）且配置后视图含 code 条目（method 正确、
     无秘密回显）（基线红：配置被拒，视图无 code 条目）；
  3. 凭据选用机制：git_auth_env(builtin, "code") 注入 GIT_ASKPASS 指向内置 code
     askpass 脚本（含秘密、0600）——服务端 push 用项目 code 凭据（基线红：无脚本）；
  4. 秘密卫生：金丝雀秘密只落 git-credentials.json 与 askpass 脚本两个许可存储，
     不进状态仓事件流水/响应体（护栏+目标混合）；
  5. fail-closed：凭据在场但远端不可达 → close --ship 409 ship.push_failed
     （不回落 operator 本机凭据/匿名推送）（基线红：旧路径 200）。
基线红：探针 1/2/3/5——内置项目服务端 ship 凭据通道不存在。
"""

import json
import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-cred-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, bearer, ensure_builtin_record,
    error_code, load_aidev, login_token, make_bound_repo, make_code_remote,
    make_frozen_task, make_operator, push_task_branch, report,
    submit_code_or_pin, verify_upload, write_three_piece, FIXTURE_CASE_OK,
)

CANARY = "t24-canary-secret-9f8e7d6c5b"


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import projects as project_store
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-cred-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin",
                            code_remote_url=remote.as_uri(), with_sink=False)
    ensure_builtin_record(aidev, bound)
    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-7"])])

    # 探针 1：内置项目 credentials-only configure 放行；name 改绑仍保护。
    response = client.post(f"/api/projects/{BUILTIN_PID}/configure",
                           json={"credentials": {"code": {"method": "https_pat", "secret": CANARY}}},
                           headers=bearer(token))
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"内置项目 credentials configure 应 200，实际 HTTP {response.status_code} "
                        f"code={error_code(response.json())}——内置服务端 ship 无凭据供给通道")
    response = client.post(f"/api/projects/{BUILTIN_PID}/configure",
                           json={"name": "renamed-builtin"}, headers=bearer(token))
    if not bool(response.status_code == 409
                and error_code(response.json()) == "project.builtin_protected"):
        failures.append(f"内置项目 name 改绑应仍 409 project.builtin_protected，实际 HTTP "
                        f"{response.status_code}（凭据放行不得扩大保护面）")

    # 探针 2：凭据读面。
    response = client.get(f"/api/projects/{BUILTIN_PID}/credentials", headers=bearer(token))
    view = ((response.json() or {}).get("result") or {}).get("credentials") or []
    if not bool(response.status_code == 200):
        failures.append(f"GET credentials 应 200，实际 HTTP {response.status_code}")
    code_entries = [entry for entry in view if entry.get("repo") == "code"]
    if not bool(code_entries and code_entries[0].get("method") == "https_pat"
                and "secret" not in code_entries[0]):
        failures.append(f"凭据视图应含 code 条目（method=https_pat、无秘密回显），实际 {view}")

    # 探针 3：凭据选用机制——git_auth_env 注入 code askpass。
    env = project_store.git_auth_env(BUILTIN_PID, "code")
    askpass = env.get("GIT_ASKPASS")
    script = Path(askpass) if askpass else None
    if not bool(script and script.is_file() and CANARY in script.read_text(encoding="utf-8")):
        failures.append(f"git_auth_env(builtin, code) 应注入含秘密的 GIT_ASKPASS 脚本，实际 {askpass}")
    if not bool(env.get("GIT_TERMINAL_PROMPT") == "0"):
        failures.append("git_auth_env 应 GIT_TERMINAL_PROMPT=0 fail-closed")

    # 探针 4：秘密卫生——金丝雀只落许可存储。
    credentials_file = project_store.credentials_path()
    stored = credentials_file.read_text(encoding="utf-8") if credentials_file.is_file() else ""
    if not bool(CANARY in stored):
        failures.append("金丝雀秘密未落 git-credentials.json（许可存储一）")
    events_blob = b""
    from aidev.domain import event_path
    events_file = event_path(bound)
    if events_file.is_file():
        events_blob = events_file.read_bytes()
    if not bool(CANARY.encode() not in events_blob):
        failures.append("金丝雀秘密泄漏进状态仓事件流水")

    # 探针 5：fail-closed——凭据在场但远端不可达 → 409 ship.push_failed。
    task1 = make_frozen_task(bound, aidev, three_piece, title="t24-cred-ship", code_class=True)
    commit1 = push_task_branch(remote, seed, task1)
    code1 = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task1}", "commit_hash": commit1}
    submit_code_or_pin(bound, aidev, task1, code1)
    status, document = verify_upload(client, bound, task1, token, code=code1)
    if not bool(status == 200):
        failures.append(f"verify 应 200，实际 HTTP {status}：{str(document)[:200]}")
    offline = remote.with_name(remote.name + ".offline")
    remote.rename(offline)
    try:
        response = client.post(f"/api/tasks/{task1}/close",
                               json={"decision": "accept", "ship": True, "repo": BUILTIN_PID},
                               headers=bearer(token))
    finally:
        offline.rename(remote)
    try:
        document = response.json()
    except ValueError:
        document = None
    if not bool(response.status_code == 409 and error_code(document) == "ship.push_failed"):
        failures.append(f"远端不可达 close --ship 应 409 ship.push_failed（fail-closed），实际 HTTP "
                        f"{response.status_code} code={error_code(document)}")
    if not bool(CANARY not in json.dumps(document or {})):
        failures.append("金丝雀秘密泄漏进 close 响应体")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())