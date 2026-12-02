"""AC-09（#82+#83，v2 新增）：活动项目生命周期完备性——清除通道、切换可用性
全恢复、项目作用域页面文案跟随活动项目。

债务（owner dogfooding 实证）：①活动项目切到远端项目后切不回（#81 每请求
fetch 放大 + 平台无"清除活动项目"通道，切走即被粘住）；②概况页 <h1> 写死
"signet 平台概况"（pages.py render_overview），数据面已跟随活动项目、唯标题
残留单项目时代文案。owner 原话锚：「它当初走的是特殊通道不是作为一个 project
加到 platform 里面的」。

探针（in-proc TestClient；未绑定应用 + 案级私有 HOME；两注册项目 A/B）：
L1（旅程步）：切换 A → 省略 repo 建任务落 clones/A。
L2（目标红）：B 的 origin 断连下切换 B + 省略 repo 读——200 服务本地且读窗口
   零 fetch（切换可用性随 #81 读零网络恢复）〔基线红=读触发 fetch〕。
L3（旅程步）：恢复 B origin 建任务落 clones/B；看板项目隔离（B 板不含 A 任务）；
   切回 A 读 200 含 A 任务。
L4（目标红）：清除活动项目通道——POST /projects/clear（cookie 会话）→ 302/303；
   清除后省略 repo GET /api/tasks → 400 repo.no_active_project（回退引导语义）
   〔基线红=404 通道缺席〕。
L5（守护）：清除后再切换 A 仍可用（200）。
L6（目标红）：项目作用域文案跟随——切 A 后 GET / 概况页 <h1> 含 A 项目名；
   切 B 后 <h1> 含 B 项目名〔基线红=写死 "signet 平台概况"〕。
L7（守护）：平台级页面品牌保留——匿名 GET /guide 与 /login 仍含 signet 品牌。
L8（目标红）：失效面说明锚——/guide HTML 含「清除活动项目」、README.md 含
   「清除活动项目」、README.en.md 含 "Clear active project"、operator/agent
   SKILL.md 含「清除活动项目」〔基线红=缺席〕。
"""
import json
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    GitFetchRecorder, OPERATOR_PASSWORD, OPERATOR_USER, bearer, break_origin,
    clear_active, fixture_fail, load_aidev, login_token, make_account,
    page_get, page_post, read_platform_text, register_project,
    rehome_private_home, report, restore_origin, switch_active,
)

CASE = "case-active-project-lifecycle"
REQUIREMENT_ID = "iteration-3-platform"


def _make_unbound_app():
    import os
    from aidev.web.app import create_app
    saved = os.environ.pop("SIGNET_STATE_REPO", None)
    try:
        return create_app()
    finally:
        if saved is not None:
            os.environ["SIGNET_STATE_REPO"] = saved


