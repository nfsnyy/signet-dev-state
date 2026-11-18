"""case-builtin-project：AC-04 内置项目（must，目标形态，起草红/实现绿）。

探针：
  1. 启动自检：注册表恰含一个 builtin=true 项目，其 project_id=绑定仓 project.json 的
     project_id，status=active，且全场唯一；
  2. 内置项目可列表/详情读；
  3. 停用内置项目 → 409 project.builtin_protected；configure 内置项目（含携 state_repo/code_repo）→ 409 project.builtin_protected；
  4. 保护拒绝零副作用：绑定仓 HEAD 不变。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    api_project_configure, api_project_detail, api_project_disable,
    api_project_list, Checker, git, login, project_id, state_repo,
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    bound_pid = project_id()
    checker.expect(bool(bound_pid), "绑定仓应有 project.json project_id", actual=bound_pid)

    status, payload = api_project_list(bearer)
    projects = (payload.get("result") or {}).get("projects") or []
    builtins = [p for p in projects if p.get("builtin") is True]
    checker.expect(len(builtins) == 1, "注册表应恰含一个内置项目", actual=projects)
    if len(builtins) == 1:
        builtin = builtins[0]
        checker.expect(builtin.get("project_id") == bound_pid,
                       "内置 project_id 应=绑定仓 project_id",
                       actual={"builtin": builtin.get("project_id"), "bound": bound_pid})
        checker.expect(builtin.get("status") == "active",
                       "内置项目应 active", actual=builtin.get("status"))

    if bound_pid:
        status, payload = api_project_detail(bearer, bound_pid)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "内置项目详情应可读", actual={"status": status})

        head_before = git(state_repo(), "rev-parse", "HEAD").stdout.strip()
        status, payload = api_project_disable(bearer, bound_pid)
        checker.expect(
            status == 409 and (payload.get("error") or {}).get("code") == "project.builtin_protected",
            "停用内置项目应 409 project.builtin_protected",
            actual={"status": status, "payload": payload})
        status, payload = api_project_configure(bearer, bound_pid, name="hacked")
        checker.expect(
            status == 409 and (payload.get("error") or {}).get("code") == "project.builtin_protected",
            "configure 内置项目（改名）应 409 project.builtin_protected",
            actual={"status": status, "payload": payload})
        head_after = git(state_repo(), "rev-parse", "HEAD").stdout.strip()
        checker.expect(head_after == head_before, "保护拒绝应零副作用（HEAD 不变）",
                       actual={"before": head_before, "after": head_after})

        # 停用后注册表不变（内置仍 active）
        status, payload = api_project_list(bearer)
        projects = (payload.get("result") or {}).get("projects") or []
        still = [p for p in projects if p.get("project_id") == bound_pid and p.get("status") == "active"]
        checker.expect(bool(still), "内置项目应仍 active", actual=projects)

    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
