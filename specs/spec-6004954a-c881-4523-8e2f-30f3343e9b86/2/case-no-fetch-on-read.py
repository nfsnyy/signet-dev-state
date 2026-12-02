"""AC-08（#81，v2 新增）：注册表克隆读路径零网络——远端对齐降为必要时动作。

债务（owner 走查实证并裁定方向）：fetch_integrate 在读/写两路径的每个请求前
无条件 `git fetch origin`（context.py 注册表路由 + clones.py）——活动项目
state_repo 为 GitHub 远端时每次页面点击 = 一次走企业代理的 HTTPS fetch
（实测单次 45-52s/偶尔挂死）；owner 裁定口径：拉本地 clone 干活，只有必要时
才和远端对齐。

探针（in-proc TestClient；未绑定应用 + 案级私有 HOME；GitFetchRecorder 进程内
包装 clones.run_git 计数 fetch 调用——零网络断言为硬锚，不靠时延抖动）：
R1（目标红）：读端点零 git fetch——省略 repo GET /api/tasks、显式 repo 看板、
   项目详情三连读窗口内 fetch 调用数=0〔基线红=每请求 fetch_integrate〕。
R2（目标红+守护）：origin 断连（指向不存在本地路径，快速失败无网络等待）下
   读端点仍 200 服务本地现状（滞后容忍），且读窗口零 fetch、单次读 <10s。
R3（守护，写前对齐强一致不回退）：origin 断连下省略 repo POST /api/tasks →
   4xx git.fetch_failed 拒写零半态（任务目录数不变）。
R4（目标红）：显式"同步项目"动作——远端推新提交后 POST /api/projects/{pid}/sync
   → 200 且窗口内 fetch 调用 ≥1、本地克隆整合到新提交〔基线红=404 端点缺席〕。
R5（目标红）：上次同步时间可见——GET /api/projects/{pid} 记录含非空
   last_sync_at；GET /projects/{pid} 页面 HTML 含「上次同步」〔基线红=均缺席〕。
R6（守护）：同步后写恢复——省略 repo 建任务 200 落注册表克隆。
R7（目标红）：失效面说明锚——README.md 含「同步项目」、README.en.md 含
   "Sync project"、operator SKILL.md 含「同步项目」〔基线红=缺席〕。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    GitFetchRecorder, OPERATOR_PASSWORD, OPERATOR_USER, bearer, break_origin,
    commit_to_bare, fixture_fail, load_aidev, login_token, make_account,
    page_get, read_platform_text, register_project, rehome_private_home,
    report, restore_origin, switch_active,
)

CASE = "case-no-fetch-on-read"


def _make_unbound_app():
    import os
    from aidev.web.app import create_app
    saved = os.environ.pop("SIGNET_STATE_REPO", None)
    try:
        return create_app()
    finally:
        if saved is not None:
            os.environ["SIGNET_STATE_REPO"] = saved


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t33-nofetch-home-")
    root = Path(tempfile.mkdtemp(prefix="t33-nofetch-"))
    try:
        aidev = load_aidev()
        from aidev import projects as project_store
        from starlette.testclient import TestClient
        client = TestClient(_make_unbound_app())
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, CASE)

    try:
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, CASE)
        headers = bearer(token)
        pid = register_project(client, headers, root, "t33-sync")
        switch = switch_active(client, token, pid)
        if switch.status_code not in (302, 303):
            return fixture_fail(f"夹具活动项目切换失败：{switch.status_code}", started, CASE)
        clone = project_store.clone_dir(pid)

        # R1：读端点零 git fetch（目标红）。
        with GitFetchRecorder() as recorder:
            mark = recorder.mark()
            reads = [
                client.get("/api/tasks", headers=headers),
                client.get("/api/tasks", params={"repo": pid}, headers=headers),
                client.get(f"/api/projects/{pid}", headers=headers),
            ]
            read_fetches = recorder.fetches(mark)
        for index, response in enumerate(reads):
            if not bool(response.status_code == 200):
                failures.append(f"R1 读探针 {index} 未 200：{response.status_code} {response.text[:120]}")
        if not bool(read_fetches == []):
            failures.append(
                f"R1 读路径零网络未达：三连读窗口内 fetch 调用 {len(read_fetches)} 次"
                f"（#81 债务本体=每请求 fetch_integrate）")

        # R2：origin 断连下读仍服务本地现状（目标红=零 fetch 断言；200 为滞后容忍守护）。
        original_origin = break_origin(clone)
        with GitFetchRecorder() as recorder:
            mark = recorder.mark()
            tick = time.monotonic()
            response = client.get("/api/tasks", headers=headers)
            elapsed = time.monotonic() - tick
            down_fetches = recorder.fetches(mark)
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(
                f"R2 origin 断连读未服务本地现状：期望 200，实际 {response.status_code} "
                f"{response.text[:120]}")
        if not bool(down_fetches == [] and elapsed < 10):
            failures.append(
                f"R2 断连读零网络未达：fetch 调用 {len(down_fetches)} 次、单次读 "
                f"{elapsed:.1f}s（期望零 fetch 且 <10s）")

        # R3：写前对齐强一致不回退（守护）——断连下写拒 git.fetch_failed 零半态。
        tasks_before = len(list((clone / "tasks").glob("*/task.md"))) if (clone / "tasks").is_dir() else 0
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-nofetch-write", "requirement": "iteration-3-platform"})
        code = None
        try:
            code = (response.json().get("error") or {}).get("code")
        except ValueError:
            pass
        tasks_after = len(list((clone / "tasks").glob("*/task.md"))) if (clone / "tasks").is_dir() else 0
        if not bool(response.status_code in (400, 409, 422) and code == "git.fetch_failed"
                    and tasks_after == tasks_before):
            failures.append(
                f"R3 写前对齐强一致回退：期望 4xx git.fetch_failed 且零半态，实际 "
                f"{response.status_code} code={code} 任务数 {tasks_before}→{tasks_after}")

        # R4：显式"同步项目"动作（目标红）——远端新提交经同步整合到本地克隆。
        restore_origin(clone, original_origin)
        new_sha = commit_to_bare(original_origin, root, "t33-sync")
        with GitFetchRecorder() as recorder:
            mark = recorder.mark()
            response = client.post(f"/api/projects/{pid}/sync", headers=headers)
            sync_fetches = recorder.fetches(mark)
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(
                f"R4 显式同步动作未达：期望 200，实际 {response.status_code} "
                f"{response.text[:160]}〔基线=404 端点缺席〕")
        else:
            if not bool(sync_fetches):
                failures.append("R4 显式同步未触发 fetch（对齐通道形同虚设）")
            import subprocess
            local_head = subprocess.run(
                ["git", "-C", str(clone), "rev-parse", "HEAD"],
                capture_output=True, text=True, check=False).stdout.strip()
            if not bool(local_head == new_sha):
                failures.append(
                    f"R4 同步未整合远端新提交：本地 HEAD={local_head[:12]} 期望 {new_sha[:12]}")

        # R5：上次同步时间可见（目标红）。
        response = client.get(f"/api/projects/{pid}", headers=headers)
        last_sync = None
        try:
            last_sync = (response.json().get("result") or {}).get("project", {}).get("last_sync_at")
        except ValueError:
            pass
        if not bool(last_sync):
            failures.append("R5 API 上次同步时间缺席：GET /api/projects/{pid} 无 last_sync_at 非空值")
        page = page_get(client, token, f"/projects/{pid}")
        if not bool(page.status_code == 200 and "上次同步" in page.text):
            failures.append(
                f"R5 页面上次同步时间缺席：/projects/{pid} HTML 不含「上次同步」"
                f"（status={page.status_code}）")

        # R6：同步后写恢复（守护）。
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-synced-write", "requirement": "iteration-3-platform"})
        task_id = None
        if bool(response.status_code == 200 and response.json().get("ok") is True):
            task_id = (response.json().get("result") or {}).get("task_id")
        if not bool(task_id and (clone / "tasks" / task_id / "task.md").is_file()):
            failures.append(
                f"R6 同步后写未恢复：期望 200 落注册表克隆，实际 {response.status_code} "
                f"{response.text[:120]}")

        # R7：失效面说明锚（目标红）——同步项目说明面。
        readme = read_platform_text("README.md")
        readme_en = read_platform_text("README.en.md")
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        for token_text, label in (("同步项目", "README.md"), ("Sync project", "README.en.md"),
                                  ("同步项目", "operator SKILL.md")):
            haystack = {"README.md": readme, "README.en.md": readme_en,
                        "operator SKILL.md": operator_skill}[label]
            if not bool(token_text in haystack):
                failures.append(f"R7 失效面锚缺席：{label} 不含 {token_text!r}（同步项目说明面）")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具执行异常：{error!r}", started, CASE)

    return report(not failures, failures, started, case=CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
