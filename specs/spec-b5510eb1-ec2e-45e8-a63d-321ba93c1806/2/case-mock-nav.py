"""case-mock-nav：导航结构探针（AC-M1）。

锚点（各案独立，互不替代）：
  1. 四个 mock 页面全部存在；
  2. 每页顶栏 class="topbar" 在场，且 <nav class="topnav"> 内导航链接集合
     四页一致，恰为 {/ 概况, /tasks 任务, /requirements 需求, /projects 项目}，
     即含「项目」入口（T17 导航增项）；
  3. 每页面包屑 class="breadcrumb" 在场；
  4. 每页 CSS tokens 落地（--accent 等变量在场，顶栏/导航样式内联）；
  5. 全站零 <script>（无 JS 退化口径）。

静态资产探针：只读工作区内 mock/*.html，不接服务、不调用真实 API。
CWD＝冻结资产落地目录（相对路径 mock/… 可直接打开）。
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
EXPECTED_NAV = {"/", "/tasks", "/requirements", "/projects"}


def read(path):
    return Path(path).read_text(encoding="utf-8")


def nav_hrefs(html):
    match = re.search(r'<nav class="topnav"[^>]*>(.*?)</nav>', html, re.S)
    if not match:
        return None
    return set(re.findall(r'href="([^"]+)"', match.group(1)))


def main():
    failures = []
    details = {}

    for page in PAGES:
        path = Path(page)
        if not path.is_file():
            failures.append(f"{page} 缺失")
            continue
        html = read(page)

        if 'class="topbar"' not in html:
            failures.append(f"{page} 缺顶栏 class=\"topbar\"")

        hrefs = nav_hrefs(html)
        if hrefs is None:
            failures.append(f"{page} 缺 <nav class=\"topnav\"> 导航区")
        elif not bool(hrefs == EXPECTED_NAV):
            missing = sorted(EXPECTED_NAV - hrefs)
            extra = sorted(hrefs - EXPECTED_NAV)
            failures.append(
                f"{page} 导航链接集合不符：缺 {missing} 多 {extra} 实际 {sorted(hrefs)}")

        if 'class="breadcrumb"' not in html:
            failures.append(f"{page} 缺面包屑 class=\"breadcrumb\"")

        for token in ("--accent", "--ink", "--mono"):
            if token not in html:
                failures.append(f"{page} 缺 CSS token {token}")

        if bool(re.search(r"<script", html, re.I)):
            failures.append(f"{page} 含 <script>（违反无 JS 口径）")

        details[page] = {"nav": sorted(hrefs) if hrefs else None}

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "pages": details}, ensure_ascii=False))


if __name__ == "__main__":
    main()
