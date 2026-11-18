"""case-platform-repo-guard：AC-02 平台仓回退禁止（must-not，目标形态，起草红/实现绿）。

探针：code_repo / state_repo 取值为以下形态一律 400 project.platform_repo_forbidden 且零副作用——
  1. SIGNET_PLATFORM_REPO 环境值（C:/ 形态原样与反斜杠规范化形态）；
  2. 平台仓派生路径（平台仓根 + /sub 子路径、平台仓根 + 尾随斜杠变体）；
  3. 平台自身项目 project_id（绑定仓 project.json 的 project_id）；
  4. 绑定仓文件系统路径（SIGNET_STATE_REPO 值）。
零副作用：注册表无新增、绑定仓 git 状态不变（HEAD 与 events 行数前后一致）。
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_project_list, api_register, Checker, git, login, project_id,
    read_events, state_repo, unique,
)

GUARD_CODE = "project.platform_repo_forbidden"


def norm(path):
    return str(path).replace("/", "\\").rstrip("\\").lower()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    platform = os.environ.get("SIGNET_PLATFORM_REPO")
    if not platform:
        raise RuntimeError("SIGNET_PLATFORM_REPO is required")
    platform_path = Path(platform)
    bound = state_repo()
    bound_pid = project_id()
    head_before = git(bound, "rev-parse", "HEAD").stdout.strip()
    events_before = len(read_events())

    repos = BareRepos()
    try:
        state_url = BareRepos.url(repos.make_bare("guard-state.git"))
        code_url = BareRepos.url(repos.make_bare("guard-code.git"))

        platform_variants = [
            ("PLATFORM env 原值", platform),
            ("PLATFORM env 反斜杠形态", str(platform_path).replace("/", "\\")),
            ("PLATFORM 子路径派生", str(platform_path / "sub") .replace("/", "\\")),
            ("PLATFORM 尾随斜杠", platform.rstrip("/") + "/"),
        ]
        for label, value in platform_variants:
            for target, url in (("code_repo", value), ("state_repo", value)):
                fields_state, fields_code = state_url, code_url
                if target == "state_repo":
                    fields_state = value
                else:
                    fields_code = value
                status, payload = api_register(
                    bearer, unique("t17-guard"), fields_state, fields_code)
                checker.expect(
                    status == 400 and payload.get("ok") is False
                    and (payload.get("error") or {}).get("code") == GUARD_CODE,
                    f"{target}={label}: 应 400 {GUARD_CODE}",
                    actual={"status": status, "payload": payload})

        # 平台自身 project_id 作为绑定目标（state 面与 code 面）
        if bound_pid:
            status, payload = api_register(bearer, unique("t17-guard"), state_url, bound_pid)
            checker.expect(status == 400 and (payload.get("error") or {}).get("code") == GUARD_CODE,
                           f"code_repo=平台 project_id: 应 400 {GUARD_CODE}",
                           actual={"status": status, "payload": payload})
            status, payload = api_register(bearer, unique("t17-guard"), bound_pid, code_url)
            checker.expect(status == 400 and (payload.get("error") or {}).get("code") == GUARD_CODE,
                           f"state_repo=平台 project_id: 应 400 {GUARD_CODE}",
                           actual={"status": status, "payload": payload})

        # 绑定仓文件系统路径作为绑定目标
        bound_str = str(bound)
        status, payload = api_register(bearer, unique("t17-guard"), state_url, bound_str)
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == GUARD_CODE,
                       f"code_repo=绑定仓路径: 应 400 {GUARD_CODE}",
                       actual={"status": status, "payload": payload})
        status, payload = api_register(bearer, unique("t17-guard"), bound_str, code_url)
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == GUARD_CODE,
                       f"state_repo=绑定仓路径: 应 400 {GUARD_CODE}",
                       actual={"status": status, "payload": payload})

        # 零副作用
        status, payload = api_project_list(bearer)
        names = [p.get("name") for p in (payload.get("result") or {}).get("projects") or []]
        checker.expect(not any(str(n or "").startswith("t17-guard") for n in names),
                       "回退拒绝不得残留于注册表", actual=names)
        head_after = git(bound, "rev-parse", "HEAD").stdout.strip()
        checker.expect(head_after == head_before, "绑定仓 HEAD 不得变化",
                       actual={"before": head_before, "after": head_after})
        checker.expect(len(read_events()) == events_before, "绑定仓事件数不得变化",
                       actual={"before": events_before, "after": len(read_events())})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
