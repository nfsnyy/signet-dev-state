"""AC-05（must-not 守护，现行即绿）：claim 响应补包不附带 claim 安全模型变化。

探针（in-proc TestClient；基线与修复后均须全绿）：
1. 匿名 POST /claims → 401（未变）。
2. 编排账号 Bearer claim Ready 任务 → 200，既有六键语义与类型逐项不变
   （task_id/state/lease/handoff_token/authoritative/commit）。
3. 编排账号 Bearer claim Draft 任务 → 200（T6 编排预冻结领取语义未变）。
4. 错项目 sigt 接管 → 403 authz.project_denied（T17 项目绑定校验未变）。
"""
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, load_aidev, login_token, make_bound_repo,
    make_operator, make_pinned_task, rehome_private_home, report,
)


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t27-auth-home-")
    root = Path(tempfile.mkdtemp(prefix="t27-auth-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    anonymous = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = {"Authorization": "Bearer " + token}

    ready_task, _ = make_pinned_task(bound, aidev, "t27-auth-ready", state="Ready")
    draft_task, _ = make_pinned_task(bound, aidev, "t27-auth-draft", state="Draft")

    response = anonymous.post(f"/api/tasks/{ready_task}/claims", json={})
    if response.status_code != 401:
        failures.append(f"匿名 claims 应 401，实际 {response.status_code}")

    response = client.post(f"/api/tasks/{ready_task}/claims", headers=headers, json={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"编排账号 claim Ready 应 200：{response.status_code} {response.text[:200]}")
    else:
        result = response.json()["result"]
        expected_types = {"task_id": str, "state": str, "lease": dict,
                          "handoff_token": str, "authoritative": bool, "commit": str}
        for key, kind in expected_types.items():
            if key not in result:
                failures.append(f"响应缺既有键 {key}")
            elif not isinstance(result[key], kind):
                failures.append(f"既有键 {key} 类型漂移：应 {kind.__name__}，实际 {type(result[key]).__name__}")
        if result.get("authoritative") is not True:
            failures.append("authoritative 应为 True")

    response = client.post(f"/api/tasks/{draft_task}/claims", headers=headers, json={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"编排账号 claim Draft 应 200：{response.status_code} {response.text[:200]}")

    foreign = authn.mint_sigt(ready_task, OPERATOR_USER, "project-t27-nonexistent")
    response = client.post(f"/api/tasks/{ready_task}/claims",
                           headers={"Authorization": "sigt " + foreign}, json={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.project_denied"):
        failures.append(f"错项目 sigt 应 403 authz.project_denied，实际 {response.status_code} {error_code}")

    return report(not failures, failures, started, stage="assert", case="case-claims-auth-unchanged")


if __name__ == "__main__":
    sys.exit(main())
