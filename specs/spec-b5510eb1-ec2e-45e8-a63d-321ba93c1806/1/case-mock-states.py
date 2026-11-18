"""case-mock-states：空态 / 失败态 / 无权限态锚点（AC-M4）。

锚点（各案独立，互不替代）——三态必须是实际可查看的变体渲染
（data-variant 预览块：真实表格/列表/表单隐藏），不得以说明段落代替：
  1. /projects（mock/projects.html）：
     - 默认视图完整（注册卡在场、项目表格含「操作」列）；
     - 空态变体＝实际空表格（空 tbody）＋文案「尚未注册任何项目」；
     - 失败态保留现有示例——红字「缺少代码仓」位于注册卡内、注册表单上方；
     - 无权限变体＝实际无注册卡、表格无「操作」列的只读视图；
  2. /projects/{project_id}（mock/project-detail.html）：
     - 默认视图含配置表单（/projects/alpha/configure）与停用按钮（/alpha/disable）；
     - 空态变体＝实际空凭据表＋「该项目暂无凭据」；
     - 失败态变体＝409 project.disabled / project.builtin_protected 实际红字渲染；
     - 无权限变体＝实际隐藏配置表单与停用按钮（块内无对应 action），仅留元信息；
  3. /settings（mock/settings-pat.html）：
     - 默认视图含签发表单（action=/api/pats）；
     - 空态变体＝实际空令牌表＋「暂无个人访问令牌」；
     - 失败态变体＝400 缺所属项目 / 409 project.disabled 红字渲染；
     - 无权限变体＝块内无签发表单（无 /api/pats），仅留令牌表；
  4. 顶栏切换器（mock/topbar-switcher.html）：
     - 默认视图含 <details class="project-switcher"> 切换器；
     - 空态变体＝实际空切换列表＋「尚未注册任何项目」；
     - 失败态保留现有示例——停用项目切换 409 project.disabled 实际列表项；
     - 无权限变体＝实际无切换器（块内无 details/summary），仅留导航与用户菜单；
  5. 四页均不得残留「仅用说明文字代替」的 data-state 段落。

静态资产探针：只读 mock/*.html，不接服务、不调用真实 API。
CWD＝冻结资产落地目录。
"""
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

PAGES = [
    "mock/projects.html",
    "mock/project-detail.html",
    "mock/topbar-switcher.html",
    "mock/settings-pat.html",
]
VARIANTS = ("empty", "failure", "readonly")

FAILURES = []


def read(path):
    return Path(path).read_text(encoding="utf-8")


def check(condition, message):
    if not bool(condition):
        FAILURES.append(message)


def variant_block(html, variant):
    """取 data-variant 预览块内容（块间以 <div class="state-demo" 切分）。"""
    for part in html.split('<div class="state-demo"')[1:]:
        if part.startswith(' data-variant="%s">' % variant):
            return part
    return None


def check_variant_present(page, html, variant):
    block = variant_block(html, variant)
    check(block is not None,
          f"{page} 缺实际三态变体块 data-variant=\"{variant}\"（不得以说明段落代替）")
    return block


def check_empty_table(page, block, text, table_class):
    check(block is not None and text in block,
          f"{page} 空态变体缺文案「{text}」")
    if block:
        table = re.search(
            r'<table class="%s">(.*?)</table>' % re.escape(table_class),
            block, re.S)
        check(table is not None,
              f"{page} 空态变体缺实际空表格（table.%s）" % table_class)
        if table:
            check(bool(re.search(r"<tbody>\s*</tbody>", table.group(1))),
                  f"{page} 空态变体表格非空（tbody 应无数据行）")


