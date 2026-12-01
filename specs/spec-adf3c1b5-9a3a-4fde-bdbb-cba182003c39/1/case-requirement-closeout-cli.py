"""AC-04（#76）：operator 需求关账仪仗——CLI 增 requirement-closeout 动词
（结算门同 API：confirmed + 条目覆盖率 100%）+ operator skill 组卡/收官节
「需求关账检查」条目。

§15 #76：closeout 仅在 API 面，CLI 动词表与 skill 组卡节均无收口仪仗——需求
做完后 confirmed 态滞留（2026-12-01 四需求实证，owner 手工补关）。「撤回 confirm」
通道不在本案（随 requirement-incremental-confirm）。

探针（静态锚 + build_request 映射 + in-proc 端点门矩阵；基线红=动词/锚/映射缺席）：
P1 静态锚：cli.py 注册 requirement-closeout（--requirement 必填）；requests.py 映射
   POST /api/requirements/{id}/closeout；operator SKILL.md 动词表+「需求关账检查」
   条目在场；command-templates.md 增关账模板节。
P2 build_request 映射：parse_args → build_request → method=POST、
   path=/api/requirements/<id>/closeout[?repo=...]（带/不带 --repo 两形态）。
P3 死端口分发：CLI 子进程 requirement-closeout 走到网络层（exit 3 不可达），
   非 argparse exit 2（参数面成立）。
P4 端点门 parity（in-proc TestClient，案级绑定仓真实写）：
   draft → requirement.invalid_state；confirmed+覆盖率<100% → requirement.not_closable；
   confirmed+100% → status closed + requirement.closed 事件在场；
   sigt 凭据 → 403 authz.session_required（同 API 授权面）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t32_common import (  # noqa: E402
    AGENT_LABEL, OPERATOR_PASSWORD, OPERATOR_USER, assert_tokens, bearer, cli_run,
    fixture_fail, load_aidev, make_account, make_bound_repo, make_task,
    rehome_private_home, report, set_task_state,
)

REQ_FULL = "req-closeout-full"
REQ_PARTIAL = "req-closeout-partial"


def main():
    started = time.monotonic()
    case = "case-requirement-closeout-cli"
    failures = []
    rehome_private_home("t32-closeout-home-")
    root = Path(tempfile.mkdtemp(prefix="t32-closeout-"))
    try:
        bound = make_bound_repo(root)
        aidev = load_aidev()
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        app = create_app(str(bound))
        client = TestClient(app)
        from case_t32_common import login_token
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
        headers = bearer(token)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    # P1 静态锚。
    try:
        from case_t32_common import read_platform_text
        cli_source = read_platform_text("signet_client/cli.py")
        requests_source = read_platform_text("signet_client/requests.py")
        skill_source = read_platform_text("skills/aidev-operator/SKILL.md")
        templates_source = read_platform_text("skills/aidev-operator/references/command-templates.md")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具读取平台文件失败：{error!r}", started, case)
    assert_tokens(cli_source, ["requirement-closeout", '"requirement-closeout"'], [], "cli.py", failures)
    assert_tokens(requests_source, ["/closeout"], [], "requests.py", failures)
    assert_tokens(skill_source, ["requirement-closeout", "需求关账检查"], [], "operator SKILL.md", failures)
    assert_tokens(templates_source, ["requirement-closeout", "需求关账"], [], "command-templates.md", failures)

    # P2 build_request 映射（基线 parse_args 即 SystemExit 2 → 真红）。
    try:
        from signet_client.cli import parser_for
        from signet_client.requests import build_request
        parser = parser_for("operator")
        args = parser.parse_args(["requirement-closeout", "--requirement", REQ_FULL,
                                  "--repo", "project-t32-fixture"])
        method, path, _fields, _files = build_request("operator", args)
        if not bool(method == "POST" and path == f"/api/requirements/{REQ_FULL}/closeout?repo=project-t32-fixture"):
            failures.append(f"P2 带 --repo 映射不符：{method} {path}")
        args = parser.parse_args(["requirement-closeout", "--requirement", REQ_FULL])
        method, path, _fields, _files = build_request("operator", args)
        if not bool(method == "POST" and path == f"/api/requirements/{REQ_FULL}/closeout"):
            failures.append(f"P2 不带 --repo 映射不符：{method} {path}")
    except SystemExit:
        failures.append("P2 requirement-closeout 未注册（parse_args SystemExit 2）")
    except Exception as error:  # noqa: BLE001
        failures.append(f"P2 映射探测异常：{error!r}")

    # P3 死端口分发（exit 3 服务不可达=参数面成立且已组请求）。
    rc, _out, err = cli_run(
        ["aidev-operator.py", "requirement-closeout", "--requirement", REQ_FULL],
        env_extra={"SIGNET_BASE_URL": "http://127.0.0.1:9"})
    if not bool(rc == 3 and "无法连接" in err):
        failures.append(f"P3 死端口应 exit 3（不可达），实际 rc={rc} err={err[-160:]}")

    # P4 端点门矩阵。
    try:
        response = client.post("/api/requirements", headers=headers, json={
            "requirement_id": REQ_FULL, "title": "t32 closeout full",
            "body": "关账全覆盖夹具需求",
            "entries": [{"id": "REQ-1", "text": "条目一"}]})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(f"P4 夹具建需求失败：{response.status_code} {response.text[:200]}")
        response = client.post("/api/requirements", headers=headers, json={
            "requirement_id": REQ_PARTIAL, "title": "t32 closeout partial",
            "body": "关账偏覆盖夹具需求",
            "entries": [{"id": "REQ-1", "text": "条目一"}, {"id": "REQ-2", "text": "条目二"}]})
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(f"P4 夹具建需求( partial )失败：{response.status_code} {response.text[:200]}")

        # draft 态关账 → invalid_state。
        response = client.post(f"/api/requirements/{REQ_FULL}/closeout", headers=headers)
        err_code = ((response.json() or {}).get("error") or {}).get("code")
        if not bool(err_code == "requirement.invalid_state"):
            failures.append(f"P4 draft 关账应 requirement.invalid_state，实际 {response.status_code} {err_code}")

        # submit → confirm（全量清单原子比对）。
        for req_id, entries in ((REQ_FULL, ["REQ-1"]), (REQ_PARTIAL, ["REQ-1", "REQ-2"])):
            response = client.post(f"/api/requirements/{req_id}/submission", headers=headers)
            if not bool(response.status_code == 200 and response.json().get("ok") is True):
                failures.append(f"P4 submit 失败 {req_id}：{response.text[:200]}")
            response = client.post(f"/api/requirements/{req_id}/confirm", headers=headers,
                                   json={"entries": entries})
            if not bool(response.status_code == 200 and response.json().get("ok") is True):
                failures.append(f"P4 confirm 失败 {req_id}：{response.text[:200]}")

        # 覆盖率夹具：REQ_FULL 的 REQ-1 由 Done 任务承载（100%）；
        # REQ_PARTIAL 仅 REQ-1 被承载（1/2=偏覆盖）。
        carrier = make_task(bound, aidev, "t32-closeout-carrier")
        from aidev.taskfile import read_task, write_task
        meta, body = read_task(bound / "tasks" / carrier / "task.md")
        meta["req_items"] = ["REQ-1"]
        meta["requirement"] = REQ_FULL
        write_task(bound / "tasks" / carrier / "task.md", meta, body)
        set_task_state(bound, carrier, state="Done")
        carrier_partial = make_task(bound, aidev, "t32-closeout-carrier-partial")
        meta, body = read_task(bound / "tasks" / carrier_partial / "task.md")
        meta["req_items"] = ["REQ-1"]
        meta["requirement"] = REQ_PARTIAL
        write_task(bound / "tasks" / carrier_partial / "task.md", meta, body)
        set_task_state(bound, carrier_partial, state="Done")

        # confirmed + 覆盖率<100% → not_closable。
        response = client.post(f"/api/requirements/{REQ_PARTIAL}/closeout", headers=headers)
        err_code = ((response.json() or {}).get("error") or {}).get("code")
        if not bool(err_code == "requirement.not_closable"):
            failures.append(f"P4 覆盖率不足应 not_closable，实际 {response.status_code} {err_code}")

        # confirmed + 100% → closed + 事件在场。
        response = client.post(f"/api/requirements/{REQ_FULL}/closeout", headers=headers)
        if not bool(response.status_code == 200 and response.json().get("ok") is True
                    and response.json()["result"].get("status") == "closed"):
            failures.append(f"P4 全覆盖关账应 200 closed，实际 {response.status_code} {response.text[:200]}")
        from aidev.domain import event_path
        events_text = event_path(bound).read_text(encoding="utf-8")
        if not bool('"requirement.closed"' in events_text and REQ_FULL in events_text):
            failures.append("P4 requirement.closed 事件缺席")

        # sigt 凭据 → 403（授权面同 API）。
        task_for_sigt = make_task(bound, aidev, "t32-closeout-authz")
        response = client.post(f"/api/tasks/{task_for_sigt}/claims", headers=headers,
                               json={"on_behalf_of": AGENT_LABEL})
        sigt = (response.json().get("result") or {}).get("handoff_token")
        if not sigt:
            failures.append("P4 夹具 sigt 获取失败")
        else:
            response = client.post(f"/api/requirements/{REQ_PARTIAL}/closeout",
                                   headers={"Authorization": f"Sigt {sigt}"})
            err_code = ((response.json() or {}).get("error") or {}).get("code")
            if not bool(response.status_code == 403 and err_code == "authz.session_required"):
                failures.append(f"P4 sigt 凭据关账应 403 authz.session_required，实际 "
                                f"{response.status_code} {err_code}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"P4 夹具执行异常：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
