"""case-behavior-smoke：AC-03 零行为变化之活面冒烟——路由/鉴权矩阵/错误码
（must，现行即绿；模块化前后必须以同一钉名结果全绿）。

隔离纪律：本案在进程入口先把 USERPROFILE/HOME 指向私有临时目录，再导入
aidev——账号表、项目注册表、服务端 secret 全部落在私目录，确保 ensure_builtin
不会污染被测服务共享数据目录（T20 起草期实测教训：默认 HOME 下重复运行会把
假 builtin 注册进共享注册表并把真实内置项目挤成非内置）。

探针全集（TestClient 进程内打真实 ASGI 应用，临时绑定状态仓，全部钉名断言）：
  公开面    1. GET /api/health 匿名 200
            2. GET /api/norms/prototype/index.html 匿名 200（ASCII 规范名；中文
               规范名的 X-Signet-Norm 头在 in-proc httpx 下编码受限，真实 HTTP
               由 T18 norms 回归案覆盖，本案不重复）
            3. GET /api/skill 匿名 200
            4. GET /guide 匿名 200
            5. GET /api/tasks/{id} 匿名（公开读语义）404 task.not_found
  匿名拒绝  6. GET /api/tasks 匿名 401 auth.required
            7. POST /api/tasks 匿名 401 auth.required
            8. GET / 匿名 302 落 /login
  错误码    9. POST /api/login 错误口令 401 auth.invalid_credentials
  用户令牌 10. POST /api/tasks repo=盘符路径 400 repo.invalid_identifier
            11. POST /api/tasks repo=未知逻辑 id 404 repo.not_found
            12. POST /api/requirements 缺字段 400 request.invalid
            13. GET /api/tasks?repo=盘符路径 400 repo.invalid_identifier
  PAT     14. 签发 PAT 后对 GET /api/tasks 403 authz.pat_scope_denied
  sigt    15. sigt 打 operator 端点 POST /api/tasks 403 authz.operator_only
            16. sigt 跨任务读 GET /api/tasks/{other} 403 authz.task_mismatch
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t20-smoke-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t20_common import load_aidev, report  # noqa: E402


class Probe:
    def __init__(self):
        load_aidev()
        from aidev import authn
        self.authn = authn
        from aidev.web.app import create_app
        from starlette.testclient import TestClient

        self.temporary = tempfile.TemporaryDirectory(prefix="t20-smoke-")
        bound = Path(self.temporary.name) / "bound-state"
        bound.mkdir()
        sink = Path(self.temporary.name) / "sink.git"
        subprocess.run(["git", "init", "--bare", "--initial-branch=main", str(sink)],
                       check=True, capture_output=True)
        subprocess.run(["git", "init", "--initial-branch=main", str(bound)],
                       check=True, capture_output=True)
        (bound / "project.json").write_text(
            json.dumps({"project_id": "project-t20-smoke", "name": "smoke", "owner": "owner-x"}) + "\n",
            encoding="utf-8")
        subprocess.run(["git", "-C", str(bound), "add", "-A"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(bound), "commit", "-m", "init"],
                       check=True, capture_output=True)
        # builtin 记录的 state_repo 取 origin（有 remote 时）；挂 bare sink 使
        # pat.issued 事件的 auto-push 语义与既有测试一致（helpers 同款结构）。
        subprocess.run(["git", "-C", str(bound), "remote", "add", "origin", str(sink)],
                       check=True, capture_output=True)
        subprocess.run(["git", "-C", str(bound), "push", "-u", "origin", "main"],
                       check=True, capture_output=True)
        self.client = TestClient(create_app(str(bound)))
        self.user_token = self.authn.create_session("owner-x")

    def close(self):
        self.temporary.cleanup()

    def expect(self, failures, label, response, status, code=None):
        if not bool(response.status_code == status):
            failures.append(f"{label}: 期望 {status} 实际 {response.status_code} 体={response.text[:200]}")
            return
        if code is not None:
            content_type = response.headers.get("content-type", "")
            body = response.json() if content_type.startswith("application/json") else {}
            actual = (body.get("error") or {}).get("code")
            if not bool(actual == code):
                failures.append(f"{label}: 期望错误码 {code} 实际 {actual} 体={response.text[:200]}")


def main():
    started = time.monotonic()
    failures = []
    probe = Probe()
    try:
        client = probe.client
        bearer = {"Authorization": "Bearer " + probe.user_token}

        # 公开面
        probe.expect(failures, "health 匿名", client.get("/api/health"), 200)
        probe.expect(failures, "norms 匿名", client.get("/api/norms/prototype/index.html"), 200)
        probe.expect(failures, "skill 匿名", client.get("/api/skill"), 200)
        probe.expect(failures, "guide 匿名", client.get("/guide"), 200)
        probe.expect(failures, "任务详情公开读", client.get("/api/tasks/task-none"), 404, "task.not_found")

        # 匿名拒绝
        probe.expect(failures, "任务列表匿名", client.get("/api/tasks"), 401, "auth.required")
        probe.expect(failures, "建任务匿名", client.post("/api/tasks", json={"title": "x", "requirement": "y"}),
                     401, "auth.required")
        redirected = client.get("/", follow_redirects=False)
        if not bool(redirected.status_code == 302 and redirected.headers.get("location", "").startswith("/login")):
            failures.append(f"概况页匿名未 302 落 /login: {redirected.status_code}")

        # 错误码
        probe.expect(failures, "错误口令登录",
                     client.post("/api/login", json={"user": "owner-x", "password": "wrong-password"}),
                     401, "auth.invalid_credentials")

        # 用户令牌 + repo 解析次序
        probe.expect(failures, "路径形态 repo 拒绝",
                     client.post("/api/tasks", json={"title": "x", "requirement": "y", "repo": "C:/Temp/x"},
                                 headers=bearer),
                     400, "repo.invalid_identifier")
        probe.expect(failures, "未知逻辑 repo",
                     client.post("/api/tasks", json={"title": "x", "requirement": "y", "repo": "project-nope"},
                                 headers=bearer),
                     404, "repo.not_found")
        probe.expect(failures, "缺字段需求建单", client.post("/api/requirements", json={}, headers=bearer),
                     400, "request.invalid")
        probe.expect(failures, "查询参数路径形态 repo",
                     client.get("/api/tasks", params={"repo": "C:\\Temp\\x"}, headers=bearer),
                     400, "repo.invalid_identifier")

        # PAT 边界
        project = client.get("/api/project", headers=bearer).json()["result"]["project"]
        issued = client.post("/api/pats", json={
            "project_id": project["project_id"], "label": "smoke-agent",
            "scope": ["requirement:create"], "expires_in": "24h",
        }, headers=bearer)
        probe.expect(failures, "PAT 签发", issued, 200)
        if issued.status_code == 200:
            pat_token = issued.json()["result"]["token"]
            probe.expect(failures, "PAT 任务读拒绝",
                         client.get("/api/tasks", headers={"Authorization": "Bearer " + pat_token}),
                         403, "authz.pat_scope_denied")

            # sigt 边界（复用已建项目上下文）
            sigt = probe.authn.mint_sigt("task-bound", "agent-x", project["project_id"])
            probe.expect(failures, "sigt operator 端点拒绝",
                         client.post("/api/tasks", json={"title": "x", "requirement": "y"},
                                     headers={"Authorization": "Bearer " + sigt}),
                         403, "authz.operator_only")
            probe.expect(failures, "sigt 跨任务读拒绝",
                         client.get("/api/tasks/task-other", headers={"Authorization": "Bearer " + sigt}),
                         403, "authz.task_mismatch")
    finally:
        probe.close()

    return report(not failures, failures, started)


if __name__ == "__main__":
    sys.exit(main())
