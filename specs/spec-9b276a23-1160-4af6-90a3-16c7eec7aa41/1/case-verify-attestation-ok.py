"""case-verify-attestation-ok：AC-04 护栏——attest 一致的 happy path（现行即绿）。

in-proc TestClient（夹具拓扑同 case-verify-code-attestation；自该案拆出——单案
时长纪律，build_code_verification 每次 verify 约 10s）。探针全集：
  1. results code 段与 code_submission 钉扎一致 → 200，verification.initial
     payload 携 code_verification（source_commit=被测 commit、merge_commit/
     target_base 在场，T18 语义不动）。
本 case 为不回归护栏，红绿两态都必须为绿。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-attestok-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, PROJECT_ID, load_aidev, login_token,
    make_code_remote, make_frozen_task, make_implemented_task, make_operator,
    make_platform_and_project, push_task_branch, report, post_verify, read_events,
    results_document, sha256_bytes, write_three_piece, FIXTURE_CASE_OK,
)

_EVIDENCE_BYTES = b"case-fixture evidence log\n"


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-attestok-")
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

    task_id = make_frozen_task(project_bound, aidev, three_piece, title="t24-attest-ok", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": PROJECT_ID, "branch": f"task/{task_id}", "commit_hash": commit}
    make_implemented_task(project_bound, aidev, task_id, code=code)
    metadata, _ = read_task(task_path(project_bound, task_id))

    evidence = [{"filename": "case-fixture.log", "sha256": sha256_bytes(_EVIDENCE_BYTES)}]
    status, document = post_verify(
        client, task_id, token, OPERATOR_USER, "op-t24-b",
        results_doc=results_document(metadata, OPERATOR_USER, evidence, code=code),
        evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)], repo=PROJECT_ID)
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"attest 一致 verify 应 200，实际 HTTP {status}：{str(document)[:200]}")
    from aidev import projects as project_store
    clone = project_store.clone_dir(PROJECT_ID)
    code_verification = None
    for event in reversed(read_events(clone)):
        if event.get("task_id") == task_id and event.get("event_type") == "verification.initial":
            code_verification = (event.get("payload") or {}).get("code_verification")
            break
    if not bool(isinstance(code_verification, dict)
                and code_verification.get("source_commit") == commit
                and code_verification.get("merge_commit")
                and code_verification.get("target_base")):
        failures.append(f"verification.initial 应携 code_verification（source_commit={commit}、"
                        f"merge_commit/target_base 在场），实际 {code_verification}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())