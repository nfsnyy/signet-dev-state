"""case-project-register：AC-01 注册强绑定双仓必填（must，目标形态，起草红/实现绿）。

探针：
  1. 成功注册：body {name, state_repo(file:// bare), code_repo(file:// bare)} → 200，
     project 恰含八键 {project_id(project- 前缀), name, state_repo, code_repo, status=active,
     owner=编排账号, created_at, builtin=false}；
  2. 缺 code_repo → 400 project.code_repo_required；缺 state_repo → 400 project.state_repo_required；
  3. 本地路径形态（盘符 C:\\...、POSIX 绝对 /...、相对 a/b）→ 400 project.repo_path_forbidden；
  4. 全部拒绝零副作用：注册表不出现对应记录（列表无新增）、bare 远端零写（无 ref 线索）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_project_list, api_register, Checker, login, unique,
)


def expect_reject(checker, status, payload, code, label):
    checker.expect(
        status == 400 and payload.get("ok") is False
        and (payload.get("error") or {}).get("code") == code,
        f"{label}: 应 400 {code}", actual={"status": status, "payload": payload},
    )


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("state-ok.git")
        code = repos.make_bare("code-ok.git")
        state_url = BareRepos.url(state)
        code_url = BareRepos.url(code)

        # 1) 成功注册
        name = unique("t17-reg")
        status, payload = api_register(bearer, name, state_url, code_url)
        project = (payload.get("result") or {}).get("project") or {}
        checker.expect(status == 200 and payload.get("ok") is True,
                       "注册应 200 ok", actual={"status": status, "payload": payload})
        expected_keys = {"project_id", "name", "state_repo", "code_repo",
                         "status", "owner", "created_at", "builtin"}
        checker.expect(set(project.keys()) == expected_keys,
                       "project 应恰含八键", actual=sorted(project.keys()))
        checker.expect(bool(str(project.get("project_id") or "").startswith("project-")),
                       "project_id 应 project- 前缀", actual=project.get("project_id"))
        checker.expect(project.get("name") == name, "name 应回显", actual=project.get("name"))
        checker.expect(project.get("status") == "active", "status 应 active", actual=project.get("status"))
        checker.expect(project.get("builtin") is False, "builtin 应 false", actual=project.get("builtin"))
        checker.expect(bool(project.get("created_at")), "created_at 应非空", actual=project.get("created_at"))

        # 2) 缺件拒绝
        status, payload = api_register(bearer, unique("t17-nocode"), state_url, "")
        expect_reject(checker, status, payload, "project.code_repo_required", "缺 code_repo")
        status, payload = api_register(bearer, unique("t17-nostate"), "", code_url)
        expect_reject(checker, status, payload, "project.state_repo_required", "缺 state_repo")

        # 3) 路径形态拒绝
        for label, bad in [("盘符形态", "C:\\somewhere\\repo.git"),
                           ("POSIX 绝对", "/tmp/repo.git"),
                           ("相对形态", "a/b")]:
            status, payload = api_register(bearer, unique("t17-path"), bad, code_url)
            expect_reject(checker, status, payload, "project.repo_path_forbidden", f"state_repo {label}")
            status, payload = api_register(bearer, unique("t17-path"), state_url, bad)
            expect_reject(checker, status, payload, "project.repo_path_forbidden", f"code_repo {label}")

        # 4) 零副作用：注册表无拒绝残留 + 远端零写
        status, payload = api_project_list(bearer)
        projects = (payload.get("result") or {}).get("projects") or []
        rejected_names = [p.get("name") for p in projects if str(p.get("name") or "").startswith("t17-nocode")  # noqa: E501
                          or str(p.get("name") or "").startswith("t17-nostate")
                          or str(p.get("name") or "").startswith("t17-path")]
        checker.expect(rejected_names == [], "拒绝注册不得残留于注册表", actual=rejected_names)
        for bare in (state, code):
            refs = __import__("subprocess").run(
                ["git", "-C", str(bare), "for-each-ref", "--format=%(refname)"],
                capture_output=True, text=True).stdout.split()
            # 成功注册的 state 远端可以已有骨架 push；code 远端必须始终零 ref。
            if bare == code:
                checker.expect(refs == [], "code 远端应零写（无 ref）", actual=refs)
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
