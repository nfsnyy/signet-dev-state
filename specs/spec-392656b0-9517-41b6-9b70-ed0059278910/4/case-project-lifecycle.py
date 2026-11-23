"""case-project-lifecycle：AC-03 项目生命周期面（must，目标形态，起草红/实现绿）。

探针（单项目主线）：
  1. 列表含内置项目与新建项目、带 status/builtin；详情返回同一 project；
  2. 账本夹具：在 A 建任务 T；configure 改名 → 200 且列表/详情回显；
  3. 仓库地址不可变（首版不支持改绑）：configure 携 state_repo / code_repo 一律
     400 project.repo_immutable 且零副作用——注册地址不变、账本原地保留（读面仍含 T、
     远端 events 仍含 task.initialized）、远端 HEAD 不前进、不落事件；
  4. disable → 该项目读（GET /api/tasks）与写（POST /api/tasks）一律 409 project.disabled，
     且停用窗口远端 HEAD 不前进（零副作用）；enable 恢复读写；
  5. 无物理删除：DELETE /api/projects/{id} → 405 或 404，且项目仍在列表；
  6. 不代建远端仓：注册前后代码仓远端 ref 集合完全一致（零写）。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_init_task, api_project_configure, api_project_detail,
    api_project_disable, api_project_enable, api_project_list, api_register,
    api_task_list, Checker, clone_remote, login, request, require_pid,
    unique,
)


def refs_of(bare):
    out = subprocess.run(["git", "-C", str(bare), "for-each-ref", "--format=%(refname)"],
                         capture_output=True, text=True).stdout
    return sorted(out.split())


def remote_head(bare):
    out = subprocess.run(
        ["git", "-C", str(bare), "ls-remote", str(bare), "refs/heads/main"],
        capture_output=True, text=True).stdout.split()
    return out[0] if out else None


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state1 = repos.make_bare("lc-state1.git")
        code1 = repos.make_bare("lc-code1.git")
        status, payload = api_register(bearer, unique("t17-lc"), BareRepos.url(state1), BareRepos.url(code1))
        project = (payload.get("result") or {}).get("project") or {}
        pid = project.get("project_id")
        checker.expect(bool(pid), "注册应返回 project_id", actual=payload)
        if not require_pid(checker, pid, "生命周期"):
            return checker.emit()

        # 账本夹具：地址不可变校验前建任务 T（后续断言账本原地保留）
        status, payload = api_init_task(bearer, unique("t17-lc-ledger"), repo=pid)
        task_ledger = (payload.get("result") or {}).get("task_id")
        checker.expect(bool(task_ledger), "建任务应成功（账本夹具）", actual=payload)

        # 1) 列表与详情
        status, payload = api_project_list(bearer)
        projects = (payload.get("result") or {}).get("projects") or []
        checker.expect(status == 200 and any(p.get("project_id") == pid for p in projects),
                       "列表应含新建项目", actual=payload)
        checker.expect(all("status" in p and "builtin" in p for p in projects),
                       "列表每项应带 status/builtin", actual=projects)
        checker.expect(any(p.get("builtin") is True for p in projects),
                       "列表应含内置项目", actual=projects)
        status, payload = api_project_detail(bearer, pid)
        checker.expect(status == 200 and (payload.get("result") or {}).get("project", {}).get("project_id") == pid,
                       "详情应返回同一 project", actual=payload)

        # 2) configure 改名
        new_name = unique("t17-lc-renamed")
        status, payload = api_project_configure(bearer, pid, name=new_name)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "configure 改名应 200", actual=payload)
        status, payload = api_project_detail(bearer, pid)
        checker.expect((payload.get("result") or {}).get("project", {}).get("name") == new_name,
                       "详情应回显新名", actual=payload)

        # 3) 仓库地址不可变：configure 携 state_repo/code_repo → 400 project.repo_immutable 零副作用
        state2 = repos.make_bare("lc-state2.git")
        head_before_immutable = remote_head(state1)
        status, payload = api_project_configure(bearer, pid, state_repo=BareRepos.url(state2))
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == "project.repo_immutable",
                       "configure 改 state_repo 应 400 project.repo_immutable",
                       actual={"status": status, "payload": payload})
        status, payload = api_project_configure(bearer, pid, code_repo=BareRepos.url(state2))
        checker.expect(status == 400 and (payload.get("error") or {}).get("code") == "project.repo_immutable",
                       "configure 改 code_repo 应 400 project.repo_immutable",
                       actual={"status": status, "payload": payload})
        status, payload = api_project_detail(bearer, pid)
        project_now = (payload.get("result") or {}).get("project") or {}
        checker.expect(project_now.get("state_repo") == BareRepos.url(state1)
                       and project_now.get("code_repo") == BareRepos.url(code1),
                       "详情应回显注册地址（拒绝改绑后地址不变）",
                       actual={"state_repo": project_now.get("state_repo"), "code_repo": project_now.get("code_repo")})
        status, payload = api_task_list(bearer, repo=pid)
        tasks = [t.get("task_id") for t in (payload.get("result") or {}).get("tasks") or []]
        checker.expect(task_ledger in tasks,
                       "账本应原地保留（读面仍含既有任务）", actual=tasks)
        checker.expect(remote_head(state1) == head_before_immutable,
                       "拒绝改绑后远端 HEAD 不得前进（零副作用）",
                       actual={"before": head_before_immutable, "after": remote_head(state1)})
        with tempfile.TemporaryDirectory(prefix="aidev-t17-lc-") as tmp:
            work = clone_remote(state1, "probe", tmp)
            events_path = work / "events" / "events.jsonl"
            if events_path.is_file():
                events = [json.loads(ln) for ln in events_path.read_text(encoding="utf-8").splitlines()
                          if ln.strip()]
                checker.expect(not any(e.get("event_type") == "project.configured" for e in events),
                               "拒绝改绑不得落 project.configured 事件",
                               actual=[(e.get("event_type")) for e in events])
                initialized = [e for e in events
                               if e.get("event_type") == "task.initialized"
                               and e.get("task_id") == task_ledger]
                checker.expect(bool(initialized),
                               "账本事件应原地保留（既有 task.initialized 仍在）",
                               actual=[(e.get("event_type"), e.get("task_id")) for e in events])

        # 4) 停用 → 读/写 409 + 停用窗口远端不前进；启用恢复读写
        head_before_disable = remote_head(state1)
        status, payload = api_project_disable(bearer, pid)
        checker.expect(status == 200 and payload.get("ok") is True, "停用应 200", actual=payload)
        status, payload = api_task_list(bearer, repo=pid)
        checker.expect(status == 409 and (payload.get("error") or {}).get("code") == "project.disabled",
                       "停用期读应 409 project.disabled", actual={"status": status, "payload": payload})
        status, payload = api_init_task(bearer, unique("t17-lc-disabled"), repo=pid)
        checker.expect(status == 409 and (payload.get("error") or {}).get("code") == "project.disabled",
                       "停用期写应 409 project.disabled", actual={"status": status, "payload": payload})
        checker.expect(remote_head(state1) == head_before_disable,
                       "停用窗口远端 HEAD 不得前进（零副作用）",
                       actual={"before": head_before_disable, "after": remote_head(state1)})
        status, payload = api_project_enable(bearer, pid)
        checker.expect(status == 200 and payload.get("ok") is True, "启用应 200", actual=payload)
        status, payload = api_task_list(bearer, repo=pid)
        checker.expect(status == 200, "启用后读应恢复 200", actual={"status": status})
        status, payload = api_init_task(bearer, unique("t17-lc-after"), repo=pid)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "启用后写应恢复", actual={"status": status, "payload": payload})

        # 5) 无物理删除
        status, payload = request("DELETE", f"/api/projects/{pid}", bearer=bearer)
        checker.expect(status in (405, 404),
                       "DELETE 项目应 405 或 404（无删除动词）", actual=status)
        status, payload = api_project_list(bearer)
        checker.expect(any(p.get("project_id") == pid for p in (payload.get("result") or {}).get("projects") or []),
                       "项目仍应在列表（无物理删除）", actual=payload)

        # 6) 不代建远端：code1 远端全程零 ref
        checker.expect(refs_of(code1) == [], "代码仓远端应零写", actual=refs_of(code1))
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
