"""case-bootstrap：AC-12 新项目引导骨架（must，目标形态，起草红/实现绿）。

探针：注册空远端项目 → git 克隆其远端 sink 断言——
  1. 目录骨架在场：requirements/、events/、specs/、tasks/、project.json；
  2. 初始 hints.md 在场且含「如何反哺」节（两锚点：hints-proposal.md 与 enhancement 动词）；
  3. 首个引导需求 requirements/getting-started.md 在场，正文含"确认需求"与"任务"首步指引锚点；
  4. project.json 的 project_id 与注册返回一致；
  5. 骨架为单笔提交推送（git log 自注册后恰一笔骨架提交——操作性：注册前远端零 ref）。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_register, Checker, clone_remote, git, login, require_pid, unique,
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("boot-state.git")
        code = repos.make_bare("boot-code.git")
        status, payload = api_register(bearer, unique("t17-boot"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "引导骨架"):
            return checker.emit()

        with tempfile.TemporaryDirectory(prefix="aidev-t17-boot-") as tmp:
            work = clone_remote(state, "probe", tmp)

            # 1) 目录骨架
            for rel in ["requirements", "events", "specs", "tasks", "project.json", "hints.md"]:
                checker.expect((work / rel).exists(), f"骨架应有 {rel}", actual=None)

            # 2) hints.md 反哺节
            hints = (work / "hints.md").read_text(encoding="utf-8") if (work / "hints.md").is_file() else ""
            checker.expect("反哺" in hints, "hints.md 应含反哺节标题", actual=hints[:120])
            checker.expect("hints-proposal.md" in hints, "hints.md 应锚 hints-proposal.md", actual=hints[:200])
            checker.expect("enhancement" in hints, "hints.md 应锚 enhancement 动词", actual=hints[:200])

            # 3) 引导需求
            gs = work / "requirements" / "getting-started.md"
            checker.expect(gs.is_file(), "应有 requirements/getting-started.md", actual=None)
            if gs.is_file():
                body = gs.read_text(encoding="utf-8")
                checker.expect("确认" in body and "任务" in body,
                               "引导需求应含确认需求/建任务首步指引", actual=body[:200])

            # 4) project.json project_id 一致
            pj = json.loads((work / "project.json").read_text(encoding="utf-8"))
            checker.expect(pj.get("project_id") == pid,
                           "project.json project_id 应=注册返回", actual=pj)

            # 5) 骨架单笔提交（注册前远端零 ref → 注册后 HEAD 即骨架提交）
            log = git(work, "log", "--format=%H %s", "origin/main").stdout.splitlines()
            checker.expect(len(log) == 1, "注册后远端应恰一笔骨架提交", actual=log)
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
