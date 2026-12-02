"""AC-01（#80，头号）：多项目宿主启动不再以绑定默认状态仓为前置——注册表路由
与绑定解耦，--repo 降级为可选便利项（老部署兼容）。

债务（owner 三连质问实证）：resolve_repo 注册表克隆路由整段位于
`if configured_repo:` 分支内——未绑 --repo 的服务退化为旧单机语义（省略 repo
一律 git.not_repository；显式 repo 当文件系统路径直用），纯多项目宿主被迫指定
一个无天然默认资格的仓当"默认项目"才能激活注册表。

探针（in-proc TestClient；未绑定应用=create_app() 且进程内 SIGNET_STATE_REPO
暂时摘除；案级私有 HOME 承载注册表 projects.json 与 clones/，随案即弃）：
P1（目标红）：未绑定 + 用户会话（无活动项目）+ 省略 repo GET /api/tasks →
   引导性错误 repo.no_active_project（消息含 /projects 指引），不得再是
   git.not_repository〔基线红=git.not_repository〕。
P2（旅程步）：未绑定 + POST /api/projects 注册项目 → 200（注册不依赖绑定）。
P3（目标红）：页面路由 POST /projects/{pid}/switch 切换活动项目（cookie 会话）
   → 省略 repo GET /api/tasks → 200 走注册表克隆〔基线红=git.not_repository〕。
P4（目标红）：省略 repo POST /api/tasks 建任务 → 任务落注册表项目克隆
   （clones/<pid>/tasks/<tid>/task.md 在场）〔基线红=git.not_repository〕。
P5（目标红）：显式 repo=<project_id> 于未绑定宿主 → 200 注册表路由
   〔基线红=逻辑 id 被当文件系统路径，git.not_repository〕。
P6（守护，基线即绿）：未绑定 + 显式路径形态 repo → 老部署单机语义直用
   （POST /api/tasks 200，任务落该本地仓）——快速层 34 案同依赖此语义。
P7（守护，基线即绿）：绑定宿主零回退——省略 repo 无活动项目 → 落默认项目
   指针（绑定存储）200；显式路径形态 → 400 repo.invalid_identifier（T17 语义
   不动）。〔v2 改写（note-84）：旧文案「落绑定存储（内置项目=绑定存储）」→
   「落默认项目指针（绑定存储）」——#84 内置概念退役后绑定语义为无类型
   "默认项目指针"（裁决项-2/-5 推荐形态），守护断言不变〕
"""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, bearer, fixture_fail, load_aidev,
    login_token, make_account, make_bound_repo, make_legacy_repo,
    register_project, rehome_private_home, report, switch_active,
)

REQUIREMENT_ID = "iteration-3-platform"


def _make_unbound_app():
    """未绑定应用：create_app() 且进程内 SIGNET_STATE_REPO 暂时摘除（字面环境
    变量不得绑架本案的未绑定语义，tests/helpers.py start_service 同手法）。"""
    from aidev.web.app import create_app
    saved = os.environ.pop("SIGNET_STATE_REPO", None)
    try:
        return create_app()
    finally:
        if saved is not None:
            os.environ["SIGNET_STATE_REPO"] = saved


