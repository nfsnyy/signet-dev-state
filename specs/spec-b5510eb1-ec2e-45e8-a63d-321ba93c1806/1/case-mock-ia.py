"""case-mock-ia：信息架构探针（AC-M2）。

锚点（各案独立，互不替代）：
  1. /projects（mock/projects.html）：注册卡控件名集合恰为
     {name, state_repo, code_repo}（含提交按钮）；项目表格七列
     （名称|项目标识|状态|状态仓|代码仓|所有者|创建时间）＋操作位列；
  2. /projects/{project_id}（mock/project-detail.html）：四区块在场——
     元信息卡 / 配置表单（同名字段）/ 凭据区（含 所属项目、仓库类型 列）/
     最近事件，另有停用|启用按钮位；
  3. 顶栏切换器（mock/topbar-switcher.html）：details/summary 结构，
     每项目一个纯按钮「切换」表单（POST /projects/{id}/switch，零命名字段）；
  4. /settings 增量（mock/settings-pat.html）：PAT 表单与 T17 主契约
     FORM-02 逐字段一致——label(text 必选)、scope(三个现有权限 checkbox：
     requirement:create / requirement:update / requirement:submit，非必选)、
     expires_in(select 非必选，档位恰为 24h / 7d / 30d)、project(select 必选，
     选项＝注册表项目，字段名 project，不用 project_id)、repo_kind(select 必选，
     选项恰为 state|code)＋提交按钮；禁用 read/read_write 权限模型与
     90d/180d/never 档位；PAT 表格含「项目」「仓库类型」列。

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
        for name in ("name", "state_repo", "code_repo"):
            check(bool(re.search(r'name="%s"' % name, body)),
                  f"projects.html 注册卡缺控件 name=\"{name}\"")
        check(bool(re.search(r'<button type="submit">', body)),
              "projects.html 注册卡缺提交按钮")
        others = named_controls(body) - {"name", "state_repo", "code_repo"}
        check(not others, f"projects.html 注册卡出现多余控件: {sorted(others)}")

    table = re.search(r'<table id="project-table">(.*?)</table>', html, re.S)
    check(table is not None, "projects.html 缺项目表格 #project-table")
    if table:
        header = table.group(1)
        for column in ("名称", "项目标识", "状态", "状态仓", "代码仓", "所有者", "创建时间", "操作"):
            check(bool(re.search(r"<th>%s</th>" % column, header)),
                  f"projects.html 项目表格缺列「{column}」")


def probe_detail():
    html = read("mock/project-detail.html")
    for section_id, label in (("meta-card", "元信息卡"), ("config-form", "配置表单"),
                              ("credentials", "凭据区"), ("recent-events", "最近事件")):
        check(f'id="{section_id}"' in html,
              f"project-detail.html 缺区块 #{section_id}（{label}）")
    cred = re.search(r'<section class="card" id="credentials">(.*?)</section>',
                     html, re.S)
    if cred:
        for column in ("所属项目", "仓库类型"):
            check(column in cred.group(1),
                  f"project-detail.html 凭据区缺列「{column}」")
    check(bool(re.search(r'action="/projects/alpha/disable"', html)),
          "project-detail.html 缺停用按钮（POST /projects/alpha/disable）")
    check(bool(re.search(r'/projects/alpha/enable', html)),
          "project-detail.html 缺启用按钮位（/projects/alpha/enable）")
    form = re.search(r'<section class="card" id="config-form">(.*?)</section>',
                     html, re.S)
    if form:
        for name in ("name", "state_repo", "code_repo"):
            check(f'name="{name}"' in form.group(1),
                  f"project-detail.html 配置表单缺字段 name=\"{name}\"")


def probe_switcher():
    html = read("mock/topbar-switcher.html")
    check(bool(re.search(r'<details class="project-switcher"', html)),
          "topbar-switcher.html 缺 <details class=\"project-switcher\">")
    check("<summary>" in html, "topbar-switcher.html 缺 <summary>（无 JS 展开）")
    switches = re.findall(r'action="/projects/([a-z]+)/switch"', html)
    check(bool(set(switches) == {"signet", "alpha", "beta"}),
          f"topbar-switcher.html 切换表单项目不符: {sorted(set(switches))}")
    for project_id in ("signet", "alpha", "beta"):
        block = re.search(
            r'action="/projects/%s/switch".*?</form>' % project_id, html, re.S)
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

    # 1) 命名字件集合恰为 FORM-02 五字段
    controls = named_controls(body)
    expected = {"label", "scope", "expires_in", "project", "repo_kind"}
    check(controls == expected,
          f"settings-pat.html PAT 表单控件集合不符：应为 {sorted(expected)}，"
          f"实际 {sorted(controls)}")
    check('name="project_id"' not in body,
          "settings-pat.html PAT 表单不得使用 name=\"project_id\"（应为 project）")

    # 2) label：text 必选
    tag, kind = field_block(body, "label")
    check(kind == "input" and 'type="text"' in tag and "required" in tag,
          "settings-pat.html label 应为 <input type=\"text\" required>")

    # 3) scope：三个现有权限 checkbox（requirement:create/update/submit），非必选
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

    # 5) project：select 必选，选项＝注册表项目（signet/alpha/beta）
    tag, kind = field_block(body, "project")
    check(kind == "select" and "required" in tag,
          "settings-pat.html project 应为必选 <select>")
    sel = re.search(r'<select[^>]*name="project"[^>]*>(.*?)</select>', body, re.S)
    if sel:
        options = set(re.findall(r'<option value="([^"]+)"', sel.group(1)))
        check(options == {"signet", "alpha", "beta"},
              f"settings-pat.html project 选项应为注册表项目 signet/alpha/beta，实际 {sorted(options)}")

    # 6) repo_kind：select 必选，选项恰为 state/code（实际控件，非说明文字）
    tag, kind = field_block(body, "repo_kind")
    check(kind == "select" and "required" in tag,
          "settings-pat.html repo_kind 应为必选 <select>")
    sel = re.search(r'<select[^>]*name="repo_kind"[^>]*>(.*?)</select>', body, re.S)
    check(sel is not None,
          "settings-pat.html repo_kind 缺实际 <select> 控件（不得以说明文字代替）")
    if sel:
        options = set(re.findall(r'<option value="([^"]+)"', sel.group(1)))
        check(options == {"state", "code"},
              f"settings-pat.html repo_kind 选项恰应为 state/code，实际 {sorted(options)}")

    # 7) 提交按钮
    check(bool(re.search(r'<button type="submit">', body)),
          "settings-pat.html PAT 表单缺提交按钮")

    # 8) PAT 表格保留「项目」「仓库类型」列
    table = re.search(r'<table id="pat-table">(.*?)</table>', html, re.S)
    check(table is not None and "<th>项目</th>" in table.group(1)
          and "<th>仓库类型</th>" in table.group(1),
          "settings-pat.html PAT 表格缺「项目」或「仓库类型」列")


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
                      "ia": {"registration_fields": ["name", "state_repo", "code_repo"],
                             "table_columns": 8,
                             "detail_sections": ["meta-card", "config-form", "credentials", "recent-events"],
                             "pat_controls": ["label", "scope", "expires_in", "project", "repo_kind", "submit"]}},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
