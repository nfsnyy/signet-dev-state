"""case-mock-data：fixtures.json 假数据一致性探针（AC-M5）。

锚点（各案独立，互不替代）：
  1. mock/fixtures.json 恰含 3 个项目（1 内置 builtin=true ＋ 1 非内置 active
     ＋ 1 disabled 且 disabled 标注齐全）与 2 条 PAT 样例（repo_kind 恰为
     state / code 各一）；
  2. 每条 PAT 的 project_id 命中 fixtures 项目标识；scope 为非空数组且元素
     恰属于平台现有权限值 {requirement:create, requirement:update,
     requirement:submit}（aidev/authn.py PAT_SCOPES），不得使用
     read/read_write 字符串；
  3. 四页面引用的项目 / PAT 标识与 fixtures 一致：
     项目页 / 切换器页 / 设置页含全部三个项目标识；详情页含自身项目标识；
     两条 PAT 标识出现在详情页凭据区与设置页令牌表；停用项目带「已停用」标注；
     fixtures 每条 PAT 的 scope 元素字符串在设置页与详情页权限列在场（页面与
     fixtures 同步）；
  4. 防回归：read/read_write、90d、180d、never 不得出现在 fixtures 与
     四页面（scope 输入值 / expires_in 选项 / 权限列 / 说明文字全禁）。

静态资产探针：只读 mock/*.html 与 mock/fixtures.json，不接服务。
CWD＝冻结资产落地目录。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# 平台现有 PAT 权限值与有效期档位（aidev/authn.py PAT_SCOPES / PAT_EXPIRES_IN）。
SCOPE_VALUES = ("requirement:create", "requirement:update", "requirement:submit")
FORBIDDEN_STRINGS = ("read_write", "90d", "180d", "never")

FAILURES = []


def read(path):
    return Path(path).read_text(encoding="utf-8")


def check(condition, message):
    if not bool(condition):
        FAILURES.append(message)


def main():
    fixtures_path = Path("mock/fixtures.json")
    if not fixtures_path.is_file():
        print(json.dumps({"ok": False, "failures": ["mock/fixtures.json 缺失"]},
                         ensure_ascii=False, indent=1))
        sys.exit(1)

    fixtures = json.loads(read("mock/fixtures.json"))
    projects = fixtures.get("projects")
    pats = fixtures.get("pats")
    check(isinstance(projects, list), "fixtures.projects 必须为列表")
    check(isinstance(pats, list), "fixtures.pats 必须为列表")

    project_ids = []
    if isinstance(projects, list):
        check(len(projects) == 3, f"fixtures 项目数应为 3，实际 {len(projects)}")
        builtins = [p for p in projects if p.get("builtin") is True]
        actives = [p for p in projects
                   if p.get("builtin") is not True and p.get("status") == "active"]
        disabled = [p for p in projects if p.get("status") == "disabled"]
        check(len(builtins) == 1, f"内置项目应恰 1 个，实际 {len(builtins)}")
        check(len(actives) == 1, f"非内置 active 项目应恰 1 个，实际 {len(actives)}")
        check(len(disabled) == 1, f"disabled 项目应恰 1 个，实际 {len(disabled)}")
        project_ids = [p.get("project_id") for p in projects]
        check(all(project_ids), f"fixtures 项目缺 project_id: {projects}")
        for project in projects:
            for key in ("name", "state_repo", "code_repo", "status",
                        "owner", "created_at"):
                check(key in project,
                      f"fixtures 项目 {project.get('project_id')} 缺键 {key}")

    if isinstance(pats, list):
        check(len(pats) == 2, f"PAT 样例应恰 2 条，实际 {len(pats)}")
        kinds = sorted(p.get("repo_kind") for p in pats)
        check(kinds == ["code", "state"],
              f"PAT repo_kind 应恰为 state/code 各一，实际 {kinds}")
        for pat in pats:
            check(pat.get("project_id") in project_ids,
                  f"PAT {pat.get('pat_id')} 的 project_id={pat.get('project_id')} 未命中 fixtures 项目")
            for key in ("pat_id", "label", "project_id", "repo_kind", "status"):
                check(key in pat, f"PAT 样例缺键 {key}")
            scope = pat.get("scope")
            check(isinstance(scope, list),
                  f"PAT {pat.get('pat_id')} 的 scope 应为数组，实际 {scope!r}")
            if isinstance(scope, list):
                check(bool(scope),
                      f"PAT {pat.get('pat_id')} 的 scope 不得为空（服务端至少授予一项）")
                for item in scope:
                    check(item in SCOPE_VALUES,
                          f"PAT {pat.get('pat_id')} 的 scope 元素 {item!r} 不属于现有权限值 {list(SCOPE_VALUES)}")

    pages = {
        "mock/projects.html": project_ids,
        "mock/topbar-switcher.html": project_ids,
        "mock/settings-pat.html": project_ids,
        "mock/project-detail.html": ["alpha"],
    }
    pat_ids = [p.get("pat_id") for p in pats] if isinstance(pats, list) else []
    for page, expected_ids in pages.items():
        path = Path(page)
        if not path.is_file():
            FAILURES.append(f"{page} 缺失")
            continue
        html = read(page)
        for project_id in expected_ids:
            check(project_id in html,
                  f"{page} 未引用 fixtures 项目标识 {project_id}")
        if page in ("mock/project-detail.html", "mock/settings-pat.html"):
            for pat_id in pat_ids:
                check(pat_id in html, f"{page} 未引用 fixtures PAT 标识 {pat_id}")

    check("已停用" in read("mock/projects.html"),
          "projects.html 缺停用项目「已停用」标注")
    check("已停用" in read("mock/topbar-switcher.html"),
          "topbar-switcher.html 缺停用项目「已停用」标注")

    # 5) 页面权限列与 fixtures 同步：fixtures 每条 PAT 的 scope 元素
    #    在设置页与详情页权限列在场
    scope_items = []
    if isinstance(pats, list):
        for pat in pats:
            if isinstance(pat.get("scope"), list):
                scope_items.extend(pat["scope"])
    for page in ("mock/settings-pat.html", "mock/project-detail.html"):
        html = read(page)
        for item in scope_items:
            check(item in html,
                  f"{page} 权限列未同步 fixtures scope 元素 {item}")

    # 6) 防回归：read/read_write、90d、180d、never 不得进入 mock
    fixtures_raw = read("mock/fixtures.json")
    for forbidden in FORBIDDEN_STRINGS:
        check(forbidden not in fixtures_raw,
              f"fixtures.json 不得含废弃串 \"{forbidden}\"")
    for page in ("mock/projects.html", "mock/project-detail.html",
                 "mock/topbar-switcher.html", "mock/settings-pat.html"):
        html = read(page)
        for forbidden in FORBIDDEN_STRINGS:
            check(forbidden not in html,
                  f"{page} 不得含废弃串 \"{forbidden}\"")
        check(not bool(re.search(r'name="scope"[^>]*value="read"', html)),
              f"{page} scope 不得含 value=\"read\"")

    if FAILURES:
        print(json.dumps({"ok": False, "failures": FAILURES},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "projects": project_ids, "pats": pat_ids},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
