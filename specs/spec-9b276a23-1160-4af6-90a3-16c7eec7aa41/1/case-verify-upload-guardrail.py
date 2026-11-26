"""case-verify-upload-guardrail：AC-10——上传式 verify 既有校验护栏（现行即绿）。

in-proc TestClient（私有 HOME + 内置非代码任务夹具：卡含 AC-01 must / AC-02
safety-veto / AC-03 must 三判据，mapping 一案一行）。本 case 为不回归护栏，
红绿两态都必须为绿。探针全集：
  1. results verifier 与 verify 身份不符 → 400 verify.actor_mismatch；
  2. 覆盖不全（缺判据）→ 400 verify.incomplete_results；
  3. safety-veto 缺人工复跑 → 400 verify.safety_rerun_required；
  4. verifier == confirmed_by → 400 verify.invalid_roles；
  5. 实现者任 verifier → 400 verify.self_review；
  6. 非 Implemented 任务 verify → 409 verify.invalid_state；
  7. results spec_pin 不符 → 400 verify.spec_pin_mismatch；
  8. 服务端零用例执行：冻结用例携「执行即写标记」探针，上传式 verify 全程标记
     缺席（execute 退役后依然成立）；
  9. happy path：三判据全过（safety-veto 携 manual_rerun）→ 200 Verified。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-guard-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, FIXTURE_EVIDENCE_BYTES, OPERATOR_PASSWORD, OPERATOR_USER,
    ensure_builtin_record, error_code, load_aidev, login_token, make_bound_repo,
    make_frozen_task, make_implemented_task, make_operator, post_verify, report,
    sha256_bytes, write_three_piece, FIXTURE_CASE_OK,
)

_MARKER = Path(tempfile.gettempdir()) / "t24-guardrail-server-exec-marker.txt"
_FIXTURE_CASE_MARKER = (
    "import json\n"
    "from pathlib import Path\n"
    f"Path(r\"{_MARKER}\").write_text(\"executed\\n\")\n"
    "print(json.dumps({\"ok\": True}))\n"
)

_EVIDENCE_REF = [{"filename": "case-fixture.log", "sha256": sha256_bytes(FIXTURE_EVIDENCE_BYTES)}]
_RERUN = {"command": ["python", "--version"],
          "evidence": [{"filename": "case-fixture.log", "sha256": sha256_bytes(FIXTURE_EVIDENCE_BYTES)}]}


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-guard-")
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
    _MARKER.unlink(missing_ok=True)
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
        ("case-fixture-ok2", "case-fixture-ok2.py", FIXTURE_CASE_OK),
        ("case-fixture-marker", "case-fixture-marker.py", _FIXTURE_CASE_MARKER),
    ], [("AC-01", "must", ["REQ-6"]), ("AC-02", "safety-veto", ["REQ-6"]),
        ("AC-03", "must", ["REQ-6"])],
        mapping_rows=[
            {"criterion_id": "AC-01", "manual": False, "case_ids": ["case-fixture-ok"]},
            {"criterion_id": "AC-02", "manual": False, "case_ids": ["case-fixture-ok2"]},
            {"criterion_id": "AC-03", "manual": False, "case_ids": ["case-fixture-marker"]},
        ])

    task1 = make_frozen_task(bound, aidev, three_piece, title="t24-guardrail")
    metadata1, _ = read_task(task_path(bound, task1))

    def full_results(verifier, spec_pin=None, drop=(), rerun=True):
        items = []
        for criterion_id in ("AC-01", "AC-02", "AC-03"):
            if criterion_id in drop:
                continue
            item = {"criterion_id": criterion_id, "passed": True, "evidence": list(_EVIDENCE_REF)}
            if criterion_id == "AC-02" and rerun:
                item["manual_rerun"] = dict(_RERUN)
            items.append(item)
        return {"verifier": verifier, "spec_pin": spec_pin or metadata1["spec_pin"],
                "results": items}

    def expect(label, status, document, want_status, want_code):
        if not bool(status == want_status and error_code(document) == want_code):
            failures.append(f"{label} 应 {want_status} {want_code}，实际 HTTP {status} "
                            f"code={error_code(document)}：{str(document)[:200]}")

    upload = [("case-fixture.log", FIXTURE_EVIDENCE_BYTES)]

    # 探针 6（先于 claim/submit，任务尚 Ready）：非 Implemented。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results(OPERATOR_USER), evidence_files=upload)
    expect("Ready 任务 verify", status, document, 409, "verify.invalid_state")
    make_implemented_task(bound, aidev, task1)
    # 探针 1：verifier 身份不符。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results("op-t24-other"), evidence_files=upload)
    expect("verifier 身份不符", status, document, 400, "verify.actor_mismatch")
    # 探针 2：覆盖不全。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results(OPERATOR_USER, drop=("AC-03",)),
                                   evidence_files=upload)
    expect("覆盖不全", status, document, 400, "verify.incomplete_results")
    # 探针 3：safety-veto 缺人工复跑。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results(OPERATOR_USER, rerun=False),
                                   evidence_files=upload)
    expect("safety-veto 缺复跑", status, document, 400, "verify.safety_rerun_required")
    # 探针 4：verifier == confirmed_by。
    status, document = post_verify(client, task1, token, OPERATOR_USER, OPERATOR_USER,
                                   results_doc=full_results(OPERATOR_USER), evidence_files=upload)
    expect("角色不分离", status, document, 400, "verify.invalid_roles")
    # 探针 5：实现者任 verifier。
    status, document = post_verify(client, task1, token, "agent-t24", "op-t24-b",
                                   results_doc=full_results("agent-t24"), evidence_files=upload)
    expect("实现者自验", status, document, 400, "verify.self_review")
    # 探针 7：spec_pin 不符。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results(OPERATOR_USER, spec_pin={"spec_id": "spec-ghost"}),
                                   evidence_files=upload)
    expect("spec_pin 不符", status, document, 400, "verify.spec_pin_mismatch")
    # 探针 8：服务端零用例执行。
    if not bool(not _MARKER.exists()):
        failures.append("上传式 verify 服务端执行了契约用例（标记文件在场）")
    # 探针 9：happy path。
    status, document = post_verify(client, task1, token, OPERATOR_USER, "op-t24-b",
                                   results_doc=full_results(OPERATOR_USER), evidence_files=upload)
    if not bool(status == 200 and (document or {}).get("ok") is True):
        failures.append(f"happy path 应 200，实际 HTTP {status}：{str(document)[:200]}")
    metadata_after, _ = read_task(task_path(bound, task1))
    if not bool(metadata_after.get("state") == "Verified"):
        failures.append(f"happy path 后任务应 Verified，实际 {metadata_after.get('state')}")

    _MARKER.unlink(missing_ok=True)
    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())