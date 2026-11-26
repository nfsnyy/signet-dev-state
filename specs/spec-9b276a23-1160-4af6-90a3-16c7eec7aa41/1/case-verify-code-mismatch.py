"""case-verify-code-mismatch：AC-04——attest commit 与钉扎不符 fail-closed（规格目标红）。

in-proc TestClient（夹具拓扑同 case-verify-code-attestation；自该案拆出——单案
时长纪律，T18 case-verify-pin-tamper 同粒度）。探针全集：
  1. results code.commit_hash 与 code_submission 钉扎不符 → 409
     verify.source_commit_mismatch，保持 Implemented、零验收事件、HEAD 不变
     （基线红：attest 段不参与对账，200 落账）。
基线红：探针 1——被测 commit attest 对账不存在。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-mismatch-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, PROJECT_ID, error_code, git,
    load_aidev, login_token, make_code_remote, make_frozen_task,
    make_implemented_task, make_operator, make_platform_and_project,
    push_task_branch, report, post_verify, read_events, results_document,
    sha256_bytes, write_three_piece, FIXTURE_CASE_OK,
)

_EVIDENCE_BYTES = b"case-fixture evidence log\n"


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev import projects as project_store
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-mismatch-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    platform_bound, project_bound = make_platform_and_project(root, aidev, remote)
    make_operator()
    app = create_app(str(platform_bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-6", "REQ-7"])])

    task_id = make_frozen_task(project_bound, aidev, three_piece, title="t24-mismatch", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": PROJECT_ID, "branch": f"task/{task_id}", "commit_hash": commit}
    make_implemented_task(project_bound, aidev, task_id, code=code)
    metadata, _ = read_task(task_path(project_bound, task_id))

    clone = project_store.ensure_clone(project_store.get_project(PROJECT_ID))
    clone_head = git(clone, "rev-parse", "HEAD").stdout.strip()

    wrong_code = dict(code, commit_hash="0" * 40)
    evidence = [{"filename": "case-fixture.log", "sha256": sha256_bytes(_EVIDENCE_BYTES)}]
    status, document = post_verify(
        client, task_id, token, OPERATOR_USER, "op-t24-b",
        results_doc=results_document(metadata, OPERATOR_USER, evidence, code=wrong_code),
        evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)], repo=PROJECT_ID)
    if not bool(status == 409 and error_code(document) == "verify.source_commit_mismatch"):
        failures.append(f"attest 不符应 409 verify.source_commit_mismatch，实际 HTTP {status} "
                        f"code={error_code(document)}：{str(document)[:200]}")
    current, _ = read_task(task_path(clone, task_id))
    verification_events = [event for event in read_events(clone)
                           if event.get("task_id") == task_id
                           and str(event.get("event_type", "")).startswith("verification.")]
    if not bool(current.get("state") == "Implemented" and not verification_events
                and git(clone, "rev-parse", "HEAD").stdout.strip() == clone_head):
        failures.append(f"attest 不符拒绝非零副作用（state={current.get('state')}，"
                        f"验收事件 {len(verification_events)} 条）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())