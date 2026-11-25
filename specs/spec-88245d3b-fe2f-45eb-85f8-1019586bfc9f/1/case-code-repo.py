"""case-code-repo：AC-01——客户端代码仓定位统一为 CODE_REPO 抽象（规格目标红）。

直调 signet_client.legacy_ship.local_git_ship（T18 冻结钉名函数，函数级消费）：
  1. SIGNET_CODE_REPO 指向任意非平台 git 工作副本（无 SIGNET_PLATFORM_REPO）：
     add/commit/push 生效、远端 HEAD 前进——新名对任意项目 clone 同语义，
     无内置项目专属分支（基线红：新名未识别，报 ship.platform_repo_required）；
  2. 仅设 SIGNET_PLATFORM_REPO（迁移期旧名兼容）：ship 照常生效（基线绿）；
  3. 两者同设：SIGNET_CODE_REPO 优先——ship 落 CODE_REPO 仓，PLATFORM 仓不动
     （基线红：旧名优先，落错仓）；
  4. 两者皆缺：ClientInputError，错误码 ship.code_repo_required 且消息点名
     SIGNET_CODE_REPO（基线红：码为 ship.platform_repo_required、消息只点旧名）；
  5. 结果键兼容：committed/pushed/noop/commit_hash/platform_repo 五键保持在
     （T18 冻结案钉名不回归）。
"""

import os
import sys
import tempfile
import time
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-coderepo-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import git, load_aidev, make_git_worktree, report  # noqa: E402

_ENV_NEW = "SIGNET_CODE_REPO"
_ENV_OLD = "SIGNET_PLATFORM_REPO"


def _set_env(new_value, old_value):
    saved = {}
    for key, value in ((_ENV_NEW, new_value), (_ENV_OLD, old_value)):
        saved[key] = os.environ.get(key)
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    return saved


def _restore_env(saved):
    for key, value in saved.items():
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value


def main():
    started = time.monotonic()
    failures = []
    load_aidev()
    from signet_client.legacy_ship import local_git_ship
    from signet_client.http import ClientInputError

    temporary = tempfile.TemporaryDirectory(prefix="t23-coderepo-")
    root = Path(temporary.name)

    def ship_probe(label, work, remote, new_value, old_value, expect_commit=True):
        saved = _set_env(new_value, old_value)
        try:
            before_remote = git(remote, "rev-parse", "refs/heads/main").stdout.strip()
            try:
                result = local_git_ship(f"task-t23-{label}")
            except ClientInputError as error:
                failures.append(f"{label}：local_git_ship 抛 ClientInputError({error.code})：{error.message[:160]}")
                return None
            except Exception as error:  # noqa: BLE001
                failures.append(f"{label}：local_git_ship 抛异常 {type(error).__name__}: {str(error)[:160]}")
                return None
            after_remote = git(remote, "rev-parse", "refs/heads/main").stdout.strip()
            head = git(work, "rev-parse", "HEAD").stdout.strip()
            if expect_commit:
                if not bool(result.get("committed") is True and result.get("pushed") is True):
                    failures.append(f"{label}：应 add/commit/push 生效，实际 {result}")
                if not bool(after_remote != before_remote and after_remote == head):
                    failures.append(f"{label}：远端 HEAD 未前进到本地 HEAD（{before_remote[:8]}→{after_remote[:8]}，本地 {head[:8]}）")
                if not bool(result.get("commit_hash") == head):
                    failures.append(f"{label}：commit_hash 应等于工作副本 HEAD，实际 {result.get('commit_hash')}")
            return result
        finally:
            _restore_env(saved)

    # 探针 1：SIGNET_CODE_REPO 指向任意非平台工作副本（旧名缺席）——新名同语义。
    work_a, remote_a = make_git_worktree(root, "repo-a")
    ship_probe("新名主用", work_a, remote_a, str(work_a), None)

    # 探针 2：仅旧名（迁移期兼容）——照常生效。
    work_b, remote_b = make_git_worktree(root, "repo-b")
    ship_probe("旧名兼容", work_b, remote_b, None, str(work_b))

    # 探针 3：两者同设——新名优先，旧名仓不得被触碰。
    work_c1, remote_c1 = make_git_worktree(root, "repo-c1")
    work_c2, remote_c2 = make_git_worktree(root, "repo-c2")
    remote_c2_before = git(remote_c2, "rev-parse", "refs/heads/main").stdout.strip()
    ship_probe("新名优先", work_c1, remote_c1, str(work_c1), str(work_c2))
    remote_c2_after = git(remote_c2, "rev-parse", "refs/heads/main").stdout.strip()
    if not bool(remote_c2_after == remote_c2_before):
        failures.append("新名优先：旧名仓被误 ship（远端 HEAD 变动），CODE_REPO 未优先")

    # 探针 4：两者皆缺——错误码 ship.code_repo_required 且消息点名 SIGNET_CODE_REPO。
    saved = _set_env(None, None)
    try:
        try:
            local_git_ship("task-t23-noenv")
            failures.append("皆缺探针：local_git_ship 未抛错（应 ship.code_repo_required）")
        except ClientInputError as error:
            if not bool(error.code == "ship.code_repo_required"):
                failures.append(f"皆缺探针：错误码应 ship.code_repo_required，实际 {error.code}")
            if not bool(_ENV_NEW in error.message):
                failures.append(f"皆缺探针：错误消息应点名 SIGNET_CODE_REPO，实际：{error.message[:160]}")
        except Exception as error:  # noqa: BLE001
            failures.append(f"皆缺探针：异常类型不符 {type(error).__name__}: {str(error)[:160]}")
    finally:
        _restore_env(saved)

    # 探针 5：结果键兼容（T18 钉名五键）。
    work_d, remote_d = make_git_worktree(root, "repo-d")
    result = ship_probe("键兼容", work_d, remote_d, str(work_d), None)
    if isinstance(result, dict):
        missing = [key for key in ("committed", "pushed", "noop", "commit_hash", "platform_repo") if key not in result]
        if missing:
            failures.append(f"键兼容：ship 结果缺键 {missing}（T18 钉名不回归）")

    temporary.cleanup()
    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