def main():
    for page in PAGES:
        if not Path(page).is_file():
            FAILURES.append(f"{page} 缺失")
    if FAILURES:
        print(json.dumps({"ok": False, "failures": FAILURES},
                         ensure_ascii=False, indent=1))
        sys.exit(1)

    # 0) 四页不得残留说明段落式 data-state 标注
    for page in PAGES:
        check('data-state="' not in read(page),
              f"{page} 仍含 data-state 说明段落（应以实际变体渲染代替）")

    # 1) /projects
    projects_html = read("mock/projects.html")
    check('id="registration-card"' in projects_html,
          "projects.html 默认视图缺注册卡 #registration-card")
    main_table = re.search(r'<table id="project-table">(.*?)</table>',
                           projects_html, re.S)
    check(main_table is not None and "<th>操作</th>" in main_table.group(1),
          "projects.html 默认视图项目表格缺「操作」列")

    block = check_variant_present("projects.html", projects_html, "empty")
    check_empty_table("projects.html", block, "尚未注册任何项目",
                      "project-table-empty")

    block = check_variant_present("projects.html", projects_html, "failure")
    check(block is not None and "缺少代码仓" in block,
          "projects.html 失败态变体缺「缺少代码仓」红字示例")
    card = re.search(r'<section class="card" id="registration-card">(.*?)</section>',
                     projects_html, re.S)
    if card:
        body = card.group(1)
        error_at = body.find("缺少代码仓")
        form_at = body.find("<form")
        check(bool(0 <= error_at < form_at),
              "projects.html 失败态红字未位于注册卡内注册表单上方")

    block = check_variant_present("projects.html", projects_html, "readonly")
    if block:
        check('id="registration-card"' not in block,
              "projects.html 无权限变体仍含注册卡")
        check("<th>操作</th>" not in block,
              "projects.html 无权限变体表格仍含「操作」列")
        check("<table" in block and "只读" in block,
              "projects.html 无权限变体缺实际只读表格")

    # 2) /projects/{project_id}
    detail_html = read("mock/project-detail.html")
    check('action="/projects/alpha/configure"' in detail_html,
          "project-detail.html 默认视图缺配置表单（/projects/alpha/configure）")
    check('action="/projects/alpha/disable"' in detail_html,
          "project-detail.html 默认视图缺停用按钮（/projects/alpha/disable）")

    block = check_variant_present("project-detail.html", detail_html, "empty")
    check_empty_table("project-detail.html", block, "该项目暂无凭据",
                      "credential-table-empty")

    block = check_variant_present("project-detail.html", detail_html, "failure")
    check(block is not None and "form-error" in block
          and "project.disabled" in block,
          "project-detail.html 失败态变体缺 409 project.disabled 实际红字渲染")
    check(block is not None and "project.builtin_protected" in block,
          "project-detail.html 失败态变体缺 project.builtin_protected 示例")

    block = check_variant_present("project-detail.html", detail_html, "readonly")
    if block:
        check("/projects/alpha/configure" not in block,
              "project-detail.html 无权限变体仍含配置表单 action")
        check("/projects/alpha/disable" not in block,
              "project-detail.html 无权限变体仍含停用按钮 action")
        check("meta-grid" in block and "项目标识" in block,
              "project-detail.html 无权限变体缺元信息（应保留只读元信息）")

    # 3) /settings
    settings_html = read("mock/settings-pat.html")
    check('action="/api/pats"' in settings_html,
          "settings-pat.html 默认视图缺签发表单（action=/api/pats）")

    block = check_variant_present("settings-pat.html", settings_html, "empty")
    check_empty_table("settings-pat.html", block, "暂无个人访问令牌",
                      "pat-table-empty")

    block = check_variant_present("settings-pat.html", settings_html, "failure")
    check(block is not None and "form-error" in block
          and "project.disabled" in block,
          "settings-pat.html 失败态变体缺 409 project.disabled 实际红字渲染")
    check(block is not None and "所属项目" in block,
          "settings-pat.html 失败态变体缺缺少所属项目 400 示例")

    block = check_variant_present("settings-pat.html", settings_html, "readonly")
    if block:
        check("/api/pats" not in block,
              "settings-pat.html 无权限变体仍含签发表单 action")
        check("<table" in block and "只读" in block,
              "settings-pat.html 无权限变体缺实际只读令牌表")

    # 4) 顶栏切换器
    switcher_html = read("mock/topbar-switcher.html")
    check(bool(re.search(r'<details class="project-switcher"', switcher_html)),
          "topbar-switcher.html 默认视图缺切换器（details.project-switcher）")

    block = check_variant_present("topbar-switcher.html", switcher_html, "empty")
    check(block is not None and "尚未注册任何项目" in block,
          "topbar-switcher.html 空态变体缺文案「尚未注册任何项目」")
    if block:
        check(bool(re.search(
            r'<ul[^>]*class="[^"]*switch-list[^"]*"[^>]*>\s*</ul>', block)),
            "topbar-switcher.html 空态变体缺实际空切换列表")

    block = check_variant_present("topbar-switcher.html", switcher_html, "failure")
    check(block is not None
          and 'action="/projects/beta/switch"' in block
          and "project.disabled" in block,
          "topbar-switcher.html 失败态变体缺停用项目切换 409 实际列表项")

    block = check_variant_present("topbar-switcher.html", switcher_html, "readonly")
    if block:
        check("<details" not in block and "<summary>" not in block,
              "topbar-switcher.html 无权限变体仍含切换器（details/summary）")
        check('class="topnav"' in block and "nfsnyy" in block,
              "topbar-switcher.html 无权限变体缺全局导航与用户菜单")

    if FAILURES:
        print(json.dumps({"ok": False, "failures": FAILURES},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "variants": list(VARIANTS), "pages": PAGES},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
