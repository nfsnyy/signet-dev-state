"""AC-02（safety-veto 提案）：鸡生蛋验收路径——T30 形态世界修复后 owner 以同身份
点确认不再撞 verify.self_review，且门语义不松、invalid_roles 不回退。

#72 结构性冲突的本体：T28 后正常派活流 = operator 权威 claim（task.claimed 带
proposal_id）+ agent 凭 sigt 续期（只落 lease.renewed 不落 task.claimed）——
latest_claim_implementer 恒取签发人 actor，owner 点确认必撞门（T29 首撞、T25
AC-14 同理；过渡纪律 nfsnyy-c 只作历史参照，不作本案验收依赖）。

本案夹具按 T30 真实事件形貌搭建世界：
  init_task → freeze（真实 spec_pin）→ 权威 claim（actor=owner/obo=executor，
  proposal_id 在场）→ sigt 续期（lease.renewed，非二次 task.claimed）→
  sigt 归因 submit（task.submitted actor=owner/obo=executor）。
探针（HTTP 面，经 /api/tasks/{id}/verify multipart）：
  P1  verify(verifier=reviewer, confirmed_by=owner) 应 200 且任务 Verified、
      verification.confirm 事件 confirmed_by=owner 落账——基线红
      （400 verify.self_review），修复后绿。【鸡生蛋断言形态】
  P2  同形第二任务：confirmed_by=executor 应 400 verify.self_review（执行者
      充当 confirmer 仍拒，门语义不松）——基线红（现行 implementer=owner
      放行执行者），修复后绿。
  P3  同形第三任务：verifier==confirmed_by 应 400 verify.invalid_roles
      （两人规则不回退）——基线绿、修复后绿。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t30_common import (  # noqa: E402
    EXECUTOR, OWNER, REVIEWER, bearer, claim_task, fixture_fail, load_aidev,
    login_token, make_account, make_bound_repo, make_frozen_task,
    post_verify, rehome_private_home, report, results_document, sigt_headers,
    submit_five_segment, task_metadata,
)

PASSWORD = "owner-t30-pass"
EVIDENCE = b"t30 owner-confirm evidence\n"


def build_t30_shaped_world(client, headers, bound, root, aidev, label):
    """T30 形态世界：权威 claim（带 proposal_id）+ sigt 续期 + sigt 归因 submit。"""
    from aidev.service import submit_authoritative
    task_id = make_frozen_task(bound, aidev, root, label)
    response = claim_task(client, headers, task_id, body={"on_behalf_of": EXECUTOR})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        raise RuntimeError(f"夹具权威 claim 失败：{response.status_code} {response.text[:300]}")
    sigt = response.json()["result"]["handoff_token"]
    # sigt 续期：lease.renewed，不新增 task.claimed（#72 结构条件）。
    response = claim_task(client, sigt_headers(sigt), task_id, body={})
    if not bool(response.status_code == 200 and response.json().get("ok") is True):
        raise RuntimeError(f"夹具 sigt 续期失败：{response.status_code} {response.text[:300]}")
    report_path = root / f"report-{label}.json"
    report_path.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                           encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_id, OWNER, str(report_path),
                         [str(report_path)], on_behalf_of=EXECUTOR)
    return task_id


def error_code(document):
    return ((document or {}).get("error") or {}).get("code")


def main():
    started = time.monotonic()
    case = "case-owner-confirm-gate"
    failures = []
    rehome_private_home("t30-gate-home-")
    root = Path(tempfile.mkdtemp(prefix="t30-gate-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    make_account(OWNER, PASSWORD)
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OWNER, PASSWORD)
    if not token:
        return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
    headers = bearer(token)

    # P1：owner 以同身份点确认（鸡生蛋断言形态）。
    task_p1 = build_t30_shaped_world(client, headers, bound, root, aidev, "gate-p1")
    metadata = task_metadata(bound, task_p1)
    status, document = post_verify(
        client, task_p1, token, REVIEWER, OWNER,
        results_document(metadata, REVIEWER),
        evidence_files=[("verification.log", EVIDENCE)])
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(
            f"P1 owner 同身份点确认应 200 Verified，实际 HTTP {status} "
            f"code={error_code(document)}：{str(document)[:300]}")
    else:
        if not bool(task_metadata(bound, task_p1).get("state") == "Verified"):
            failures.append("P1 后任务状态应 Verified")
        confirms = [event for event in _task_events(bound, task_p1)
                    if event.get("event_type") == "verification.confirm"]
        if not bool(len(confirms) == 1 and (confirms[0].get("payload") or {}).get("confirmed_by") == OWNER):
            failures.append(f"P1 verification.confirm 应以 owner 落账：{confirms}")
        verified = [event for event in _task_events(bound, task_p1)
                    if event.get("event_type") == "task.verified"]
        if not bool(verified and verified[-1].get("actor") == OWNER):
            failures.append(f"P1 task.verified 归因应为 owner：{verified}")

    # P2：执行者充当 confirmer 仍拒（门语义不松）。
    task_p2 = build_t30_shaped_world(client, headers, bound, root, aidev, "gate-p2")
    metadata = task_metadata(bound, task_p2)
    status, document = post_verify(
        client, task_p2, token, REVIEWER, EXECUTOR,
        results_document(metadata, REVIEWER),
        evidence_files=[("verification.log", EVIDENCE)])
    if not bool(status == 400 and error_code(document) == "verify.self_review"):
        failures.append(
            f"P2 执行者 confirmed_by 应 400 verify.self_review，实际 HTTP {status} "
            f"code={error_code(document)}")
    if not bool(task_metadata(bound, task_p2).get("state") == "Implemented"):
        failures.append("P2 拒收后任务应保持 Implemented（零副作用）")

    # P3：verifier==confirmed_by 应 invalid_roles（两人规则不回退）。
    task_p3 = build_t30_shaped_world(client, headers, bound, root, aidev, "gate-p3")
    metadata = task_metadata(bound, task_p3)
    status, document = post_verify(
        client, task_p3, token, OWNER, OWNER,
        results_document(metadata, OWNER),
        evidence_files=[("verification.log", EVIDENCE)])
    if not bool(status == 400 and error_code(document) == "verify.invalid_roles"):
        failures.append(
            f"P3 verifier==confirmed_by 应 400 verify.invalid_roles，实际 HTTP {status} "
            f"code={error_code(document)}")

    return report(not failures, failures, started, case)


def _task_events(bound, task_id):
    from aidev.domain import event_path
    path = event_path(bound)
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and json.loads(line).get("task_id") == task_id]


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": "case-owner-confirm-gate"},
                         ensure_ascii=False))
        sys.exit(1)
