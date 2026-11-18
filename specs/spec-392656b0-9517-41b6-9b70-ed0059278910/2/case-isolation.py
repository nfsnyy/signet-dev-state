"""case-isolation：AC-05 独立克隆与 project_id 隔离边界（must，目标形态，起草红/实现绿）。

探针（双项目 A/B + 内置项目）：
  1. 在 A 建任务、在 B 建任务（repo=各自 project_id）；B 上下文读 A 任务详情 → 404 task.not_found；
  2. A 的独有需求（真实 API 创建于 A）不进 B 的需求列表，A 列表含之；
  3. A 的凭据不进 B 的凭据列表（各签发一枚 PAT 后互查）；
  4. 全部零副作用：两次跨项目误读后，A/B 各自事件数不增、任务状态不变；
  5. 事件 project_id 戳：A 的 events.jsonl 事件均带 project_id=A（经 A 的远端 sink 克隆断言）。
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_init_task, api_issue_pat, api_project_credentials, api_register,
    api_task_detail, api_task_list, Checker, clone_remote, events_of_type, git,
    login, request, require_pid, unique,
)


def register(checker, bearer, repos, label):
    state = repos.make_bare(f"{label}-state.git")
    code = repos.make_bare(f"{label}-code.git")
    status, payload = api_register(bearer, unique(f"t17-{label}"), BareRepos.url(state), BareRepos.url(code))
    pid = (payload.get("result") or {}).get("project", {}).get("project_id")
    checker.expect(bool(pid), f"{label} 注册应成功", actual=payload)
    return pid, state, code


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        pid_a, state_a, _ = register(checker, bearer, repos, "iso-a")
        pid_b, state_b, _ = register(checker, bearer, repos, "iso-b")
        if not (require_pid(checker, pid_a, "隔离边界 A") and require_pid(checker, pid_b, "隔离边界 B")):
            return checker.emit()

        status, payload = api_init_task(bearer, unique("t17-task-a"), repo=pid_a)
        checker.expect(status == 200 and payload.get("ok") is True, "A 建任务应成功", actual=payload)
        task_a = (payload.get("result") or {}).get("task_id")
        status, payload = api_init_task(bearer, unique("t17-task-b"), repo=pid_b)
        task_b = (payload.get("result") or {}).get("task_id")
        checker.expect(bool(task_a) and bool(task_b), "双项目任务应建齐",
                       actual={"a": task_a, "b": task_b})

        # 1) 任务详情跨项目 404
        status, payload = api_task_detail(bearer, task_a, repo=pid_b)
        checker.expect(status == 404 and (payload.get("error") or {}).get("code") == "task.not_found",
                       "B 上下文读 A 任务应 404 task.not_found",
                       actual={"status": status, "payload": payload})
        status, payload = api_task_detail(bearer, task_a, repo=pid_a)
        checker.expect(status == 200, "A 上下文读 A 任务应 200", actual={"status": status})

        # 2) 任务列表隔离
        status, payload = api_task_list(bearer, repo=pid_a)
        tasks_a = [t.get("task_id") for t in (payload.get("result") or {}).get("tasks") or []]
        checker.expect(task_a in tasks_a and task_b not in tasks_a,
                       "A 列表应只含 A 任务", actual=tasks_a)
        status, payload = api_task_list(bearer, repo=pid_b)
        tasks_b = [t.get("task_id") for t in (payload.get("result") or {}).get("tasks") or []]
        checker.expect(task_b in tasks_b and task_a not in tasks_b,
                       "B 列表应只含 B 任务", actual=tasks_b)

        # 3) 需求隔离：经真实 API 在 A 创建独有需求（非仅比对同名骨架文件）
        req_id = unique("req-iso-a")
        status, payload = request("POST", "/api/requirements", bearer=bearer, fields={
            "requirement_id": req_id, "title": unique("t17-需求A"),
            "body": "iso probe requirement\n\n## 判据条目\n", "entries": [], "repo": pid_a,
        })
        checker.expect(status == 200 and payload.get("ok") is True,
                       "A 经真实 API 建需求应成功", actual={"status": status, "payload": payload})
        status, payload = request("GET", f"/api/requirements?repo={pid_a}", bearer=bearer)
        reqs_a = [r.get("requirement_id") for r in (payload.get("result") or {}).get("requirements") or []]
        status_b, payload_b = request("GET", f"/api/requirements?repo={pid_b}", bearer=bearer)
        reqs_b = [r.get("requirement_id") for r in (payload_b.get("result") or {}).get("requirements") or []]
        checker.expect(req_id in reqs_a, "A 需求列表应含其独有需求", actual=reqs_a)
        checker.expect(req_id not in reqs_b, "B 需求列表不得含 A 的独有需求", actual=reqs_b)
        getting_started = "getting-started"
        checker.expect(getting_started in reqs_a and getting_started in reqs_b,
                       "两项目应各自含骨架引导需求（互不从对方泄漏同名文件）",
                       actual={"a": reqs_a, "b": reqs_b})

        # 4) 凭据隔离
        status, payload = api_issue_pat(bearer, unique("t17-pat-a"), pid_a)
        pat_a = (payload.get("result") or {}).get("pat_id")
        status, payload = api_issue_pat(bearer, unique("t17-pat-b"), pid_b)
        pat_b = (payload.get("result") or {}).get("pat_id")
        checker.expect(bool(pat_a) and bool(pat_b), "双项目 PAT 应签发成功",
                       actual={"a": pat_a, "b": pat_b})
        status, payload = api_project_credentials(bearer, pid_a)
        creds_a = [c.get("pat_id") for c in (payload.get("result") or {}).get("credentials") or []]
        checker.expect(pat_a in creds_a and pat_b not in creds_a,
                       "A 凭据列表应只含 A 凭据", actual=creds_a)
        status, payload = api_project_credentials(bearer, pid_b)
        creds_b = [c.get("pat_id") for c in (payload.get("result") or {}).get("credentials") or []]
        checker.expect(pat_b in creds_b and pat_a not in creds_b,
                       "B 凭据列表应只含 B 凭据", actual=creds_b)

        # 5) 零副作用：跨项目误读不落事件（A 远端事件集合在误读前后一致）
        with tempfile.TemporaryDirectory(prefix="aidev-t17-iso-") as tmp:
            work = clone_remote(state_a, "probe", tmp)
            before = git(work, "log", "--format=%H", "origin/main").stdout.split()
            checker.expect(bool(before), "A 远端应有骨架提交", actual=before)
            # 重复一次跨项目误读，再核对远端未前进（服务端不应为拒绝写任何东西）
            api_task_detail(bearer, task_a, repo=pid_b)
            git(work, "fetch", "origin")
            after = git(work, "log", "--format=%H", "origin/main").stdout.split()
            checker.expect(after == before, "跨项目误读应零副作用（A 远端不前进）",
                           actual={"before": before, "after": after})

        # 6) 事件 project_id 戳：A 远端全部事件带 project_id=A
        with tempfile.TemporaryDirectory(prefix="aidev-t17-iso2-") as tmp:
            work_a = clone_remote(state_a, "probe2", tmp)
            events_path = work_a / "events" / "events.jsonl"
            if events_path.is_file():
                lines = [ln for ln in events_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
                import json as _json
                stamped = all(
                    _json.loads(ln).get("project_id") == pid_a for ln in lines
                )
                checker.expect(stamped and bool(lines), "A 远端事件应全部带 project_id=A",
                               actual={"count": len(lines)})
            else:
                checker.expect(False, "A 远端应有 events.jsonl", actual=None)
        _ = events_of_type  # 保留公共夹具引用面
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
