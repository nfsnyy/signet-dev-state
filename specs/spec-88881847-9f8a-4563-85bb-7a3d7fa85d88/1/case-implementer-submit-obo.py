"""AC-01（must）：implementer 判定新规行为面——优先取最近一次 task.submitted 归因
on_behalf_of，无 submit 记录或 obo 缺省时回落现行 claim 归因；门语义不松。

T30/#72 主选偿还方向的八探针全排列（in-proc 直调 verify_task，基线=平台仓
HEAD 9e488e4 现行码）。基线现行规则=implementer 取最近一次 task.claimed 归因
（带 proposal_id 的权威 claim → actor=owner），故基线红绿矩阵如下（修复后全绿）：

- P1  sigt 单轨形（权威 claim 带 proposal_id：actor=owner/obo=executor；submit 同
      归因）：verify(verifier=reviewer, confirmed_by=owner) 应通过——基线红
      （implementer=claim actor=owner 撞 verify.self_review），修复后绿。
      【#72 结构性冲突的本体形态：owner 以同身份点确认】
- P2  同形：verify(verifier=executor, confirmed_by=reviewer) 应 verify.self_review
      （执行者任 verifier 仍拒，门语义不松）——基线红（现行 implementer=owner
      不拒执行者），修复后绿。
- P3  同形：verify(verifier=reviewer, confirmed_by=executor) 应 verify.self_review
      （执行者 confirmed_by 仍拒）——基线红（同上），修复后绿。
- P4  无 submit 记录形（仅权威 claim，直写 Implemented）：confirmed_by=owner 应
      verify.self_review——回落 claim 归因不变，基线绿、修复后绿。
- P5  submit 记录 obo 缺失形（夹具直造 task.submitted on_behalf_of=null）：
      confirmed_by=owner 应 verify.self_review——obo 非真值回落 claim 归因，
      基线绿、修复后绿。
- P6  委托转交后 latest submit 为准（reject→重 claim(obo=executor-x)→重
      submit(obo=executor-x)）：verify(reviewer, owner) 应通过——基线红
      （claim 归因=owner），修复后绿。
- P7  同 P6 世界：verify(reviewer, confirmed_by=executor-x) 应 verify.self_review
      （现任执行者 confirmed_by 仍拒——submit 归因语义不松）——基线红（现行
      implementer=owner 放行执行者），修复后绿。
- P7b 同 P6 形貌另一任务：verify(reviewer, confirmed_by=executor)（旧执行者）
      应通过——基线绿、修复后绿（不回归守护：旧实现者 attribution 已被新
      submit 覆盖）。

红态声明：P1/P2/P3/P6/P7 目标红=现行码语义本身（逐条红理由见 task-draft
§4/§5），修复后全绿；P4/P5/P7b 现行即绿（守护面）。起草轮基线冒烟实测与本
矩阵逐条吻合（evidence/case-smoke-run1-red.log）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t30_common import (  # noqa: E402
    EXECUTOR, OWNER, REVIEWER, append_event, fixture_fail, git, git_commit,
    implementer_via_service, last_events, load_aidev, make_account, make_bound_repo,
    make_frozen_task, rehome_private_home, report, results_document, set_task_state,
    submit_five_segment, task_metadata, write_results_file,
)

EXECUTOR_X = "executor-t30x"


def expect_code(failures, label, error, want_code):
    if error is None:
        failures.append(f"{label}：应拒绝 {want_code}，实际 verify 通过")
        return
    if not bool(getattr(error, "code", None) == want_code):
        failures.append(f"{label}：应 {want_code}，实际 {getattr(error, 'code', None)}")


def expect_ok(failures, label, error):
    if error is not None:
        failures.append(f"{label}：应通过，实际 {getattr(error, 'code', None)}: {error}")


def build_sigt_shaped(bound, root, aidev, label):
    """权威 claim（带 proposal_id，actor=owner/obo=executor）+ submit 同归因。"""
    from aidev.service import claim_authoritative, submit_authoritative
    task_id = make_frozen_task(bound, aidev, root, label)
    claim_authoritative(str(bound), task_id, OWNER, on_behalf_of=EXECUTOR)
    report_path = root / f"report-{label}.json"
    report_path.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                           encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_id, OWNER, str(report_path),
                         [str(report_path)], on_behalf_of=EXECUTOR)
    return task_id


def verify_attempt(bound, root, task_id, verifier, confirmed_by, label):
    """单次 verify_task 调用；返回 PlatformError 或 None（成功）。"""
    from aidev.errors import PlatformError
    from aidev.lifecycle import verify_task
    metadata = task_metadata(bound, task_id)
    results_path = write_results_file(
        root, label, results_document(metadata, verifier))
    try:
        verify_task(str(bound), task_id, verifier, confirmed_by, results_file=str(results_path))
        return None
    except PlatformError as error:
        return error
    except Exception as error:  # 非 PlatformError 异常按失败呈报（可诊断）
        raise RuntimeError(f"{label} verify 抛出非预期异常 {error!r}") from error


def main():
    started = time.monotonic()
    case = "case-implementer-submit-obo"
    failures = []
    rehome_private_home("t30-impl-home-")
    root = Path(tempfile.mkdtemp(prefix="t30-impl-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev.domain import make_event

    make_account(OWNER, "owner-t30-pass")
    make_account(EXECUTOR, "executor-t30-pass")
    make_account(EXECUTOR_X, "executor-t30x-pass")

    # P2/P3：sigt 形，执行者任 verifier / confirmed_by 仍拒
    #（基线红=现行 implementer=owner 放行执行者；修复后绿=submit 归因不松）。
    task_p2 = build_sigt_shaped(bound, root, aidev, "p2")
    expect_code(failures, "P2 执行者任 verifier", verify_attempt(
        bound, root, task_p2, EXECUTOR, REVIEWER, "p2v"), "verify.self_review")
    task_p3 = build_sigt_shaped(bound, root, aidev, "p3")
    expect_code(failures, "P3 执行者 confirmed_by", verify_attempt(
        bound, root, task_p3, REVIEWER, EXECUTOR, "p3v"), "verify.self_review")

    # P1：sigt 形，owner 同身份点确认应通过（基线红=self_review，修复后绿）。
    task_p1 = build_sigt_shaped(bound, root, aidev, "p1")
    expect_ok(failures, "P1 owner confirmed_by（#72 本体形态）", verify_attempt(
        bound, root, task_p1, REVIEWER, OWNER, "p1v"))
    if not bool(task_metadata(bound, task_p1).get("state") == "Verified"):
        failures.append("P1 verify 后状态应 Verified")

    # P4：无 submit 记录形——回落 claim 归因（owner 撞门，基线即绿）。
    from aidev.service import claim_authoritative
    task_p4 = make_frozen_task(bound, aidev, root, "p4")
    claim_authoritative(str(bound), task_p4, OWNER, on_behalf_of=EXECUTOR)
    set_task_state(bound, task_p4, state="Implemented")
    expect_code(failures, "P4 无 submit 回落 claim 归因", verify_attempt(
        bound, root, task_p4, REVIEWER, OWNER, "p4v"), "verify.self_review")

    # P5：submit obo 缺失形——夹具直造 on_behalf_of=null 的 task.submitted。
    task_p5 = make_frozen_task(bound, aidev, root, "p5")
    claim_authoritative(str(bound), task_p5, OWNER, on_behalf_of=EXECUTOR)
    append_event(bound, aidev, make_event(
        "task.submitted", task_p5, OWNER, None, "In Progress", "Implemented",
        payload={"report": {"implemented": "fixture"}, "evidence": []}))
    set_task_state(bound, task_p5, state="Implemented")
    expect_code(failures, "P5 submit obo 缺失回落 claim 归因", verify_attempt(
        bound, root, task_p5, REVIEWER, OWNER, "p5v"), "verify.self_review")

    # P6/P7：委托转交后 latest submit 为准。
    from aidev.lifecycle import reject_task
    from aidev.service import submit_authoritative
    task_p6 = make_frozen_task(bound, aidev, root, "p6")
    claim_authoritative(str(bound), task_p6, OWNER, on_behalf_of=EXECUTOR)
    report_path = root / "report-p6.json"
    report_path.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                           encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p6, OWNER, str(report_path),
                         [str(report_path)], on_behalf_of=EXECUTOR)
    reject_task(str(bound), task_p6, "implementation", "fixture reject round", OWNER)
    claim_authoritative(str(bound), task_p6, OWNER, on_behalf_of=EXECUTOR_X)
    report_path_x = root / "report-p6x.json"
    report_path_x.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                             encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p6, OWNER, str(report_path_x),
                         [str(report_path_x)], on_behalf_of=EXECUTOR_X)
    expect_ok(failures, "P6 转交后 owner 确认（latest submit 归因）", verify_attempt(
        bound, root, task_p6, REVIEWER, OWNER, "p6v"))
    if not bool(task_metadata(bound, task_p6).get("state") == "Verified"):
        failures.append("P6 verify 后状态应 Verified")

    task_p7 = make_frozen_task(bound, aidev, root, "p7")
    claim_authoritative(str(bound), task_p7, OWNER, on_behalf_of=EXECUTOR)
    report_path7 = root / "report-p7.json"
    report_path7.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                            encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p7, OWNER, str(report_path7),
                         [str(report_path7)], on_behalf_of=EXECUTOR)
    reject_task(str(bound), task_p7, "implementation", "fixture reject round", OWNER)
    claim_authoritative(str(bound), task_p7, OWNER, on_behalf_of=EXECUTOR_X)
    report_path7x = root / "report-p7x.json"
    report_path7x.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                             encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p7, OWNER, str(report_path7x),
                         [str(report_path7x)], on_behalf_of=EXECUTOR_X)
    expect_code(failures, "P7 转交后现任执行者 confirmed_by 仍拒", verify_attempt(
        bound, root, task_p7, REVIEWER, EXECUTOR_X, "p7v"), "verify.self_review")
    task_p7b = make_frozen_task(bound, aidev, root, "p7b")
    claim_authoritative(str(bound), task_p7b, OWNER, on_behalf_of=EXECUTOR)
    report_path7c = root / "report-p7b.json"
    report_path7c.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                             encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p7b, OWNER, str(report_path7c),
                         [str(report_path7c)], on_behalf_of=EXECUTOR)
    reject_task(str(bound), task_p7b, "implementation", "fixture reject round", OWNER)
    claim_authoritative(str(bound), task_p7b, OWNER, on_behalf_of=EXECUTOR_X)
    report_path7d = root / "report-p7bx.json"
    report_path7d.write_text(json.dumps(submit_five_segment(), ensure_ascii=False),
                             encoding="utf-8", newline="\n")
    submit_authoritative(str(bound), task_p7b, OWNER, str(report_path7d),
                         [str(report_path7d)], on_behalf_of=EXECUTOR_X)
    expect_ok(failures, "P7b 转交后旧执行者（executor）confirmed_by 放行", verify_attempt(
        bound, root, task_p7b, REVIEWER, EXECUTOR, "p7bv"))

    return report(not failures, failures, started, case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"],
                          "stage": "fixture", "case": "case-implementer-submit-obo"},
                         ensure_ascii=False))
        sys.exit(1)
