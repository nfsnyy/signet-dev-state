"""AC-08 回归：T17 项目注册、不可改绑、凭据只写、公开健康面保持。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t18_common import Checker, Flow, request  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    flow = Flow(checker, "regression-t17")
    try:
        status, body = request("GET", "/api/health")
        checker.expect(status == 200, "health 匿名 200 回归", {"status": status, "body": body})
        if not flow.setup_project():
            return checker.emit(stage="fixture")
        status, detail = request("GET", f"/api/projects/{flow.pid}", bearer=flow.bearer)
        project = (detail.get("result") or {}).get("project") or {}
        checker.expect(status == 200 and project.get("code_repo") == flow.code_remote.resolve().as_uri(),
                       "T17 项目详情与 code_repo 保持", {"status": status, "body": detail})
        status, body = request("POST", f"/api/projects/{flow.pid}/configure", bearer=flow.bearer,
                               fields={"state_repo": flow.state.resolve().as_uri()})
        checker.reject(status, body, "project.repo_immutable", "T17 仓库不可改绑")
        secret = "t18-regression-secret"
        status, body = request("POST", f"/api/projects/{flow.pid}/configure", bearer=flow.bearer,
                               fields={"credentials": {"code": {"method": "https_pat", "secret": secret}}})
        checker.expect(status == 200 and secret not in str(body), "T17 服务端凭据只写不回显", body)
        status, credentials = request("GET", f"/api/projects/{flow.pid}/credentials", bearer=flow.bearer)
        checker.expect(status == 200 and secret not in str(credentials), "T17 凭据元数据列表零秘密", credentials)
        status, body = request("GET", "/api/tasks")
        checker.expect(status == 401, "任务列表匿名 401 回归", {"status": status, "body": body})
    finally:
        flow.cleanup()
    return checker.emit(case="case-regression-t17")


if __name__ == "__main__":
    sys.exit(main())
