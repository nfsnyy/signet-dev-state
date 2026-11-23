"""case-pages-target：AC-17 页面呈现目标形态（must，目标形态，起草红/实现绿）。

探针（页面会话只认 cookie，T12 教训）：
  1. GET /projects（cookie）200：注册表单控件恰为 {name, state_repo, code_repo,
     state_credential, code_credential}（与 FORM-01 一致：三 text required + 两 password
     可选只写，页面字段映射 API credentials.state/code）；含「项目」导航入口；
  2. GET /settings（cookie）200：PAT 表单控件 = {label, scope, expires_in, project}，
     project 为 required select（与 FORM-02 一致）；
  3. 顶栏切换器：各页顶栏含当前项目标识与切换入口（概况/任务/需求/项目/settings 五面抽查）；
  4. 导航一致性：五面导航链接集合一致且含 /projects；
  5. 全站零 <script>（五面抽查）；CSS tokens 类名 .topbar/.card 在场。
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t17_common import Checker, get_page, login_cookie  # noqa: E402

CONTROL = re.compile(r"<(input|select|textarea)\b[^>]*>", re.IGNORECASE)
ATTR = re.compile(r"([A-Za-z_:][-A-Za-z0-9_:.]*)(?:\s*=\s*(\"[^\"]*\"|'[^']*'|[^\s>]+))?")


def controls(html_text):
    fields = {}
    for match in CONTROL.finditer(html_text):
        tag = match.group(1).lower()
        attrs = {}
        for name, raw in ATTR.findall(match.group(0)):
            attrs[name.lower()] = True if raw == "" else raw.strip("\"'").lower() or True
        control_name = attrs.get("name")
        if not control_name or not isinstance(control_name, str):
            continue
        if tag == "input":
            control_type = attrs.get("type") if isinstance(attrs.get("type"), str) else "text"
        elif tag == "select":
            control_type = "select"
        else:
            control_type = "textarea"
        fields[control_name] = {"type": control_type, "required": "required" in attrs}
    return fields


NAV_PAGES = ["/", "/tasks", "/requirements", "/projects", "/settings"]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    cookie = login_cookie()

    # 1) /projects 注册表单（FORM-01：三必填文本 + 两可选只写密码控件）
    status, html = get_page("/projects", cookie=cookie)
    checker.expect(status == 200, "/projects 应 200", actual=status)
    fields = controls(html) if status == 200 else {}
    expected = {"name": ("text", True), "state_repo": ("text", True), "code_repo": ("text", True),
                "state_credential": ("password", False), "code_credential": ("password", False)}
    checker.expect(set(fields.keys()) == set(expected.keys()),
                   "/projects 控件应恰为 name/state_repo/code_repo/state_credential/code_credential",
                   actual=sorted(fields.keys()))
    for name, (want_type, want_required) in expected.items():
        spec = fields.get(name) or {}
        checker.expect(spec.get("type") == want_type and spec.get("required") == want_required,
                       f"{name} 应 {want_type} required={want_required}", actual=spec)

    # 2) /settings PAT 表单（FORM-02：四命名字段，project 映射 API project_id）
    status, html = get_page("/settings", cookie=cookie)
    checker.expect(status == 200, "/settings 应 200", actual=status)
    fields = controls(html) if status == 200 else {}
    expected = {"label": ("text", True), "scope": ("checkbox", False),
                "expires_in": ("select", False), "project": ("select", True)}
    checker.expect(set(fields.keys()) == set(expected.keys()),
                   "/settings 控件应恰为 label/scope/expires_in/project",
                   actual=sorted(fields.keys()))
    for name, (want_type, want_required) in expected.items():
        spec = fields.get(name) or {}
        checker.expect(spec.get("type") == want_type and spec.get("required") == want_required,
                       f"{name} 应 {want_type} required={want_required}", actual=spec)

    # 3)+4)+5) 顶栏/导航/零 JS/tokens 五面抽查
    nav_sets = {}
    for page in NAV_PAGES:
        status, html = get_page(page, cookie=cookie)
        checker.expect(status == 200, f"{page} 应 200", actual=status)
        if status != 200:
            continue
        nav_block = (re.findall(r"<nav>.*?</nav>", html, re.DOTALL) or [""])[0]
        nav_links = set(re.findall(r'href="([^"]+)"', nav_block))
        all_links = set(re.findall(r'href="([^"]+)"', html))
        nav_sets[page] = nav_links
        checker.expect("<script" not in html.lower(), f"{page} 应零 <script>", actual=None)
        checker.expect('class="topbar"' in html and 'class="card"' in html,
                       f"{page} 应含 .topbar/.card tokens", actual=None)
        if page == "/projects":
            checker.expect("/projects" in nav_links or "/projects" in all_links,
                           "导航应含「项目」入口", actual=sorted(nav_links))
        # 顶栏切换器：当前项目标识 + 切换动作（各页一致在场）
        topbar = (re.findall(r'<div class="topbar">.*?(?=<div class="page">|</div>\s*<div class="page">|面包屑|<h1)', html, re.DOTALL) or [html[:2000]])[0]
        checker.expect(("切换" in topbar) or ("switch" in topbar.lower()),
                       f"{page} 顶栏应含切换器入口", actual=topbar[:300])
    first = nav_sets.get(NAV_PAGES[0])
    checker.expect(first is not None and all(nav_sets.get(p) == first for p in NAV_PAGES if p in nav_sets),
                   "各页顶栏导航链接集合应一致", actual={p: sorted(s) for p, s in nav_sets.items()})

    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
