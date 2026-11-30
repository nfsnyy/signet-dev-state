"""AC-05（must）：既有 handoff 派活流不回归 + 凭票零登录归因派生。

修正案二旅程（签发时钉死执行者）：
1. operator 交互会话 claim Draft 任务 obo=spec-t28exec → 200 携 sigt；
   task.claimed 事件 actor=签发人、obo=执行者（签发时钉死；基线 obo=签发人 → 红）。
2. 执行者仅凭 sigt（无 login Bearer、无 client.json、无 body obo）claim --handoff
   → 服务端 obo 派生自最近一次 claim 记录 → 与钉死执行者一致 → lease.renewed
   （非二次 task.claimed；基线归因回落签发人 → 红）。
3. 更换执行者走委托转交通道：新执行者携 sigt 并声明 obo=spec-t28other →
   task.claimed 事件 obo=新执行者（委托转交，不回退）。
4. sigt 直通道 submit（无 workspace、五段报告）受理。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t28_common import (  # noqa: E402
    EXECUTOR_USER, OPERATOR_PASSWORD, OPERATOR_USER, bearer, claim_task,
    events_line_count, five_segment_report, last_events, load_aidev,
    login_token, make_bound_repo, make_operator, make_task,
    rehome_private_home, report, sigt_headers, task_metadata,
)

SECOND_EXECUTOR = "spec-t28other"


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t28-handoff-home-")
    root = Path(tempfile.mkdtemp(prefix="t28-handoff-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        return report(False, ["夹具 operator 登录失败（环境异常）"], started, stage="fixture")
    headers = bearer(token)

    task = make_task(bound, aidev, "t28-handoff-main", state="Draft")

    # 探针 1：operator 委托 claim（Draft 预冻结），签发时钉死执行者。
    response = claim_task(client, headers, task, body={"on_behalf_of": EXECUTOR_USER})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        return report(False, [f"夹具委托 claim 失败：{response.status_code} {response.text[:200]}"],
                      started, stage="fixture")
    sigt = response.json()["result"]["handoff_token"]
    recent = last_events(bound, aidev, task, limit=1)
    if not recent:
        return report(False, ["夹具无 claim 事件"], started, stage="fixture")
    if recent[0].get("actor") != OPERATOR_USER:
        failures.append(f"委托 claim 事件 actor 应=签发人，实际 {recent[0].get('actor')}")
    if recent[0].get("on_behalf_of") != EXECUTOR_USER:
        failures.append(f"委托 claim 事件 obo 应钉死=执行者 {EXECUTOR_USER}，实际 "
                        f"{recent[0].get('on_behalf_of')}")

    # 探针 2：钉死执行者零登录接管 → 续期（非二次 claimed）。
    lease_before = dict(task_metadata(bound, task).get("lease") or {})
    events_before = events_line_count(bound, aidev)
    response = claim_task(client, sigt_headers(sigt), task, body={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"执行者 sigt 接管应 200：{response.status_code} {response.text[:200]}")
    else:
        if not response.json()["result"].get("package"):
            failures.append("接管响应任务包缺失")
        lease_after = dict(task_metadata(bound, task).get("lease") or {})
        if not lease_after.get("expires_at", "") > lease_before.get("expires_at", ""):
            failures.append("接管后续期：expires_at 未顺延")
        recent = last_events(bound, aidev, task, limit=3)
        types = [event.get("event_type") for event in recent]
        if "lease.renewed" not in types:
            failures.append(f"钉死执行者接管应落 lease.renewed，近事件 {types}")
        claimed = [event for event in recent if event.get("event_type") == "task.claimed"]
        if len(claimed) != 1:
            failures.append(f"钉死执行者接管不应新增 task.claimed，近事件 claimed 数={len(claimed)}")
        renew = [event for event in recent if event.get("event_type") == "lease.renewed"]
        if renew and renew[-1].get("on_behalf_of") != EXECUTOR_USER:
            failures.append(f"续期事件 obo 应=执行者，实际 {renew[-1].get('on_behalf_of')}")
        if events_line_count(bound, aidev) != events_before + 1:
            failures.append("接管应恰好新增 1 条事件")

    # 探针 3：更换执行者走委托转交通道。
    response = claim_task(client, sigt_headers(sigt), task,
                          body={"on_behalf_of": SECOND_EXECUTOR})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"换执行者委托转交应 200：{response.status_code} {response.text[:200]}")
    else:
        recent = last_events(bound, aidev, task, limit=1)
        if recent[0].get("event_type") != "task.claimed":
            failures.append(f"委托转交应落 task.claimed，实际 {recent[0].get('event_type')}")
        if recent[0].get("on_behalf_of") != SECOND_EXECUTOR:
            failures.append(f"委托转交事件 obo 应=新执行者，实际 {recent[0].get('on_behalf_of')}")

    # 探针 4：sigt 直通道 submit 受理。
    report_file = json.dumps(five_segment_report(), ensure_ascii=False).encode("utf-8")
    response = client.post(
        f"/api/tasks/{task}/submission", headers=sigt_headers(sigt),
        files={"report": ("report.json", report_file, "application/json")})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        failures.append(f"sigt 直通道 submit 应受理：{response.status_code} {response.text[:200]}")

    return report(not failures, failures, started, stage="assert",
                  case="case-handoff-delegation-regression")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture"}, ensure_ascii=False))
        sys.exit(1)
