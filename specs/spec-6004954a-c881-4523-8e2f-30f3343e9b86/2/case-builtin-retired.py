"""AC-10（#84，v2 新增）：退役"内置项目"概念——内置项就是普通项目。

owner 架构裁定原文：「内置项目就应该是普通项目，就当我这个用户引入的 project
是 signet 才对。不应该有代码处理逻辑的差异。」builtin 类型分叉铺满平台仓
（起草轮实测 grep aidev/+signet_client/ = 57 处/12 文件）：codeflow 的
code_class 迁移默认与 ship 语义、context.py 解析矩阵 builtin→绑定存储分支、
bootstrap/registry 的注册表自举、pages/routes 的徽标与启停豁免、requirements
路由等。

探针（in-proc TestClient；绑定宿主=案级绑定仓 + bare sink origin）：
B0（目标红）：自举改造——绑定宿主启动后注册表绑定项目记录在场但无 builtin
   旗标（"builtin" 键缺席）〔基线红=builtin=True〕；迁移字段逐条对账
   （operator 增补二补遗）：state_repo=本地路径形态（夹具=绑定仓 origin 的
   bare 路径）、code_repo=空、凭证面零需求（本地路径+空 code_repo 无需
   state_credential/code_credential）〔对账守护，基线即绿〕。
B1（目标红）：注册表单放开本地路径（#84 前置）——POST /api/projects 携裸
   文件系统路径 state_repo/code_repo → 200 注册成功〔基线红=400
   project.repo_path_forbidden〕。
B2（目标红）：resolve_repo 统一矩阵——绑定宿主显式 repo=<原内置 project_id>
   走注册表克隆路由：建任务落 clones/<pid>/tasks/ 而非绑定存储〔基线红=
   落绑定存储 tasks/〕。
B3（守护，裁决项-2 推荐形态）：默认项目指针——绑定宿主省略 repo 无活动项目
   → 200 落绑定存储（--repo/SIGNET_STATE_REPO 降级为无类型语义部署便利项）。
B4（目标红）：启停/改绑豁免清除——原内置项目 disable→200、enable→200、
   configure 改名→200〔基线红=409 project.builtin_protected〕。
B5（目标红）：页面徽标清除——/projects 列表 HTML 不含「（内置）」；项目详情
   HTML 不含「内置」字样〔基线红=徽标/内置行在场〕。
B6（守护，裁决项-3 推荐口径）：codeflow 迁移期——code_repo 空记录不成代码
   闭环（code_task_context → None），ship/attest 维持现语义。
B7（目标红）：builtin 特判清零——平台仓 aidev/+signet_client/ 字面扫描残留
   ⊆ 白名单 {signet_client/legacy_ship.py: 1（T18 冻结案名 docstring 引用）、
   aidev/projects/registry.py: 1（ensure_bound_project 迁移代码引用退役键名
   本体，pop("builtin") 即退役动作本身）}（总计 ≤2）〔基线红=57 处/12 文件〕。
B8（目标红）：失效面说明锚——/projects 注册表单 hint 含「本地路径」；
   README.md 含「本地路径」且不含「（内置项目）」；README.en.md 含
   "local path" 且不含 "(the builtin one)"；operator SKILL.md 不含
   「内置绑定仓」〔基线红=锚缺席/旧文案在场〕。
"""
import json
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import (  # noqa: E402
    OPERATOR_PASSWORD, OPERATOR_USER, bearer, fixture_fail, load_aidev,
    login_token, make_account, make_bound_repo, page_get, page_post,
    platform_root, read_platform_text, register_project_local,
    rehome_private_home, report, scan_builtin_hits,
)

CASE = "case-builtin-retired"
REQUIREMENT_ID = "iteration-3-platform"
BUILTIN_SCAN_WHITELIST = {"signet_client/legacy_ship.py": 1, "aidev/projects/registry.py": 1}


def _norm(value):
    return str(value).replace("/", "\\").rstrip("\\").lower()


