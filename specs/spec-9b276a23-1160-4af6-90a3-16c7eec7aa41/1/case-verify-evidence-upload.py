"""case-verify-evidence-upload：AC-03——verify 结果上传的证据字节通道（规格目标红）。

in-proc TestClient（私有 HOME + 临时绑定仓 + 内置非代码任务夹具，单任务 + 探针间
git reset 复位——红态下拒绝不生效（200 落账）时复位再走下一探针）。
探针全集：
  1. 哈希不符：上传字节 sha256 与 results 引用不符 → 400 verify.evidence_hash_mismatch，
     零副作用（基线红：无校验，200 落账）；
  2. 引用未上传：results 引用证据但 multipart 未随件 → 400 verify.evidence_missing，
     零副作用（基线红：无校验，200 落账）；
  3. happy path：results 引用证据（filename+sha256）且 multipart 随件上传字节 → 200，
     服务端落 tasks/<id>/verification/case-fixture.log（字节 sha256 与引用一致），
     verification.initial payload 证据项为落账形态（path+sha256，无 content 键）
     （基线红：端点忽略 evidence 字段，零落盘零核验）。
基线红：探针 1/2/3——证据字节上传通道与钉名拒绝码均不存在。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-evid-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, ensure_builtin_record, error_code,
    event_types, head_of, load_aidev, login_token, make_bound_repo,
    make_frozen_task, make_implemented_task, make_operator, post_verify, read_events,
    report, reset_bound, results_document, sha256_bytes, write_three_piece,
    FIXTURE_CASE_OK,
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

    temporary = tempfile.TemporaryDirectory(prefix="t24-evid-")
    root = Path(temporary.name)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin", with_sink=False)
    ensure_builtin_record(aidev, bound)
    make_operator()
    app = create_app(str(bound))
    client = TestClient(app)
    token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-6"])])
    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-evid")
    make_implemented_task(bound, aidev, task_id)
    metadata, _ = read_task(task_path(bound, task_id))

    def expect_rejection(label, code, **kwargs):
        head_before = head_of(bound)
        events_before = len(event_types(bound, task_id))
        status, document = post_verify(client, task_id, token, OPERATOR_USER, "op-t24-b", **kwargs)
        if not bool(status == 400 and error_code(document) == code):
            failures.append(f"{label} 应 400 {code}，实际 HTTP {status} "
                            f"code={error_code(document)}：{str(document)[:200]}")
        current, _ = read_task(task_path(bound, task_id))
        if not bool(current.get("state") == "Implemented" and head_of(bound) == head_before
                    and len(event_types(bound, task_id)) == events_before):
            failures.append(f"{label} 非零副作用（state={current.get('state')}）")
        reset_bound(bound, head_before)

    evidence_ref = [{"filename": "case-fixture.log", "sha256": sha256_bytes(_EVIDENCE_BYTES)}]

    # 探针 1：哈希不符。
    wrong_ref = [{"filename": "case-fixture.log", "sha256": sha256_bytes(b"other bytes")}]
    expect_rejection("证据哈希不符", "verify.evidence_hash_mismatch",
                     results_doc=results_document(metadata, OPERATOR_USER, wrong_ref),
                     evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)])
    # 探针 2：引用未上传。
    expect_rejection("证据引用未上传", "verify.evidence_missing",
                     results_doc=results_document(metadata, OPERATOR_USER, evidence_ref))

    # 探针 3：happy path——字节随件上传 + 落盘 + 落账形态。
    status, document = post_verify(
        client, task_id, token, OPERATOR_USER, "op-t24-b",
        results_doc=results_document(metadata, OPERATOR_USER, evidence_ref),
        evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)])
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"证据随件上传 verify 应 200，实际 HTTP {status}：{str(document)[:200]}")
    materialized = task_path(bound, task_id).parent / "verification" / "case-fixture.log"
    if not bool(materialized.is_file()
                and sha256_bytes(materialized.read_bytes()) == sha256_bytes(_EVIDENCE_BYTES)):
        failures.append("服务端未落 tasks/<id>/verification/case-fixture.log 或字节 sha256 不符——"
                        "证据字节上传通道缺失")
    payload_results = None
    for event in reversed(read_events(bound)):
        if event.get("task_id") == task_id and event.get("event_type") == "verification.initial":
            payload_results = (event.get("payload") or {}).get("results") or {}
            break
    items = []
    if payload_results:
        for result in payload_results.get("results") or []:
            items.extend(result.get("evidence") or [])
    if not any(item.get("path") and item.get("sha256") and "content" not in item for item in items):
        failures.append(f"落账证据项应为 path+sha256 形态（无 content 键），实际 {items}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())