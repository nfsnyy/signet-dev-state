"""AC-02 拒否守护案：attest 门对齐后的两个不回退（基线形态见各探针注记）。

探针 B：builtin + code_class=true，verify 携 code 段 → 目标形态 400
verify.code_attestation_unexpected（基线为 source_commit_mismatch——同属拒否家族，
随 #55 修复细化，故基线呈目标红）。
探针 C：闭环（非内置项目、code_repo 在场）+ code_class=true + code_submission 钉扎，
verify 无 code 段 → 400 verify.code_attestation_required（基线即绿，不回退）；
并以 code_task_context 非空为对齐语义见证（required ≡ 闭环判定）。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import (  # noqa: E402
    OPERATOR_USER, five_segment_report, git, git_commit, load_aidev, make_bound_repo,
    make_operator, make_pinned_task, rehome_private_home, report,
    verify_results_document,
)

VERIFIER = "t27-verifier"
CONFIRMER = "t27-owner"


def _write_json(path: Path, document):
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


def _verify_code(bound, task_id, workdir, spec_pin, extra=None):
    from aidev import lifecycle
    from aidev.errors import PlatformError
    document = verify_results_document(VERIFIER, spec_pin)
    if extra:
        document.update(extra)
    results_path = _write_json(workdir / f"results-{task_id}.json", document)
    try:
        lifecycle.verify_task(str(bound), task_id, VERIFIER, CONFIRMER,
                              results_file=str(results_path), execute=False, push=False)
    except PlatformError as error:
        return error.code
    except Exception as error:  # 夹具/环境异常与规格断言区分呈报
        return f"unexpected:{type(error).__name__}"
    return None


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t27-attest-guards-home-")
    root = Path(tempfile.mkdtemp(prefix="t27-attest-guards-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev import codeflow
    from aidev.domain import task_path
    from aidev.service import claims as claims_mod
    from aidev.service import ledger
    from aidev.taskfile import read_task, write_task

    make_operator()
    workdir = root / "docs"
    workdir.mkdir()

    # 探针 B：builtin 携 code 段 → unexpected。
    task_b, pin_b = make_pinned_task(bound, aidev, "t27-attest-builtin-carry",
                                     code_class=True, state="Ready")
    claims_mod.claim_authoritative(str(bound), task_b, OPERATOR_USER)
    report_path = _write_json(workdir / f"report-{task_b}.json", five_segment_report())
    evidence_path = workdir / f"evidence-{task_b}.txt"
    evidence_path.write_text("t27 attest fixture evidence\n", encoding="utf-8")
    ledger.submit_authoritative(str(bound), task_b, OPERATOR_USER, str(report_path),
                                [str(evidence_path)], on_behalf_of=OPERATOR_USER)
    code_b = _verify_code(bound, task_b, workdir, pin_b,
                          extra={"code": {"code_repo_id": "x", "branch": "y",
                                          "commit_hash": "z" * 40}})
    if code_b != "verify.code_attestation_unexpected":
        failures.append(f"探针 B：builtin 携 code 段应 400 verify.code_attestation_unexpected，实际 {code_b}")

    # 探针 C：闭环无 attest 仍必索（不回退；基线即绿）。
    pid = "project-t27-closedloop"
    (bound / ".signet-project").write_text(pid + "\n", encoding="utf-8", newline="\n")
    code_sink = root / "code-sink.git"
    git(root, "init", "--bare", "--initial-branch=main", str(code_sink))
    from aidev import projects as project_store
    project_store.put_project({
        "project_id": pid, "name": "t27-closedloop", "builtin": False,
        "state_repo": str((root / "sink.git").resolve()),
        "code_repo": code_sink.resolve().as_uri(),
    })
    task_c, pin_c = make_pinned_task(bound, aidev, "t27-attest-closedloop",
                                     code_class=True, state="Implemented")
    path_c = task_path(bound, task_c)
    metadata_c, body_c = read_task(path_c)
    metadata_c["code_submission"] = {"code_repo_id": pid, "branch": "task/" + task_c,
                                     "commit_hash": "a" * 40}
    write_task(path_c, metadata_c, body_c)
    git(bound, "add", "-A")
    git_commit(bound, f"Fixture {task_c} closedloop pinned")
    metadata_c, _ = read_task(path_c)
    if codeflow.code_task_context(str(bound), metadata_c) is None:
        failures.append("探针 C 前置：闭环任务 code_task_context 应为非空（对齐语义锚）")
    code_c = _verify_code(bound, task_c, workdir, pin_c)
    if code_c != "verify.code_attestation_required":
        failures.append(f"探针 C：闭环 code_class=true 无 attest 应 400 verify.code_attestation_required，实际 {code_c}")

    return report(not failures, failures, started, stage="assert",
                  case="case-attest-reject-guards")


if __name__ == "__main__":
    sys.exit(main())
