"""AC-03（must）：sigt-reissue 按最近一次 claim 记录确定性重铸，取消自由 --actor。

探针（in-proc TestClient + CLI 子进程；目标红=派生缺失、响应 actor 随请求漂移）：
0. 夹具：op-t28 claim（obo=spec-t28exec）→ 事件 actor=签发人 obo=执行者，handoff_token 留样。
1. POST /sigt 无 actor 字段 → 200，响应 actor=签发人（派生自 claim 记录）、repo=任务
   所属项目、sigt 与 claim 时 handoff_token 逐字一致（基线 422 actor 必填 → 红）。
2. POST /sigt 携带伪造 actor → 响应 actor 仍=签发人（自由 --actor 不采纳；基线响应
   actor=伪造值 → 红）。
3. 连续两次重发逐字一致（T23 确定性不回退）。
4. 授权面：sigt 凭据重发 → 403 authz.operator_only；PAT 凭据重发 → 403（家族码）。
5. 无 claim 记录任务重发 → 409 claim.not_claimed（提案码，裁决项 §8-6；基线 200 → 红）。
6. CLI 子进程 `sigt-reissue --actor x` → argparse 拒绝（exit 2 + unrecognized
   arguments；基线参数存在 → 红）。
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import (  # noqa: E402
    EXECUTOR_USER, OPERATOR_PASSWORD, OPERATOR_USER, bearer, claim_task,
    last_events, load_aidev, login_token, make_bound_repo, make_operator,
    make_task, platform_root, rehome_private_home, report, sigt_headers,
)


def _cli_probe_sigt_reissue(task_id):
    """CLI 子进程：带 --actor 调 sigt-reissue。目标 exit 2（参数已移除）。"""
    env = dict(os.environ)
    env["SIGNET_BASE_URL"] = "http://127.0.0.1:9"
    result = subprocess.run(
        [sys.executable, str(platform_root() / "aidev-agent.py"), "sigt-reissue",
         "--task-id", task_id, "--actor", "mallory"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=60, env=env)
    return result.returncode, (result.stderr or "")[-300:]


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-reissue-home-")
    root = Path(tempfile.mkdtemp(prefix="t28-reissue-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = bearer(token)

    task_a = make_task(bound, aidev, "t28-reissue-main", state="Ready")
    response = claim_task(client, headers, task_a, body={"on_behalf_of": EXECUTOR_USER})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"夹具 claim 失败：{response.status_code} {response.text[:200]}"],
                      started, stage="fixture")
    claim_token = response.json()["result"]["handoff_token"]
    recent = last_events(bound, aidev, task_a, limit=1)
    if not recent or recent[0].get("actor") != OPERATOR_USER:
        return report(False, ["夹具 claim 事件 actor 不符（环境异常）"], started, stage="fixture")

    # 探针 1：无 actor 字段 → 200 派生。
    first_sigt = None
    response = client.post(f"/api/tasks/{task_a}/sigt", headers=headers, json={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"无 actor 重发应 200：{response.status_code} {response.text[:200]}")
    else:
        result = response.json()["result"]
        if result.get("actor") != OPERATOR_USER:
            failures.append(f"重发 actor 应派生=签发人 {OPERATOR_USER}，实际 {result.get('actor')}")
        if result.get("task_id") != task_a:
            failures.append("重发响应 task_id 回显不符")
        if result.get("repo") != "project-t28-fixture":
            failures.append(f"重发 repo 应=project-t28-fixture，实际 {result.get('repo')}")
        if result.get("sigt") != claim_token:
            failures.append("重发 sigt 与 claim 时 handoff_token 不逐字一致")
        first_sigt = result.get("sigt")

    # 探针 2：伪造 actor 不采纳。
    response = client.post(f"/api/tasks/{task_a}/sigt", headers=headers,
                           json={"actor": "mallory"})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"携 actor 重发应 200：{response.status_code} {response.text[:200]}")
    elif response.json()["result"].get("actor") != OPERATOR_USER:
        failures.append(f"伪造 actor 被采纳：{response.json()['result'].get('actor')}")

    # 探针 3：确定性。
    response = client.post(f"/api/tasks/{task_a}/sigt", headers=headers, json={})
    again = (response.json().get("result") or {}).get("sigt") if response.status_code == 200 else None
    if first_sigt and again != first_sigt:
        failures.append("两次重发不逐字一致")

    # 探针 4：授权面（sigt/PAT 一律 403）。
    response = client.post(f"/api/tasks/{task_a}/sigt", headers=sigt_headers(claim_token), json={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.operator_only"):
        failures.append(f"sigt 凭据重发应 403 authz.operator_only，实际 "
                        f"{response.status_code} {error_code}")
    pat = authn.mint_pat(OPERATOR_USER, ["requirement:create"], OPERATOR_USER,
                         datetime.now(timezone.utc) + timedelta(hours=1))
    authn.register_pat(OPERATOR_USER, "t28-reissue-probe", ["requirement:create"],
                       OPERATOR_USER, "24h", pat)
    response = client.post(f"/api/tasks/{task_a}/sigt", headers=bearer(pat), json={})
    if response.status_code != 403:
        failures.append(f"PAT 凭据重发应 403，实际 {response.status_code}")

    # 探针 5：无 claim 记录任务拒发。
    task_b = make_task(bound, aidev, "t28-reissue-never", state="Ready")
    response = client.post(f"/api/tasks/{task_b}/sigt", headers=headers, json={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 409 and error_code == "claim.not_claimed"):
        failures.append(f"无 claim 记录重发应 409 claim.not_claimed，实际 "
                        f"{response.status_code} {error_code}")

    # 探针 6：CLI 自由 --actor 移除。
    rc, stderr_tail = _cli_probe_sigt_reissue(task_a)
    if not bool(rc == 2 and "unrecognized arguments" in stderr_tail):
        failures.append(f"CLI sigt-reissue --actor 应 argparse 拒绝（exit 2），实际 rc={rc} "
                        f"stderr={stderr_tail[-120:]}")

    return report(not failures, failures, started, stage="assert", case="case-sigt-reissue-derived")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
