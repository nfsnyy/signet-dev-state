"""case-verify-execute-retired：AC-02——服务端 verify --execute 净室退役（规格目标红）。

in-proc TestClient（私有 HOME + 临时绑定仓 + 内置非代码任务夹具，单任务 + 探针间
git reset 复位——红态下拒绝不生效（200 落账）时复位再走下一探针）。
探针全集：
  1. multipart verify execute=true → 400 verify.execute_retired，零副作用（状态保持
     Implemented、事件流水与 HEAD 不变）（基线红：服务端净室真执行用例并 200 落账）；
  2. JSON verify execute=true → 同上（基线红：同 1）；
  3. 护栏：上传式 verify（results + evidence 字节）在服务端进程无
     SIGNET_PLATFORM_REPO 时照常 200 Verified——verify 不依赖预置平台仓路径
     （现行即绿，红绿两态均应为绿）。
基线红：探针 1/2——execute 退役错误码不存在，服务端仍执行契约用例。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-retired-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, bearer, ensure_builtin_record,
    error_code, event_types, head_of, load_aidev, login_token, make_bound_repo,
    make_frozen_task, make_implemented_task, make_operator, post_verify, report,
    reset_bound, results_document, sha256_bytes, write_three_piece, FIXTURE_CASE_OK,
)

_EVIDENCE_BYTES = b"case-fixture log bytes\n"


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.domain import task_path
    from aidev.taskfile import read_task
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-retired-")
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
    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-retired")
    make_implemented_task(bound, aidev, task_id)
    metadata, _ = read_task(task_path(bound, task_id))

    def expect_retired(label, **kwargs):
        head_before = head_of(bound)
        events_before = len(event_types(bound, task_id))
        status, document = post_verify(client, task_id, token, OPERATOR_USER, "op-t24-b", **kwargs)
        if not bool(status == 400 and error_code(document) == "verify.execute_retired"):
            failures.append(f"{label} 应 400 verify.execute_retired，实际 HTTP {status} "
                            f"code={error_code(document)}：{str(document)[:200]}")
        current, _ = read_task(task_path(bound, task_id))
        events_after = len(event_types(bound, task_id))
        if not bool(current.get("state") == "Implemented" and events_after == events_before
                    and head_of(bound) == head_before):
            failures.append(f"{label} 非零副作用（state={current.get('state')}，"
                            f"事件 {events_before}→{events_after}）")
        reset_bound(bound, head_before)

    # 探针 1/2：multipart 与 JSON 两形态 execute=true 均退役。
    expect_retired("multipart execute=true", execute=True)
    head_before = head_of(bound)
    response = client.post(f"/api/tasks/{task_id}/verify",
                           json={"verifier": OPERATOR_USER, "confirmed_by": "op-t24-b",
                                 "execute": "true", "repo": BUILTIN_PID},
                           headers=bearer(token))
    try:
        document = response.json()
    except ValueError:
        document = None
    if not bool(response.status_code == 400 and error_code(document) == "verify.execute_retired"):
        failures.append(f"JSON execute=true 应 400 verify.execute_retired，实际 HTTP "
                        f"{response.status_code} code={error_code(document)}：{str(document)[:200]}")
    current, _ = read_task(task_path(bound, task_id))
    if not bool(current.get("state") == "Implemented" and head_of(bound) == head_before):
        failures.append(f"JSON execute=true 非零副作用（state={current.get('state')}）")
    reset_bound(bound, head_before)

    # 探针 3（护栏）：上传式 verify 在无 SIGNET_PLATFORM_REPO 的服务端进程环境照常。
    evidence = [{"filename": "case-fixture.log", "sha256": sha256_bytes(_EVIDENCE_BYTES)}]
    document3 = results_document(metadata, OPERATOR_USER, evidence)
    saved = os.environ.pop("SIGNET_PLATFORM_REPO", None)
    try:
        status3, document3_resp = post_verify(
            client, task_id, token, OPERATOR_USER, "op-t24-b", results_doc=document3,
            evidence_files=[("case-fixture.log", _EVIDENCE_BYTES)])
    finally:
        if saved is not None:
            os.environ["SIGNET_PLATFORM_REPO"] = saved
    if not bool(status3 == 200 and (document3_resp or {}).get("ok") is True):
        failures.append(f"无 SIGNET_PLATFORM_REPO 上传式 verify 应 200，实际 HTTP {status3}："
                        f"{str(document3_resp)[:200]}")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())