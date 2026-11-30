"""AC-04（must）：越权零副作用守护（现行即绿家族）。

探针（in-proc TestClient；基线与修复后均须全绿）：
1. 错任务 sigt 打 claims → 403 authz.task_mismatch。
2. 错任务 sigt 打 submission → 403 authz.task_mismatch。
3. 跨项目 sigt（repo=project-t28-foreign）打 claims → 403 authz.project_denied。
4. sigt 打 operator 面端点 POST /api/sync → 403 authz.operator_only。
全部探针后：两任务账本零变更（events 行数/metadata/git HEAD 三不变）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import (  # noqa: E402
    FOREIGN_PROJECT, OPERATOR_PASSWORD, OPERATOR_USER, bearer, claim_task,
    events_line_count, five_segment_report, git_head, load_aidev, login_token,
    make_account, make_bound_repo, make_operator, make_task,
    rehome_private_home, report, sigt_headers, task_metadata,
)


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-overreach-home-")
    root = Path(tempfile.mkdtemp(prefix="t28-overreach-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import authn
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    make_account("op-t28b", "op-t28b-pass")
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    token_b = login_token(client, "op-t28b", "op-t28b-pass")
    if not token or not token_b:
        return report(False, ["夹具登录失败（环境异常）"], started, stage="fixture")

    task_a = make_task(bound, aidev, "t28-ov-A", state="Ready")
    task_b = make_task(bound, aidev, "t28-ov-B", state="Ready")
    response = claim_task(client, bearer(token), task_a)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"夹具 claim A 失败：{response.text[:200]}"], started, stage="fixture")
    sigt_a = response.json()["result"]["handoff_token"]
    response = claim_task(client, bearer(token_b), task_b)
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"夹具 claim B 失败：{response.text[:200]}"], started, stage="fixture")
    sigt_b = response.json()["result"]["handoff_token"]

    before_a = (events_line_count(bound, aidev), dict(task_metadata(bound, task_a)), git_head(bound))
    before_b = (events_line_count(bound, aidev), dict(task_metadata(bound, task_b)), git_head(bound))

    # 探针 1：错任务 sigt 打 claims。
    response = claim_task(client, sigt_headers(sigt_b), task_a)
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.task_mismatch"):
        failures.append(f"错任务 sigt 打 claims 应 403 authz.task_mismatch，实际 "
                        f"{response.status_code} {error_code}")

    # 探针 2：错任务 sigt 打 submission。
    report_file = json.dumps(five_segment_report(), ensure_ascii=False).encode("utf-8")
    response = client.post(
        f"/api/tasks/{task_a}/submission", headers=sigt_headers(sigt_b),
        files={"report": ("report.json", report_file, "application/json")})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.task_mismatch"):
        failures.append(f"错任务 sigt 打 submission 应 403 authz.task_mismatch，实际 "
                        f"{response.status_code} {error_code}")

    # 探针 3：跨项目 sigt。
    foreign = authn.mint_sigt(task_a, OPERATOR_USER, FOREIGN_PROJECT)
    response = claim_task(client, sigt_headers(foreign), task_a)
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.project_denied"):
        failures.append(f"跨项目 sigt 应 403 authz.project_denied，实际 "
                        f"{response.status_code} {error_code}")

    # 探针 4：sigt 打 operator 面端点。
    response = client.post("/api/sync", headers=sigt_headers(sigt_a), json={})
    error_code = ((response.json() or {}).get("error") or {}).get("code")
    if not bool(response.status_code == 403 and error_code == "authz.operator_only"):
        failures.append(f"sigt 打 /api/sync 应 403 authz.operator_only，实际 "
                        f"{response.status_code} {error_code}")

    after_a = (events_line_count(bound, aidev), dict(task_metadata(bound, task_a)), git_head(bound))
    after_b = (events_line_count(bound, aidev), dict(task_metadata(bound, task_b)), git_head(bound))
    if after_a != before_a:
        failures.append(f"任务 A 越权探针后账本有副作用：{before_a[0]}→{after_a[0]} 事件、"
                        f"HEAD {before_a[2][:8]}→{after_a[2][:8]}")
    if after_b != before_b:
        failures.append(f"任务 B 越权探针后账本有副作用：{before_b[0]}→{after_b[0]} 事件、"
                        f"HEAD {before_b[2][:8]}→{after_b[2][:8]}")

    return report(not failures, failures, started, stage="assert", case="case-sigt-overreach")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
