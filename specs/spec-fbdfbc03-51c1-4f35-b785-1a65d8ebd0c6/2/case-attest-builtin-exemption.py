"""AC-02 主案：attest 门 required 与 code_task_context 对齐——builtin 无 code_repo
豁免（#55）。含探针 A；拒否守护探针（B/C）独立成 case-attest-reject-guards。

探针 A（in-proc 直调服务层，任务落在可弃置绑定仓）：
builtin + 显式 code_class=true：claim → submit 严格五段受理（不回退）→ verify 无
code 段 → 目标红：基线 400 verify.code_attestation_required（#55 矛盾本体），修复后
全链路 Verified。verifier/confirmed_by 与实现者（claim actor）分离，角色门不挡。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import (  # noqa: E402
    OPERATOR_USER, five_segment_report, load_aidev, make_bound_repo, make_operator,
    make_pinned_task, rehome_private_home, report, verify_results_document,
)

VERIFIER = "t27-verifier"
CONFIRMER = "t27-owner"


def _write_json(path: Path, document):
    path.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    return path


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t27-attest-home-")
    root = Path(tempfile.mkdtemp(prefix="t27-attest-"))
    bound = make_bound_repo(root)
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task

    make_operator()
    workdir = root / "docs"
    workdir.mkdir()

    task_a, pin_a = make_pinned_task(bound, aidev, "t27-attest-builtin",
                                     code_class=True, state="Ready")
    from aidev.service import claims as claims_mod
    claims_mod.claim_authoritative(str(bound), task_a, OPERATOR_USER)
    report_path = _write_json(workdir / f"report-{task_a}.json", five_segment_report())
    evidence_path = workdir / f"evidence-{task_a}.txt"
    evidence_path.write_text("t27 attest fixture evidence\n", encoding="utf-8")
    from aidev.service import ledger
    ledger.submit_authoritative(str(bound), task_a, OPERATOR_USER, str(report_path),
                                [str(evidence_path)], on_behalf_of=OPERATOR_USER)
    path = task_path(bound, task_a)
    metadata, _ = read_task(path)
    if metadata.get("state") != "Implemented":
        failures.append(f"前置：builtin 五段 submit 应 Implemented，实际 {metadata.get('state')}")

    from aidev import lifecycle
    results_path = _write_json(workdir / f"results-{task_a}.json",
                               verify_results_document(VERIFIER, pin_a))
    from aidev.errors import PlatformError
    try:
        lifecycle.verify_task(str(bound), task_a, VERIFIER, CONFIRMER,
                              results_file=str(results_path), execute=False, push=False)
        metadata, _ = read_task(path)
        if metadata.get("state") != "Verified":
            failures.append(f"verify 后应 Verified，实际 {metadata.get('state')}")
    except PlatformError as error:
        failures.append(
            f"目标红：builtin code_class=true verify 无 attest 仍被拒 {error.code} "
            f"（#55 未修：attest 门未与 code_task_context 对齐）")

    return report(not failures, failures, started, stage="assert",
                  case="case-attest-builtin-exemption")


if __name__ == "__main__":
    sys.exit(main())
