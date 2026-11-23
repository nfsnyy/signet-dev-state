"""case-state-fetch：AC-06 状态仓读前 fetch（must，目标形态，起草红/实现绿）。

探针：
  1. 注册项目 A → 平台读面可见骨架（任务列表含引导任务以外的空态/或 requirements 含
     getting-started）；
  2. 绕过平台：直克隆 A 的远端 sink，向 tasks/ 写入外部任务目录并 push；
  3. 平台读面（GET /api/tasks?repo=A）立即列出外部任务——读前 fetch 生效；
  4. 第二次外部 push（更新任务标题）同样立即可见（非一次性缓存）；
  5. 外部写入不破坏平台后续写动词（在 A 再建任务成功，证明 fetch+整合后写路径可用）。
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_init_task, api_register, api_task_detail, api_task_list,
    Checker, clone_remote, git, login, require_pid, unique,
)

TASK_MD = """---
{frontmatter}
---

# {title}
"""


def write_task(work, task_id, title):
    task_dir = work / "tasks" / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    import json as _json
    frontmatter = _json.dumps({
        "created_at": "2026-11-17T01:00:00.000Z",
        "owner": "t17-ext",
        "requirement": "external",
        "spec_id": None,
        "spec_pin": None,
        "state": "Ready",
        "task_id": task_id,
        "title": title,
        "updated_at": "2026-11-17T01:00:00.000Z",
    }, ensure_ascii=False, indent=1)
    (task_dir / "task.md").write_text(
        TASK_MD.format(frontmatter=frontmatter, title=title), encoding="utf-8", newline="\n")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("fetch-state.git")
        code = repos.make_bare("fetch-code.git")
        status, payload = api_register(bearer, unique("t17-fetch"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "读前 fetch"):
            return checker.emit()

        with tempfile.TemporaryDirectory(prefix="aidev-t17-fetch-") as tmp:
            work = clone_remote(state, "ext", tmp)

            ext_id = unique("task-ext")
            ext_title = unique("t17-外部任务")
            write_task(work, ext_id, ext_title)
            git(work, "add", "-A")
            git(work, "commit", "-m", "external task write")
            git(work, "push", "origin", "main")

            status, payload = api_task_list(bearer, repo=pid)
            tasks = (payload.get("result") or {}).get("tasks") or []
            hit = [t for t in tasks if t.get("task_id") == ext_id]
            checker.expect(status == 200 and bool(hit), "外部 push 后平台读面应立即可见（读前 fetch）",
                           actual={"status": status, "tasks": tasks})
            checker.expect(hit and hit[0].get("title") == ext_title,
                           "外部任务标题应一致", actual=hit)

            # 第二次外部写入（改标题）立即可见
            new_title = unique("t17-外部任务改")
            write_task(work, ext_id, new_title)
            git(work, "add", "-A")
            git(work, "commit", "-m", "external title update")
            git(work, "push", "origin", "main")
            status, payload = api_task_detail(bearer, ext_id, repo=pid)
            checker.expect(status == 200 and (payload.get("result") or {}).get("title") == new_title,
                           "第二次外部写入应立即可见（非一次性缓存）",
                           actual={"status": status, "payload": payload})

        # 外部写入后平台自身写动词仍可用
        status, payload = api_init_task(bearer, unique("t17-fetch-after"), repo=pid)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "外部写入后平台写动词应可用", actual=payload)
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