def main():
    started = time.monotonic()
    failures = []
    rehome_private_home("t33-retired-home-")
    root = Path(tempfile.mkdtemp(prefix="t33-retired-"))
    try:
        aidev = load_aidev()
        from aidev import codeflow
        from aidev import projects as project_store
        from aidev.service import project_metadata
        from aidev.web.app import create_app
        from starlette.testclient import TestClient
        bound = make_bound_repo(root)
        bound_pid = project_metadata(str(bound))
        if not bound_pid:
            return fixture_fail("夹具绑定仓 project.json 缺 project_id", started, CASE)
        client = TestClient(create_app(str(bound)))
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具建立失败：{error!r}", started, CASE)

    try:
        make_account(OPERATOR_USER, OPERATOR_PASSWORD)
        token = login_token(client, OPERATOR_USER, OPERATOR_PASSWORD)
        if not token:
            return fixture_fail("夹具 operator 登录失败（环境异常）", started, CASE)
        headers = bearer(token)

        # B0：自举改造——绑定项目记录在场、无 builtin 旗标（目标红）+ 迁移字段对账（守护）。
        record = project_store.get_project(bound_pid)
        if record is None:
            failures.append("B0 自举登记缺席：绑定宿主启动后注册表无绑定项目记录")
        else:
            if not bool("builtin" not in record):
                failures.append(
                    f"B0 内置旗标未退役：绑定项目记录仍含 builtin 键"
                    f"（值={record.get('builtin')!r}）〔基线=builtin=True〕")
            import subprocess
            origin_url = subprocess.run(
                ["git", "-C", str(bound), "remote", "get-url", "origin"],
                capture_output=True, text=True, check=False).stdout.strip()
            state_repo = str(record.get("state_repo") or "")
            if not bool(_norm(state_repo) == _norm(origin_url) and "://" not in state_repo):
                failures.append(
                    f"B0 迁移字段对账未达：state_repo={state_repo!r} 期望本地路径形态"
                    f"（绑定仓 origin 的 bare 路径 {origin_url!r}）")
            if not bool(not str(record.get("code_repo") or "").strip()):
                failures.append(
                    f"B0 迁移字段对账未达：code_repo={record.get('code_repo')!r} 期望留空"
                    f"（裁决项-3 推荐口径）")

        # B1：注册表单放开本地路径（目标红，#84 前置）。
        pid_local, response = register_project_local(client, headers, root, "t33-local")
        if not bool(response.status_code == 200 and pid_local):
            failures.append(
                f"B1 本地路径注册未放开：期望 200，实际 {response.status_code} "
                f"{response.text[:160]}〔基线=400 project.repo_path_forbidden〕")

        # B2：resolve_repo 统一矩阵——显式原内置 pid 走注册表克隆路由（目标红）。
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-unified-matrix", "requirement": REQUIREMENT_ID,
                                     "repo": bound_pid})
        task_unified = (response.json().get("result") or {}).get("task_id") \
            if response.status_code == 200 else None
        clone_task = project_store.clone_dir(bound_pid) / "tasks" / str(task_unified) / "task.md"
        bound_task = bound / "tasks" / str(task_unified) / "task.md"
        if not bool(task_unified and clone_task.is_file() and not bound_task.exists()):
            failures.append(
                f"B2 统一矩阵未达：显式原内置 pid 建任务应落 clones/{bound_pid}/tasks/，"
                f"实际 task={task_unified} 克隆在场={clone_task.is_file()} "
                f"绑定存储在场={bound_task.exists()}〔基线=builtin→绑定存储直返〕")

        # B3：默认项目指针守护（裁决项-2 推荐形态，两态均绿）。
        response = client.get("/api/tasks", headers=headers)
        if not bool(response.status_code == 200 and response.json().get("ok") is True):
            failures.append(
                f"B3 默认项目指针回退：绑定宿主省略 repo 期望 200 落绑定存储，实际 "
                f"{response.status_code} {response.text[:120]}")
        response = client.post("/api/tasks", headers=headers,
                               json={"title": "t33-pointer-task", "requirement": REQUIREMENT_ID})
        task_pointer = (response.json().get("result") or {}).get("task_id") \
            if response.status_code == 200 else None
        if not bool(task_pointer and (bound / "tasks" / task_pointer / "task.md").is_file()):
            failures.append(
                f"B3 默认项目指针回退：省略 repo 建任务应落绑定存储，实际 "
                f"{response.status_code} {response.text[:120]}")

        # B4：启停/改绑豁免清除（目标红）。
        for action, expect in (("disable", 200), ("enable", 200)):
            response = client.post(f"/api/projects/{bound_pid}/{action}", headers=headers)
            if not bool(response.status_code == expect):
                failures.append(
                    f"B4 启停豁免未清除：{action} 原内置项目期望 {expect}，实际 "
                    f"{response.status_code} {response.text[:120]}〔基线=409 "
                    f"project.builtin_protected〕")
        response = client.post(f"/api/projects/{bound_pid}/configure", headers=headers,
                               json={"name": "t33-renamed"})
        if not bool(response.status_code == 200):
            failures.append(
                f"B4 改绑豁免未清除：configure 改名期望 200，实际 {response.status_code} "
                f"{response.text[:120]}")

        # B5：页面徽标清除（目标红）。
        projects_page = page_get(client, token, "/projects")
        if not bool(projects_page.status_code == 200 and "（内置）" not in projects_page.text):
            failures.append("B5 页面徽标未清除：/projects 列表仍含「（内置）」徽标")
        detail_page = page_get(client, token, f"/projects/{bound_pid}")
        if not bool(detail_page.status_code == 200 and "内置" not in detail_page.text):
            failures.append(
                f"B5 页面徽标未清除：/projects/{bound_pid} 详情仍含「内置」字样"
                f"（status={detail_page.status_code}）")

        # B6：codeflow 迁移期口径守护（裁决项-3 推荐，两态均绿）。
        context = codeflow.code_task_context(str(bound), {"spec_pin": {"spec_id": "spec-x", "version": "1"}})
        if not bool(context is None):
            failures.append(
                f"B6 codeflow 迁移期口径回退：code_repo 空记录应不成代码闭环"
                f"（code_task_context → None），实际 {context!r}")

        # B7：builtin 特判清零（目标红）——字面扫描残留 ⊆ 白名单。
        hits = scan_builtin_hits()
        excess = {path: count for path, count in hits.items()
                  if BUILTIN_SCAN_WHITELIST.get(path) != count}
        total = sum(hits.values())
        if not bool(not excess and total <= sum(BUILTIN_SCAN_WHITELIST.values())):
            failures.append(
                f"B7 builtin 特判未清零：残留 {total} 处/{len(hits)} 文件，超出白名单 "
                f"{BUILTIN_SCAN_WHITELIST}：{excess}〔基线=57 处/12 文件〕")

        # B8：失效面说明锚（目标红）。
        if not bool(projects_page.status_code == 200 and "本地路径" in projects_page.text):
            failures.append("B8 失效面锚缺席：/projects 注册表单 hint 不含「本地路径」")
        readme = read_platform_text("README.md")
        readme_en = read_platform_text("README.en.md")
        operator_skill = read_platform_text("skills/aidev-operator/SKILL.md")
        if not bool("本地路径" in readme):
            failures.append("B8 失效面锚缺席：README.md 不含「本地路径」注册说明")
        if not bool("（内置项目）" not in readme):
            failures.append("B8 失效面锚失守：README.md 仍含「（内置项目）」旧文案")
        if not bool("local path" in readme_en):
            failures.append("B8 失效面锚缺席：README.en.md 不含 \"local path\" 注册说明")
        if not bool("(the builtin one)" not in readme_en):
            failures.append("B8 失效面锚失守：README.en.md 仍含 \"(the builtin one)\" 旧文案")
        if not bool("内置绑定仓" not in operator_skill):
            failures.append("B8 失效面锚失守：operator SKILL.md 仍含「内置绑定仓」旧文案")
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
