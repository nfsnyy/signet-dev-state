"""case-verify-code-attestation：AC-04——代码任务 results 必携 code attest 段（规格目标红）。

in-proc TestClient（私有 HOME + 非内置项目夹具拓扑：平台绑定仓 + 项目状态仓
（project-sink + project-state）+ 注册表记录 + file:// 代码远端；任务落项目状态仓，
服务端经项目克隆验收）。探针全集：
  1. results 文档缺 code 段 → 400 verify.code_attestation_required，保持
     Implemented、HEAD 不变（基线红：文档无 code 段亦 200 落账）。
attest 不符探针拆至 case-verify-code-mismatch、attest 一致护栏拆至
case-verify-attestation-ok（单案时长纪律，T18 同粒度）。
基线红：探针 1——被测 commit attest 通道不存在。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-attest-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, PROJECT_ID, error_code, git,
    load_aidev, login_token, make_code_remote, make_frozen_task,
    make_implemented_task, make_operator, make_platform_and_project,
    push_task_branch, report, post_verify, results_document, sha256_bytes,
    write_three_piece, FIXTURE_CASE_OK,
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

    temporary = tempfile.TemporaryDirectory(prefix="t24-attest-")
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

    task_id = make_frozen_task(project_bound, aidev, three_piece, title="t24-attest", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": PROJECT_ID, "branch": f"task/{task_id}", "commit_hash": commit}
    make_implemented_task(project_bound, aidev, task_id, code=code)
    metadata, _ = read_task(task_path(project_bound, task_id))

    clone = project_store.ensure_clone(project_store.get_project(PROJECT_ID))
    clone_head = git(clone, "rev-parse", "HEAD").stdout.strip()

    evidence = [{"filename": "case-fixture.log", "sha256": sha256_bytes(_EVIDENCE_BYTES)}]
    status, document = post_verify(
        client, task_id, token, OPERATOR_USER, "op-t24-b",
        results_doc=results_document(metadata, OPERATOR_USER, evidence),
        evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)], repo=PROJECT_ID)
    if not bool(status == 400 and error_code(document) == "verify.code_attestation_required"):
        failures.append(f"缺 code 段应 400 verify.code_attestation_required，实际 HTTP {status} "
                        f"code={error_code(document)}：{str(document)[:200]}")
    current, _ = read_task(task_path(clone, task_id))
    if not bool(current.get("state") == "Implemented"
                and git(clone, "rev-parse", "HEAD").stdout.strip() == clone_head):
        failures.append(f"缺 code 段拒绝非零副作用（state={current.get('state')}）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())