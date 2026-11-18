"""case-state-push：AC-07 写后 commit/push（must，目标形态，起草红/实现绿）。

探针：
  1. 注册 A → git ls-remote A 远端：main 存在（骨架首笔 push 已证明注册即 push）；
  2. 在 A 上下文经平台建任务 → ls-remote main 前进；克隆远端核对该提交内容含新任务目录
     且 events.jsonl 含 task.initialized——账本事件随 push 落远端；
  3. 再做一次写（编排 claim + sigt 直回流 submit）→ 远端再前进且事件 task.submitted 落远端；
  4. push 失败场景：把 A 的远端目录移走（origin 不可写）→ 平台写动词整体失败（ok:false）；
     移回后断言：远端 HEAD 不变（失败未推任何东西）、任务列表无该次失败尝试的任务、
     远端 events.jsonl 无对应孤儿事件（服务端本地无半态提交、无半态事件）；
  5. 远端恢复后写动词立即恢复正常，远端再次前进。
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_claim, api_init_task, api_register, api_submit_sigt,
    api_task_list, Checker, clone_remote, git, login, require_pid, unique,
)


def remote_head(bare):
    out = subprocess.run(
        ["git", "-C", str(bare), "ls-remote", str(bare), "refs/heads/main"],
        capture_output=True, text=True).stdout.split()
    return out[0] if out else None


def remote_events(bare):
    """直接克隆远端（本地路径，不经平台）读 events.jsonl 字节。"""
    with tempfile.TemporaryDirectory(prefix="aidev-t17-push-probe-") as tmp:
        work = Path(tmp) / "probe"
        subprocess.run(["git", "clone", str(bare), str(work)],
                       capture_output=True, text=True, check=True)
        path = work / "events" / "events.jsonl"
        return path.read_bytes() if path.is_file() else b""


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("push-state.git")
        code = repos.make_bare("push-code.git")
        status, payload = api_register(bearer, unique("t17-push"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "写后 push"):
            return checker.emit()
        head0 = remote_head(state)
        checker.expect(bool(head0), "注册后远端 main 应存在（骨架 push）", actual=head0)

        # 1) init-task 写后远端前进
        status, payload = api_init_task(bearer, unique("t17-push-task"), repo=pid)
        task_id = (payload.get("result") or {}).get("task_id")
        checker.expect(status == 200 and bool(task_id), "建任务应成功", actual=payload)
        head1 = remote_head(state)
        checker.expect(bool(head1) and head1 != head0, "建任务后远端 main 应前进",
                       actual={"before": head0, "after": head1})

        with tempfile.TemporaryDirectory(prefix="aidev-t17-push-") as tmp:
            work = clone_remote(state, "probe", tmp)
            names = git(work, "show", "--pretty=", "--name-only", "HEAD").stdout.split()
            checker.expect(any(name.startswith(f"tasks/{task_id}/") for name in names),
                           "远端 HEAD 提交应含新任务目录", actual=names)
            events_lines = [
                ln for ln in (work / "events" / "events.jsonl").read_text(encoding="utf-8").splitlines()
                if ln.strip()
            ] if (work / "events" / "events.jsonl").is_file() else []
            types = [json.loads(ln).get("event_type") for ln in events_lines]
            checker.expect("task.initialized" in types, "远端事件应含 task.initialized", actual=types)
            checker.expect(all(json.loads(ln).get("project_id") == pid for ln in events_lines),
                           "远端事件应带 project_id 戳", actual=events_lines[-3:])

        # 2) claim + submit 写后远端再前进
        status, payload = api_claim(bearer, task_id)
        sigt = (payload.get("result") or {}).get("handoff_token")
        checker.expect(bool(sigt), "编排 claim 应签发 sigt", actual=payload)
        status, payload = api_submit_sigt(sigt, task_id)
        checker.expect(status == 200 and payload.get("ok") is True, "sigt 直回流 submit 应成功",
                       actual=payload)
        head2 = remote_head(state)
        checker.expect(bool(head2) and head2 != head1, "submit 后远端 main 应再前进",
                       actual={"before": head1, "after": head2})

        # 3) push 失败场景：远端移走 → 写动词整体失败、无半态
        failed_title = unique("t17-push-fail")
        events_before = remote_events(state)
        away = Path(str(state) + ".away")
        shutil.move(str(state), str(away))
        try:
            status, payload = api_init_task(bearer, failed_title, repo=pid)
            checker.expect(status >= 400 and payload.get("ok") is False,
                           "远端不可写时写动词应整体失败（ok:false 非 2xx）",
                           actual={"status": status, "payload": payload})
        finally:
            shutil.move(str(away), str(state))
        checker.expect(remote_head(state) == head2, "push 失败应零副作用（远端 HEAD 不变）",
                       actual={"before": head2, "after": remote_head(state)})
        status, payload = api_task_list(bearer, repo=pid)
        titles = [t.get("title") for t in (payload.get("result") or {}).get("tasks") or []]
        checker.expect(failed_title not in titles,
                       "失败尝试的任务不得出现在任务列表（服务端本地无半态提交）", actual=titles)
        checker.expect(remote_events(state) == events_before,
                       "远端 events.jsonl 应无孤儿事件（无半态事件）", actual=None)

        # 4) 远端恢复后写动词立即恢复
        status, payload = api_init_task(bearer, unique("t17-push-ok"), repo=pid)
        checker.expect(status == 200 and payload.get("ok") is True,
                       "远端恢复后写动词应恢复", actual={"status": status, "payload": payload})
        head3 = remote_head(state)
        checker.expect(bool(head3) and head3 != head2, "恢复后写动词应使远端再前进",
                       actual={"before": head2, "after": head3})
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