def main():
    started = time.monotonic()
    case = "case-registry-routing-decoupled"
    failures = []
    rehome_private_home("t33-registry-home-")
    root = Path(tempfile.mkdtemp(prefix="t33-registry-"))
    try:
        aidev = load_aidev()
        from aidev import projects as project_store
        from starlette.testclient import TestClient
        app = _make_unbound_app()
        client = TestClient(app)
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, case)

    try:
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, case)
        headers = bearer(token)

        # P1：未绑定 + 无活动项目 + 省略 repo → 引导性错误（目标红）。
        response = client.get("/api/tasks", headers=headers)
        document = response.json() if response.headers.get("content-type", "").startswith("application/json") else {}
        code = ((document.get("error") or {}).get("code"))
        message = ((document.get("error") or {}).get("message")) or ""
        if not bool(response.status_code == 400 and code == "repo.no_active_project"
                    and "/projects" in message and code != "git.not_repository"):
            failures.append(
                f"P1 引导性错误未达：期望 400 repo.no_active_project（消息含 /projects），"
                f"实际 {response.status_code} code={code} message={message[:120]}")

        # P2：未绑定注册项目（旅程步，注册不依赖绑定）。
        try:
            pid = register_project(client, headers, root, "t33-journey")
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"夹具项目注册失败（旅程步 P2 未达）：{error!r}", started, case)

        # P3：切换活动项目 → 省略 repo 走注册表克隆（目标红）。
        switch = switch_active(client, token, pid)
        if not bool(switch.status_code in (302, 303)):
            return fixture_fail(f"夹具活动项目切换失败：{switch.status_code}", started, case)
        response = client.get("/api/tasks", headers=headers)
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(
                f"P3 省略 repo 未走注册表：期望 200，实际 {response.status_code} "
                f"{response.text[:160]}")

        # P4：省略 repo 建任务 → 落注册表项目克隆（目标红）。
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-journey-task", "requirement": REQUIREMENT_ID})
        task_id = None
        if bool(response.status_code == 200 and response.json().get("ok") is True):
            task_id = (response.json().get("result") or {}).get("task_id")
        if not task_id:
            failures.append(
                f"P4 省略 repo 建任务未达：期望 200+task_id，实际 {response.status_code} "
                f"{response.text[:160]}")
        else:
            clone_task = project_store.clone_dir(pid) / "tasks" / task_id / "task.md"
            if not bool(clone_task.is_file()):
                failures.append(f"P4 任务未落注册表项目克隆：{clone_task} 不在场")

        # P5：显式 repo=<project_id> 于未绑定宿主 → 注册表路由（目标红）。
        # 加强：P4 已建任务时，看板必须含该任务（基线把逻辑 id 当文件系统路径，
        # 读出个不存在目录的空看板也回 200——仅断言 200 不足证路由）。
        response = client.get("/api/tasks", params={"repo": pid}, headers=headers)
        board_ok = bool(response.status_code == 200 and response.json().get("ok") is True)
        if not board_ok:
            failures.append(
                f"P5 显式逻辑 id 未走注册表：期望 200，实际 {response.status_code} "
                f"{response.text[:160]}")
        elif task_id is not None:
            board_text = json.dumps(response.json().get("result") or {}, ensure_ascii=False)
            if not bool(task_id in board_text):
                failures.append(
                    f"P5 显式逻辑 id 路由未达：看板不含 P4 任务 {task_id}（逻辑 id 被当"
                    f"文件系统路径读出空看板的基线形态）")

        # P6：未绑定 + 显式路径形态 repo → 老部署单机语义直用（守护）。
        legacy = make_legacy_repo(root)
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-legacy-task",
                                     "requirement": REQUIREMENT_ID, "repo": str(legacy)})
        legacy_task = None
        if bool(response.status_code == 200 and response.json().get("ok") is True):
            legacy_task = (response.json().get("result") or {}).get("task_id")
        if not legacy_task:
            failures.append(
                f"P6 老部署兼容失守：未绑定+路径形态建任务期望 200，实际 "
                f"{response.status_code} {response.text[:160]}")
        elif not bool((legacy / "tasks" / legacy_task / "task.md").is_file()):
            failures.append(f"P6 任务未落老部署本地仓：{legacy / 'tasks' / legacy_task}")

        # P7：绑定宿主零回退（守护）——v2 口径：省略 repo 无活动项目落默认项目
        # 指针（绑定存储，#84 后无类型语义，裁决项-2/-5 推荐形态）；断言同 v1。
        bound = make_bound_repo(root)
        from aidev.web.app import create_app
        bound_client = TestClient(create_app(str(bound)))
        bound_token = login_token(bound_client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not bound_token:
            return fixture_fail("夹具绑定宿主登录失败（环境异常）", started, case)
        response = bound_client.get("/api/tasks", headers=bearer(bound_token))
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(
                f"P7a 绑定宿主省略 repo 回退：期望 200 落绑定存储，实际 "
                f"{response.status_code} {response.text[:160]}")
        response = bound_client.get("/api/tasks", params={"repo": str(bound)},
                                    headers=bearer(bound_token))
        code = None
        try:
            code = (response.json().get("error") or {}).get("code")
        except ValueError:
            pass
        if not bool(response.status_code == 400 and code == "repo.invalid_identifier"):
            failures.append(
                f"P7b 绑定宿主路径形态拒绝回退：期望 400 repo.invalid_identifier，实际 "
                f"{response.status_code} code={code}")
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具执行异常：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