def _h1(html_text):
    match = re.search(r"<h1>(.*?)</h1>", html_text, re.S)
    return match.group(1) if match else ""


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t33-lifecycle-home-")
    root = Path(tempfile.mkdtemp(prefix="t33-lifecycle-"))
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
        pid_a = register_project(client, headers, root, "t33-alpha")
        pid_b = register_project(client, headers, root, "t33-beta")
        clone_a = project_store.clone_dir(pid_a)
        clone_b = project_store.clone_dir(pid_b)

        # L1：切换 A → 省略 repo 建任务落 clones/A（旅程步）。
        if switch_active(client, token, pid_a).status_code not in (302, 303):
            return fixture_fail("夹具切换 A 失败", started, CASE)
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "alpha-task", "requirement": REQUIREMENT_ID})
        task_a = (response.json().get("result") or {}).get("task_id") \
            if response.status_code == 200 else None
        if not bool(task_a and (clone_a / "tasks" / task_a / "task.md").is_file()):
            return fixture_fail(
                f"夹具 L1 未立：A 建任务未落 clones/A（{response.status_code}）", started, CASE)

        # L2：B origin 断连下切换 B + 读——可用性全恢复（目标红=零 fetch）。
        original_b = break_origin(clone_b)
        with GitFetchRecorder() as recorder:
            mark = recorder.mark()
            switch = switch_active(client, token, pid_b)
            response = client.get("/api/tasks", headers=headers)
            switch_fetches = recorder.fetches(mark)
        if not bool(switch.status_code in (302, 303) and response.status_code == 200):
            failures.append(
                f"L2 断连下切换/读未恢复：switch={switch.status_code} read={response.status_code}")
        if not bool(switch_fetches == []):
            failures.append(
                f"L2 切换+读窗口 fetch 调用 {len(switch_fetches)} 次（#81 读零网络未达，"
                f"远端项目切换被每请求 fetch 放大）")

        # L3：恢复 B origin 建任务落 clones/B；看板隔离；切回 A。
        restore_origin(clone_b, original_b)
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "beta-task", "requirement": REQUIREMENT_ID})
        task_b = (response.json().get("result") or {}).get("task_id") \
            if response.status_code == 200 else None
        if not bool(task_b and (clone_b / "tasks" / task_b / "task.md").is_file()):
            failures.append(f"L3 B 建任务未落 clones/B：{response.status_code} {response.text[:120]}")
        board_b = client.get("/api/tasks", headers=headers)
        board_text = json.dumps(board_b.json().get("result") or {}, ensure_ascii=False) \
            if board_b.status_code == 200 else ""
        if not bool(board_b.status_code == 200 and task_b in board_text and task_a not in board_text):
            failures.append("L3 看板项目隔离未达：B 板应含 B 任务且不含 A 任务")
        if switch_active(client, token, pid_a).status_code not in (302, 303):
            failures.append("L3 切回 A 失败")
        else:
            board_a = client.get("/api/tasks", headers=headers)
            board_a_text = json.dumps(board_a.json().get("result") or {}, ensure_ascii=False) \
                if board_a.status_code == 200 else ""
            if not bool(board_a.status_code == 200 and task_a in board_a_text):
                failures.append("L3 切回 A 后看板不含 A 任务（切回可用性未恢复）")

        # L4：清除活动项目通道（目标红）→ 回退引导语义。
        clear = clear_active(client, token)
        if not bool(clear.status_code in (302, 303)):
            failures.append(
                f"L4 清除活动项目通道未达：POST /projects/clear 期望 302/303，实际 "
                f"{clear.status_code}〔基线=404 通道缺席〕")
        response = client.get("/api/tasks", headers=headers)
        code = None
        try:
            code = (response.json().get("error") or {}).get("code")
        except ValueError:
            pass
        if not bool(response.status_code == 400 and code == "repo.no_active_project"):
            failures.append(
                f"L4 清除后回退引导语义未达：期望 400 repo.no_active_project，实际 "
                f"{response.status_code} code={code}")

        # L5：清除后再切换仍可用（守护）。
        if switch_active(client, token, pid_a).status_code not in (302, 303):
            failures.append("L5 清除后再切换 A 失败")
        else:
            response = client.get("/api/tasks", headers=headers)
            if not bool(response.status_code == 200):
                failures.append(f"L5 清除后再切换读未 200：{response.status_code}")

        # L6：项目作用域文案跟随（目标红）——概况页 H1 取活动项目名。
        page_a = page_get(client, token, "/")
        h1_a = _h1(page_a.text)
        if not bool(page_a.status_code == 200 and "t33-alpha" in h1_a):
            failures.append(
                f"L6 概况页标题未跟随活动项目：切 A 后 H1={h1_a!r} 应含 't33-alpha'"
                f"〔基线=写死 'signet 平台概况'〕")
        switch_active(client, token, pid_b)
        page_b = page_get(client, token, "/")
        h1_b = _h1(page_b.text)
        if not bool(page_b.status_code == 200 and "t33-beta" in h1_b):
            failures.append(f"L6 概况页标题未跟随活动项目：切 B 后 H1={h1_b!r} 应含 't33-beta'")

        # L7：平台级页面品牌保留（守护）——/guide 与 /login 仍含 signet。
        guide = client.get("/guide")
        login_page = client.get("/login", headers={"Accept": "text/html"})
        if not bool(guide.status_code == 200 and "signet" in guide.text):
            failures.append("L7 平台级品牌失守：/guide 不含 signet")
        if not bool(login_page.status_code == 200 and "signet" in login_page.text):
            failures.append("L7 平台级品牌失守：/login 不含 signet")

        # L8：失效面说明锚（目标红）——清除活动项目说明面。
        if not bool("清除活动项目" in guide.text):
            failures.append("L8 失效面锚缺席：/guide 不含「清除活动项目」")
        readme = read_platform_text("README.md")
        readme_en = read_platform_text("README.en.md")
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        agent_skill = read_platform_text("skills/aidev-agent/SKILL.md")
        for haystack, token_text, label in (
                (readme, "清除活动项目", "README.md"),
                (readme_en, "Clear active project", "README.en.md"),
                (operator_skill, "清除活动项目", "operator SKILL.md"),
                (agent_skill, "清除活动项目", "agent SKILL.md")):
            if not bool(token_text in haystack):
                failures.append(f"L8 失效面锚缺席：{label} 不含 {token_text!r}")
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
