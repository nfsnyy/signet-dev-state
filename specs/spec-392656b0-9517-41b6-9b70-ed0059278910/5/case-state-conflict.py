"""case-state-conflict：AC-08 同步冲突处理（must，目标形态，起草红/实现绿）。

探针：
  1. behind 整合：注册 A（骨架 push=head0）→ 外部直推一笔（head1，服务端未察觉）→
     平台读面先 fetch 整合 → 平台写动词（建任务）成功 → 远端 head2 以 head1 为祖先
     （外部提交不丢，git merge-base --is-ancestor head1 head2）；
  2. diverged 拒绝：把远端 main 强制 reset 回 head0 再直推一笔分叉提交（head_div，
     与服务端本地 head2 分叉）→ 平台写动词 → 拒绝 sync.diverged_remote（T16 钉名）；
     零副作用以目标项目为证（不得以绑定仓事件计数为证）：拒绝前后该项目
     远端 HEAD 不变、远端 events.jsonl 字节不变、服务端读面任务列表不变；
  3. 恢复：远端修正为服务端可整合形态（reset 回服务端 head2 并直推）→ 平台写动词恢复成功。
"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import (  # noqa: E402
    BareRepos, api_init_task, api_project_list, api_register, api_task_list,
    Checker, clone_remote, git, login, require_pid, unique,
)


def remote_head(bare):
    out = subprocess.run(
        ["git", "-C", str(bare), "ls-remote", str(bare), "refs/heads/main"],
        capture_output=True, text=True).stdout.split()
    return out[0] if out else None


def remote_events_bytes(bare):
    """直接克隆项目远端读 events.jsonl 字节（不经平台、不经绑定仓）。"""
    with tempfile.TemporaryDirectory(prefix="aidev-t17-conf-probe-") as tmp:
        work = Path(tmp) / "probe"
        subprocess.run(["git", "clone", "--quiet", str(bare), str(work)],
                       capture_output=True, text=True, check=True)
        path = work / "events" / "events.jsonl"
        return path.read_bytes() if path.is_file() else b""


def is_ancestor(repo, anc, desc):
    result = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", anc, desc],
                            capture_output=True)
    return result.returncode == 0


def external_commit(work, message):
    external = work / "external"
    external.mkdir(exist_ok=True)
    marker = external / f"{unique('ext')}.txt"
    marker.write_text(message + "\n", encoding="utf-8")
    git(work, "add", "-A")
    git(work, "commit", "-m", message)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    bearer = login()
    repos = BareRepos()
    try:
        state = repos.make_bare("conf-state.git")
        code = repos.make_bare("conf-code.git")
        status, payload = api_register(bearer, unique("t17-conf"), BareRepos.url(state), BareRepos.url(code))
        pid = (payload.get("result") or {}).get("project", {}).get("project_id")
        checker.expect(bool(pid), "注册应成功", actual=payload)
        if not require_pid(checker, pid, "冲突处理"):
            return checker.emit()
        head0 = remote_head(state)

        with tempfile.TemporaryDirectory(prefix="aidev-t17-conf-") as tmp:
            work = clone_remote(state, "ext", tmp)

            # 1) behind：外部领先一笔 → 平台写成功且不丢外部提交
            external_commit(work, "external ahead commit")
            git(work, "push", "origin", "main")
            head1 = remote_head(state)
            checker.expect(bool(head1) and head1 != head0, "外部 push 应使远端前进",
                           actual={"before": head0, "after": head1})
            status, payload = api_init_task(bearer, unique("t17-conf-task"), repo=pid)
            checker.expect(status == 200 and payload.get("ok") is True,
                           "behind 整合后平台写动词应成功", actual=payload)
            head2 = remote_head(state)
            checker.expect(bool(head2) and head2 != head1, "平台写后远端应再前进",
                           actual={"before": head1, "after": head2})
            if head1 and head2:
                git(work, "fetch", "origin", "main")
                checker.expect(is_ancestor(work, head1, head2),
                               "外部提交应为新 HEAD 祖先（不丢外部提交）",
                               actual={"external": head1, "head": head2})

            # 2) diverged：远端强制回退再分叉直推 → 平台写动词拒绝，零副作用以目标项目为证
            git(work, "reset", "--hard", head0)
            external_commit(work, "diverged commit")
            git(work, "push", "--force", "origin", "main")
            head_div = remote_head(state)
            checker.expect(bool(head_div), "分叉直推后远端应有 HEAD", actual=head_div)

            status, payload = api_task_list(bearer, repo=pid)
            tasks_before = [t.get("task_id") for t in (payload.get("result") or {}).get("tasks") or []]
            events_before = remote_events_bytes(state)
            checker.expect(bool(events_before), "目标项目远端应有 events.jsonl（证基线非空）",
                            actual=None)

            status, payload = api_init_task(bearer, unique("t17-conf-div"), repo=pid)
            checker.expect(
                bool(status >= 400) and (payload.get("error") or {}).get("code") == "sync.diverged_remote",
                "diverged 写动词应拒 sync.diverged_remote（T16 钉名）",
                actual={"status": status, "payload": payload})
            checker.expect(remote_head(state) == head_div,
                           "拒绝应零副作用：目标项目远端 HEAD 不变",
                           actual={"before": head_div, "after": remote_head(state)})
            checker.expect(remote_events_bytes(state) == events_before,
                           "拒绝应零副作用：目标项目远端 events.jsonl 字节不变", actual=None)
            status, payload = api_task_list(bearer, repo=pid)
            tasks_after = [t.get("task_id") for t in (payload.get("result") or {}).get("tasks") or []]
            checker.expect(tasks_after == tasks_before,
                           "拒绝应零副作用：服务端读面任务列表不变",
                           actual={"before": tasks_before, "after": tasks_after})

        # 3) 恢复：把远端修回服务端形态（behind 形态），写动词应成功。
        with tempfile.TemporaryDirectory(prefix="aidev-t17-conf2-") as tmp:
            work2 = clone_remote(state, "fix", tmp)
            git(work2, "reset", "--hard", head2 if head2 else "origin/main")
            git(work2, "push", "--force", "origin", "main")
            status, payload = api_init_task(bearer, unique("t17-conf-fix"), repo=pid)
            checker.expect(status == 200 and payload.get("ok") is True,
                           "远端恢复后平台写动词应恢复", actual={"status": status, "payload": payload})

        # 注册表不受影响
        status, payload = api_project_list(bearer)
        still = [p for p in (payload.get("result") or {}).get("projects") or [] if p.get("project_id") == pid]
        checker.expect(bool(still), "冲突往返后项目应仍在注册表", actual=payload)
    finally:
        repos.cleanup()
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
