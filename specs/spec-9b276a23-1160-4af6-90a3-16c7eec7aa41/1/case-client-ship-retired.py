"""case-client-ship-retired：AC-09——operator 客户端本机 ship 退役（规格目标红）。

真实服务（ServerSession）+ 内置项目夹具（code_class 任务已 Verified）+ CLI 侧
脏工作副本（SIGNET_CODE_REPO 指向含未提交改动的 code 远端 clone）。探针全集：
  1. CLI `ship` 动词退役：退出码非 0（argparse 不识动词）且脏工作副本零副作用
     （无 commit/push、未提交改动原样）（基线红：local_git_ship 提交并推送脏副本）；
  2. CLI `close --ship`（内置任务）：服务端推送已验收 merge_commit——远端 main
     前进到 task.shipped payload.commit_hash 且 via="server-push"，脏工作副本
     零副作用（基线红：CLI 先跑本机 ship 提交推送脏副本，close 落旧形貌 payload）；
  3. 客户端 zip 不再含 legacy_ship.py（基线红：成员清单仍含）。
基线红：探针 1/2/3——客户端本机 ship 通道仍在服役。
"""

import io
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t24-retirecli-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t24_common import (  # noqa: E402
    BUILTIN_PID, OPERATOR_PASSWORD, OPERATOR_USER, ServerSession,
    ensure_builtin_record, git, http_raw, load_aidev, login_token, make_bound_repo,
    make_code_remote, make_frozen_task, make_operator, push_task_branch, read_events,
    report, run_cli, submit_code_or_pin, verify_upload, write_three_piece,
    FIXTURE_CASE_OK,
)


def main():
    started = time.monotonic()
    failures = []
    aidev = load_aidev()
    from aidev.web.app import create_app
    from starlette.testclient import TestClient

    temporary = tempfile.TemporaryDirectory(prefix="t24-retirecli-")
    root = Path(temporary.name)
    remote, seed = make_code_remote(root)
    bound = make_bound_repo(root, BUILTIN_PID, name="t24-builtin",
                            code_remote_url=remote.as_uri(), with_sink=False)
    ensure_builtin_record(aidev, bound)
    make_operator()
    three_piece = write_three_piece(root / "three-piece", [
        ("case-fixture-ok", "case-fixture-ok.py", FIXTURE_CASE_OK),
    ], [("AC-01", "must", ["REQ-7"])])

    # Verified 代码任务（in-proc 编排，服务端经绑定仓直读）。
    app = create_app(str(bound))
    probe_client = TestClient(app)
    token = login_token(probe_client, OPERATOR_USER, OPERATOR_PASSWORD)
    if not token:
        failures.append("夹具 operator 登录失败（环境异常，非规格断言）")
        return report(False, failures, started)
    task_id = make_frozen_task(bound, aidev, three_piece, title="t24-cli-close-ship", code_class=True)
    commit = push_task_branch(remote, seed, task_id)
    code = {"code_repo_id": BUILTIN_PID, "branch": f"task/{task_id}", "commit_hash": commit}
    submit_code_or_pin(bound, aidev, task_id, code)
    status, document = verify_upload(probe_client, bound, task_id, token, code=code)
    if not bool(status == 200):
        failures.append(f"verify 应 200，实际 HTTP {status}：{str(document)[:200]}")

    # CLI 侧脏工作副本（code 远端 clone + 未提交改动）。
    worktree = root / "cli-worktree"
    clone = git(root, "clone", str(remote), str(worktree), check=False)
    if clone.returncode != 0:
        failures.append(f"CLI 侧工作副本 clone 失败（环境异常）：{clone.stderr[-200:]}")
        return report(False, failures, started)
    git(worktree, "config", "user.name", "t24-fixture")
    git(worktree, "config", "user.email", "t24@fixture.local")
    (worktree / "dirty.txt").write_text("uncommitted local change\n", encoding="utf-8")

    def worktree_state():
        head = git(worktree, "rev-parse", "HEAD").stdout.strip()
        dirty = git(worktree, "status", "--porcelain").stdout.strip()
        return head, dirty

    def remote_main():
        return git(remote, "rev-parse", "main").stdout.strip()

    server = ServerSession(bound, Path(_PRIVATE_HOME))
    try:
        code_cli, text_cli = run_cli(Path(os.environ["SIGNET_PLATFORM_REPO"]), Path(_PRIVATE_HOME),
                                     server.base_url,
                                     ["aidev-operator.py", "login", "--user", OPERATOR_USER,
                                      "--password", OPERATOR_PASSWORD])
        if code_cli != 0:
            failures.append(f"CLI 登录失败（环境异常，非规格断言）：{text_cli[-200:]}")
            return report(False, failures, started)

        base_main = remote_main()
        head_before, _dirty_before = worktree_state()

        # 探针 1：CLI ship 动词退役 + 零本机副作用。
        code, text = run_cli(Path(os.environ["SIGNET_PLATFORM_REPO"]), Path(_PRIVATE_HOME),
                             server.base_url,
                             ["aidev-operator.py", "ship", "--task-id", task_id],
                             extra_env={"SIGNET_CODE_REPO": str(worktree)})
        head_after, dirty_after = worktree_state()
        if not bool(code != 0 and head_after == head_before and dirty_after):
            failures.append(f"CLI ship 应退役（非零退出且零本机副作用），实际退出 {code}、"
                            f"HEAD {head_before[:8]}→{head_after[:8]}、脏面 {'在' if dirty_after else '被提交'}"
                            f"——本机 ship 通道仍在服役：{text[-200:]}")

        # 探针 2：CLI close --ship 服务端推送 + 零本机副作用。
        code, text = run_cli(Path(os.environ["SIGNET_PLATFORM_REPO"]), Path(_PRIVATE_HOME),
                             server.base_url,
                             ["aidev-operator.py", "close", "--task-id", task_id,
                              "--decision", "accept", "--actor", OPERATOR_USER,
                              "--ship", "--repo", BUILTIN_PID],
                             timeout=90, extra_env={"SIGNET_CODE_REPO": str(worktree)})
        head_after, dirty_after = worktree_state()
        if not bool(code == 0):
            failures.append(f"CLI close --ship 应退出 0，实际 {code}：{text[-300:]}")
        if not bool(head_after == head_before and dirty_after):
            failures.append(f"close --ship 本机零副作用：HEAD {head_before[:8]}→{head_after[:8]}、"
                            f"脏面 {'在' if dirty_after else '被提交推送'}")
        shipped = [event for event in read_events(bound)
                   if event.get("task_id") == task_id and event.get("event_type") == "task.shipped"]
        payload = (shipped[-1].get("payload") or {}) if shipped else {}
        main_after = remote_main()
        if not bool(payload.get("via") == "server-push" and main_after == payload.get("commit_hash")
                    and main_after != base_main):
            failures.append(f"服务端 ship：远端 main 应前进到 server-push 的 payload.commit_hash，"
                            f"实际 main={main_after[:8]}（base={base_main[:8]}）payload={payload}")

        # 探针 3：客户端 zip 不含 legacy_ship.py。
        status, blob = http_raw(server.base_url, "/api/client/download")
        members = []
        if status == 200 and blob:
            try:
                members = zipfile.ZipFile(io.BytesIO(blob)).namelist()
            except zipfile.BadZipFile:
                members = []
        if not bool(members and "signet_client/legacy_ship.py" not in members):
            failures.append(f"客户端 zip 不应含 legacy_ship.py（实际成员含="
                            f"{'signet_client/legacy_ship.py' in members}）——本机 ship 模块未退役")
    finally:
        server.close()
    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())