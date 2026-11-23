"""case-unreachable-repo：AC-14 不可达远端拒绝（must，目标形态，起草红/实现绿）。

探针：
  1. state_repo 指向不存在路径的 file:// URL → 400 project.state_repo_unreachable；
  2. state_repo 指向存在但非 git 的目录（file:// 形态）→ 400 project.state_repo_unreachable；
  3. code_repo 形态非法（裸字符串非 URL 非 scp-like，如 "not-a-url"）→ 400 project.code_repo_invalid；
  4. 校验顺序：code_repo 平台回退禁优先于 state_repo 可达性（state 不可达 + code=平台路径 →
     project.platform_repo_forbidden）；
  5. 零副作用：注册表无残留、服务端存储无半成品克隆（经列表与后续同名重注册成功证明）。
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_project_list, api_register, Checker, login, unique,
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        ok_state = BareRepos.url(repos.make_bare("unr-state-ok.git"))
        ok_code = BareRepos.url(repos.make_bare("unr-code-ok.git"))

        with tempfile.TemporaryDirectory(prefix="aidev-t17-unr-") as tmp:
            not_git = Path(tmp) / "not-git"
            not_git.mkdir()
            (not_git / "README.txt").write_text("not a repo\n", encoding="utf-8")

            # 1) 不存在远端
            ghost = (Path(tmp) / "ghost.git").resolve().as_uri()
            status, payload = api_register(bearer, unique("t17-unr"), ghost, ok_code)
            checker.expect(
                status == 400 and (payload.get("error") or {}).get("code") == "project.state_repo_unreachable",
                "不存在远端应 400 project.state_repo_unreachable",
                actual={"status": status, "payload": payload})

            # 2) 非 git 目录（file:// 形态）
            status, payload = api_register(bearer, unique("t17-unr"), not_git.resolve().as_uri(), ok_code)
            checker.expect(
                status == 400 and (payload.get("error") or {}).get("code") == "project.state_repo_unreachable",
                "非 git 远端应 400 project.state_repo_unreachable",
                actual={"status": status, "payload": payload})

            # 3) code_repo 形态非法
            status, payload = api_register(bearer, unique("t17-unr"), ok_state, "not-a-url")
            checker.expect(
                status == 400 and (payload.get("error") or {}).get("code") == "project.code_repo_invalid",
                "code_repo 形态非法应 400 project.code_repo_invalid",
                actual={"status": status, "payload": payload})

            # 4) 顺序：回退禁优先于可达性
            platform = os.environ.get("SIGNET_PLATFORM_REPO")
            status, payload = api_register(bearer, unique("t17-unr"), ghost, platform)
            checker.expect(
                status == 400 and (payload.get("error") or {}).get("code") == "project.platform_repo_forbidden",
                "回退禁应优先于可达性（state 不可达 + code=平台 → platform_repo_forbidden）",
                actual={"status": status, "payload": payload})

        # 5) 零副作用 + 重注册成功（证明无半成品残留）
        status, payload = api_project_list(bearer)
        names = [p.get("name") for p in (payload.get("result") or {}).get("projects") or []]
        checker.expect(not any(str(n or "").startswith("t17-unr") for n in names),
                       "拒绝注册不得残留于注册表", actual=names)
        status, payload = api_register(bearer, unique("t17-unr-ok"), ok_state, ok_code)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "拒绝后同远端重注册应成功（无半成品残留）", actual=payload)
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
