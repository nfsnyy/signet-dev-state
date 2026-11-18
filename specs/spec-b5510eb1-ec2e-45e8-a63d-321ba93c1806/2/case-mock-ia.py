"""case-mock-ia：信息架构探针（AC-M2，v2 凭据模型）。

锚点（各案独立，互不替代）：
  1. /projects（mock/projects.html）：注册卡控件名集合恰为
     {name, state_repo, code_repo, state_credential, code_credential}
     （两仓库地址文本框必填；两 Git 凭据为 type="password" 只写控件；
     含提交按钮）；项目表格七列
     （名称|项目标识|状态|状态仓|代码仓|所有者|创建时间）＋操作位列；
  2. /projects/{project_id}（mock/project-detail.html）：仓库地址只读——
     配置表单仅 name 一个控件，无 state_repo/code_repo 改绑输入；
     Git 凭据区独立成块（是否已配置/凭据类型元数据列＋两个只写更新表单，
     action=/projects/{project_id}/credentials；凭据类型统一为 Git 托管平台 PAT）；
     平台 PAT 凭据区在场（含 所属项目 列、无「仓库类型」列）；最近事件、
     停用|启用按钮位在场；
  3. 顶栏切换器（mock/topbar-switcher.html）：details/summary 结构，
     每项目一个纯按钮「切换」表单（POST /projects/{project_id}/switch，
     零命名字段），项目标识为真实 project- 前缀形态；
  4. /settings 增量（mock/settings-pat.html）：PAT 表单四控件恰为
     label(text 必选)、scope(三个现有权限 checkbox：
     requirement:create / requirement:update / requirement:submit，非必选)、
     expires_in(select 非必选，档位恰为 24h / 7d / 30d)、project(select 必选，
     选项＝注册表项目，字段名 project，不用 project_id)＋提交按钮；
     不得出现 repo_kind 控件或任何 Git 权限暗示（禁用 read/read_write
     权限模型与 90d/180d/never 档位）；页面文案明确平台 PAT 只用于调用
     项目 API、不授予 Git 仓权限；PAT 表格含「项目」列、无「仓库类型」列。

静态资产探针：只读 mock/*.html，不接服务、不调用真实 API。
CWD＝冻结资产落地目录。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

FAILURES = []

# 平台现有 PAT 权限值与有效期档位（aidev/authn.py PAT_SCOPES / PAT_EXPIRES_IN），
# mock 必须逐字恢复，不得使用 read/read_write 或 90d/180d/never。
SCOPE_VALUES = ("requirement:create", "requirement:update", "requirement:submit")
EXPIRES_IN_OPTIONS = ("24h", "7d", "30d")
FORBIDDEN_SCOPE_VALUES = ("read", "read_write")
FORBIDDEN_EXPIRES_OPTIONS = ("90d", "180d", "never")

PROJECT_IDS = (
    "project-e26e57cf-a3cb-4bdc-b773-b19940863d32",
    "project-7c1d9a40-2b7e-4f38-9c5a-1d8e6f0a9b3c",
    "project-9b2e4c71-8d5a-4a6e-b3f7-2c9d4e6a8f1b",
)
ALPHA_ID = "project-7c1d9a40-2b7e-4f38-9c5a-1d8e6f0a9b3c"
REGISTRATION_FIELDS = ("name", "state_repo", "code_repo",
                       "state_credential", "code_credential")
CREDENTIAL_FIELDS = ("state_credential", "code_credential")


def read(path):
    return Path(path).read_text(encoding="utf-8")


def check(condition, message):
    if not bool(condition):
        FAILURES.append(message)


def named_controls(body):
    """表单内全部命名字件：input 与 select 的 name 集合。"""
    names = set(re.findall(r'<input[^>]*name="([^"]+)"', body))
    names |= set(re.findall(r'<select[^>]*name="([^"]+)"', body))
    return names


def field_block(body, name):
    """取某命名字件的起始标签（input/select 开标签），供类型/required 断言。"""
    match = re.search(r'<(input|select)\b[^>]*name="%s"[^>]*>' % re.escape(name),
                      body)
    if not match:
        return None, None
    return match.group(0), match.group(1)


def probe_projects():
    html = read("mock/projects.html")
    card = re.search(r'<section class="card" id="registration-card">(.*?)</section>',
                     html, re.S)
    check(card is not None, "projects.html 缺注册卡 #registration-card")
    if card:
        body = card.group(1)
        for name in REGISTRATION_FIELDS:
            check(bool(re.search(r'name="%s"' % name, body)),
                  f"projects.html 注册卡缺控件 name=\"{name}\"")
        for name in CREDENTIAL_FIELDS:
            tag, kind = field_block(body, name)
            check(kind == "input" and 'type="password"' in tag,
                  f"projects.html 注册卡凭据控件 {name} 应为 type=\"password\"（只写不回显）")
        check(bool(re.search(r'<button type="submit">', body)),
              "projects.html 注册卡缺提交按钮")
        others = named_controls(body) - set(REGISTRATION_FIELDS)
        check(not others, f"projects.html 注册卡出现多余控件: {sorted(others)}")

    table = re.search(r'<table id="project-table">(.*?)</table>', html, re.S)
    check(table is not None, "projects.html 缺项目表格 #project-table")
    if table:
        header = table.group(1)
        for column in ("名称", "项目标识", "状态", "状态仓", "代码仓", "所有者", "创建时间", "操作"):
            check(bool(re.search(r"<th>%s</th>" % column, header)),
                  f"projects.html 项目表格缺列「{column}」")
        for project_id in PROJECT_IDS:
            check(project_id in table.group(1),
                  f"projects.html 项目表格未引用项目标识 {project_id}")


def probe_detail():
    html = read("mock/project-detail.html")
    for section_id, label in (("meta-card", "元信息卡"), ("config-form", "配置表单"),
                              ("git-credentials", "Git 凭据区"),
                              ("credentials", "平台 PAT 凭据区"),
                              ("recent-events", "最近事件")):
        check(f'id="{section_id}"' in html,
              f"project-detail.html 缺区块 #{section_id}（{label}）")

    # 仓库地址只读：配置表单仅 name，不得出现 state_repo/code_repo 输入
    form = re.search(r'<section class="card" id="config-form">(.*?)</section>',
                     html, re.S)
    if form:
        controls = named_controls(form.group(1))
        check(controls == {"name"},
              f"project-detail.html 配置表单控件应为恰 {{name}}（仓库地址不可改绑），实际 {sorted(controls)}")

    meta = re.search(r'<section class="card" id="meta-card">(.*?)</section>',
                     html, re.S)
    if meta:
        body = meta.group(1)
        check("alpha-state.git" in body and "alpha.git" in body,
              "project-detail.html 元信息卡缺状态仓/代码仓只读展示")
        check(not bool(re.search(r'<input[^>]*name="(state_repo|code_repo)"',
                                 body)),
              "project-detail.html 元信息卡不得含仓库地址输入控件")

    git = re.search(r'<section class="card" id="git-credentials">(.*?)</section>',
                    html, re.S)
    if git:
        body = git.group(1)
        for column in ("仓库类型", "是否已配置", "凭据类型"):
            check(column in body,
                  f"project-detail.html Git 凭据区缺元数据列「{column}」")
        check('action="/projects/%s/credentials"' % ALPHA_ID in body,
              "project-detail.html Git 凭据区缺更新表单动作 "
              "（POST /projects/{project_id}/credentials）")
        for name in CREDENTIAL_FIELDS:
            tag, kind = field_block(body, name)
            check(kind == "input" and 'type="password"' in tag,
                  f"project-detail.html Git 凭据更新控件 {name} 应为 type=\"password\"（只写不回显）")
        check("删除平台侧凭据配置不等于吊销 Git 托管平台 PAT" in body,
              "project-detail.html Git 凭据区缺「删除配置≠吊销托管平台 PAT」说明")

    cred = re.search(r'<section class="card" id="credentials">(.*?)</section>',
                     html, re.S)
    if cred:
        body = cred.group(1)
        check("<th>所属项目</th>" in body,
              "project-detail.html 平台 PAT 凭据区缺列「所属项目」")
        check("仓库类型" not in body,
              "project-detail.html 平台 PAT 凭据区不得保留「仓库类型」列（v2 移除）")
        check("不授予 Git 仓权限" in body,
              "project-detail.html 平台 PAT 凭据区缺「不授予 Git 仓权限」说明")

    check(bool(re.search(r'action="/projects/%s/disable"' % ALPHA_ID, html)),
          "project-detail.html 缺停用按钮（POST /projects/{project_id}/disable）")
    check(bool(re.search(r'/projects/%s/enable' % ALPHA_ID, html)),
          "project-detail.html 缺启用按钮位（/projects/{project_id}/enable）")


def probe_switcher():
    html = read("mock/topbar-switcher.html")
    check(bool(re.search(r'<details class="project-switcher"', html)),
          "topbar-switcher.html 缺 <details class=\"project-switcher\">")
    check("<summary>" in html, "topbar-switcher.html 缺 <summary>（无 JS 展开）")
    switches = re.findall(r'action="/projects/(project-[0-9a-f-]+)/switch"', html)
    check(bool(set(switches) == set(PROJECT_IDS)),
          f"topbar-switcher.html 切换表单项目不符: {sorted(set(switches))}")
    for project_id in PROJECT_IDS:
        block = re.search(
            r'action="/projects/%s/switch".*?</form>' % re.escape(project_id),
            html, re.S)
        check(block is not None and "name=" not in block.group(0),
              f"topbar-switcher.html {project_id} 切换表单含命名字段（应为纯按钮表单）")


def probe_settings():
    html = read("mock/settings-pat.html")
    form = re.search(r'<form method="post" action="/api/pats" id="pat-form">(.*?)</form>',
                     html, re.S)
    check(form is not None, "settings-pat.html 缺 PAT 表单 #pat-form")
    if not form:
        return
    body = form.group(1)

    # 0) v2：不得出现 repo_kind 控件或 Git 权限暗示
    check('name="repo_kind"' not in html,
          "settings-pat.html 不得含 repo_kind 控件（v2 移除）")

    # 1) 命名字件集合恰为四字段
    controls = named_controls(body)
    expected = {"label", "scope", "expires_in", "project"}
    check(controls == expected,
          f"settings-pat.html PAT 表单控件集合不符：应为 {sorted(expected)}，"
          f"实际 {sorted(controls)}")
    check('name="project_id"' not in body,
          "settings-pat.html PAT 表单不得使用 name=\"project_id\"（应为 project）")

    # 2) label：text 必选
    tag, kind = field_block(body, "label")
    check(kind == "input" and 'type="text"' in tag and "required" in tag,
          "settings-pat.html label 应为 <input type=\"text\" required>")

    # 3) scope：三个现有权限 checkbox，非必选
    for value in SCOPE_VALUES:
        box = re.search(
            r'<input\b[^>]*type="checkbox"[^>]*name="scope"[^>]*value="%s"[^>]*>'
            % re.escape(value), body)
        check(box is not None,
              f"settings-pat.html scope 缺 checkbox value=\"{value}\"")
        if box:
            check("required" not in box.group(0),
                  f"settings-pat.html scope checkbox {value} 不得带 required（非必选）")
    for forbidden in FORBIDDEN_SCOPE_VALUES:
        check(not bool(re.search(r'name="scope"[^>]*value="%s"' % forbidden, body)),
              f"settings-pat.html scope 不得含废弃权限值 \"{forbidden}\"")

    # 4) expires_in：select 非必选，档位恰为 24h/7d/30d
    tag, kind = field_block(body, "expires_in")
    check(kind == "select" and "required" not in tag,
          "settings-pat.html expires_in 应为非必选 <select>")
    sel = re.search(r'<select[^>]*name="expires_in"[^>]*>(.*?)</select>', body, re.S)
    if sel:
        options = re.findall(r'<option value="([^"]+)"', sel.group(1))
        check(set(options) == set(EXPIRES_IN_OPTIONS),
              f"settings-pat.html expires_in 档位恰应为 {list(EXPIRES_IN_OPTIONS)}，"
              f"实际 {options}")
        for forbidden in FORBIDDEN_EXPIRES_OPTIONS:
            check(forbidden not in options,
                  f"settings-pat.html expires_in 不得含废弃档位 \"{forbidden}\"")

    # 5) project：select 必选，选项＝注册表项目（project- 真实形态）
    tag, kind = field_block(body, "project")
    check(kind == "select" and "required" in tag,
          "settings-pat.html project 应为必选 <select>")
    sel = re.search(r'<select[^>]*name="project"[^>]*>(.*?)</select>', body, re.S)
    if sel:
        options = set(re.findall(r'<option value="([^"]+)"', sel.group(1)))
        check(options == set(PROJECT_IDS),
              f"settings-pat.html project 选项应为注册表项目 {list(PROJECT_IDS)}，"
              f"实际 {sorted(options)}")

    # 6) 提交按钮
    check(bool(re.search(r'<button type="submit">', body)),
          "settings-pat.html PAT 表单缺提交按钮")

    # 7) 文案钉名：平台 PAT 只用于调用项目 API，不授予 Git 仓权限
    check("不授予" in html and "Git 仓权限" in html,
          "settings-pat.html 缺「平台 PAT 不授予 Git 仓权限」文案")

    # 8) PAT 表格保留「项目」列、移除「仓库类型」列
    table = re.search(r'<table id="pat-table">(.*?)</table>', html, re.S)
    check(table is not None and "<th>项目</th>" in table.group(1),
          "settings-pat.html PAT 表格缺「项目」列")
    check(table is not None and "仓库类型" not in table.group(1),
          "settings-pat.html PAT 表格不得保留「仓库类型」列（v2 移除）")


def main():
    for page in ("mock/projects.html", "mock/project-detail.html",
                 "mock/topbar-switcher.html", "mock/settings-pat.html"):
        if not Path(page).is_file():
            FAILURES.append(f"{page} 缺失")
    if FAILURES:
        print(json.dumps({"ok": False, "failures": FAILURES},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    probe_projects()
    probe_detail()
    probe_switcher()
    probe_settings()
    if FAILURES:
        print(json.dumps({"ok": False, "failures": FAILURES},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True,
                      "ia": {"registration_fields": list(REGISTRATION_FIELDS),
                             "table_columns": 8,
                             "detail_sections": ["meta-card", "config-form",
                                                 "git-credentials", "credentials",
                                                 "recent-events"],
                             "pat_controls": ["label", "scope", "expires_in",
                                              "project", "submit"]}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
