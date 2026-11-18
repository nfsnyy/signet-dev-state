"""case-bootstrap-clean：AC-13 规范经 API、零债务复制（must，目标形态，起草红/实现绿）。

探针：注册空远端项目 → 远端内容在骨架 push 后——
  1. 工作树文件集合恰好=骨架全集（无 .git 以外外来文件：无平台仓 tasks/ 内容、无 specs/ 冻结件、
     无其它项目历史文件）；
  2. hints.md 只引用平台规范（/api/norms 路径在场）且不内嵌规范全文——
     不应出现「三件套编写规范」全文锚点（该标题串长度>20 的成段复制视为内嵌）。
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_register, Checker, clone_remote, git, login, require_pid, unique,
)

SKELETON = {"requirements", "events", "specs", "tasks", "project.json", "hints.md"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("clean-state.git")
        code = repos.make_bare("clean-code.git")
        status, payload = api_register(bearer, unique("t17-clean"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "零债务骨架"):
            return checker.emit()

        with tempfile.TemporaryDirectory(prefix="aidev-t17-clean-") as tmp:
            work = clone_remote(state, "probe", tmp)
            top = sorted(p.name for p in work.iterdir() if p.name != ".git")
            checker.expect(set(top) == SKELETON,
                           "顶层应恰为骨架全集", actual=top)

            # requirements/ 只有引导需求（无外来需求）
            reqs = sorted(p.name for p in (work / "requirements").iterdir())
            checker.expect(reqs == ["getting-started.md"],
                           "requirements/ 应只含引导需求", actual=reqs)

            # specs/ 与 tasks/ 仅含 Git 空目录占位，无平台或其它项目历史
            specs_entries = sorted(p.name for p in (work / "specs").iterdir())
            tasks_entries = sorted(p.name for p in (work / "tasks").iterdir())
            checker.expect(specs_entries == [".gitkeep"], "specs/ 应仅含 .gitkeep 占位", actual=specs_entries)
            checker.expect(tasks_entries == [".gitkeep"], "tasks/ 应仅含 .gitkeep 占位", actual=tasks_entries)

            # hints.md 规范引用与零内嵌
            hints = (work / "hints.md").read_text(encoding="utf-8")
            checker.expect("/api/norms" in hints, "hints.md 应引用 /api/norms", actual=hints[:200])
            checker.expect("三件套编写规范" not in hints,
                           "hints.md 不得内嵌三件套编写规范全文", actual=hints[:200])
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
