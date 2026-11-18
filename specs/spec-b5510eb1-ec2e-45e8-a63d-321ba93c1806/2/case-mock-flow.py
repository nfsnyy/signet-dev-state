"""case-mock-flow：操作顺序与完成去向锚点（AC-M3，v2）。

锚点（各案独立，互不替代）：
  1. 四个 mock 页面各自携带「操作顺序」提示文案，且四步顺序为
     注册 → 切换 → 配置 → 停用（页面内按此先后出现）；
  2. 「完成去向」逐步断言：按步骤逐条核对去向文案与对应落点
     ——注册 → 项目列表新增行（href="/projects"）；
       切换 → POST /projects/{project_id}/switch 后 303 回来源页
       （该页来源页链接 + switch 动作文案在场，顶栏标识变化文案）；
       配置 → 项目详情元信息更新（href="/projects/{project_id}"，
       project_id 为真实 project- 前缀形态）；
       停用 → 项目列表状态列变「已停用」（href="/projects" + 409 文案）；
     不再以「存在任意链接」判绿——每步的落点链接/动作按页钉名核对；
  3. /settings 局部 PAT 签发旅程额外保留：签发 → 回到设置页表格新增一行
     （href="/settings"）。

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
STEPS = ["注册", "切换", "配置", "停用"]
ALPHA = "/projects/project-7c1d9a40-2b7e-4f38-9c5a-1d8e6f0a9b3c"

# 每页逐步「完成去向」钉名断言：hrefs=该步分句须含的落点链接；
# code=该步分句 <code> 内须含的动作；text=该步分句明文须含的去向文案。
EXPECTED_DESTINATIONS = {
    "mock/projects.html": {
        "注册": {"hrefs": ["/projects"], "code": [], "text": ["项目列表", "新增一行"]},
        "切换": {"hrefs": ["/projects"], "code": ["switch"], "text": ["303", "顶栏"]},
        "配置": {"hrefs": [ALPHA], "code": [], "text": ["元信息"]},
        "停用": {"hrefs": ["/projects"], "code": [], "text": ["已停用", "409"]},
    },
    "mock/project-detail.html": {
        "注册": {"hrefs": ["/projects"], "code": [], "text": ["项目列表", "新增一行"]},
        "切换": {"hrefs": [ALPHA], "code": ["switch"], "text": ["303", "顶栏"]},
        "配置": {"hrefs": [ALPHA], "code": [], "text": ["元信息"]},
        "停用": {"hrefs": ["/projects"], "code": [], "text": ["已停用", "409"]},
    },
    "mock/topbar-switcher.html": {
        "注册": {"hrefs": ["/projects"], "code": [], "text": ["项目列表", "新增一行"]},
        "切换": {"hrefs": ["/"], "code": ["switch"], "text": ["303", "顶栏"]},
        "配置": {"hrefs": [ALPHA], "code": [], "text": ["元信息"]},
        "停用": {"hrefs": ["/projects"], "code": [], "text": ["已停用", "409"]},
    },
    "mock/settings-pat.html": {
        "注册": {"hrefs": ["/projects"], "code": [], "text": ["项目列表", "新增一行"]},
        "切换": {"hrefs": ["/settings"], "code": ["switch"], "text": ["303", "顶栏"]},
        "配置": {"hrefs": [ALPHA], "code": [], "text": ["元信息"]},
        "停用": {"hrefs": ["/projects"], "code": [], "text": ["已停用", "409"]},
        # 局部 PAT 签发旅程（额外保留，不替代全局四步）
        "签发": {"hrefs": ["/settings"], "code": [], "text": ["表格新增一行"]},
    },
}


def read(path):
    return Path(path).read_text(encoding="utf-8")


def flow_hint(html):
    match = re.search(r'<p class="flow-hint">(.*?)</p>', html, re.S)
    return match.group(1) if match else None


def destination_clauses(hint):
    """「完成去向」分句列表（；/。分隔），排除「操作顺序」分句。"""
    clauses = [c.strip() for c in re.split(r"[；;。]", hint) if c.strip()]
    return [c for c in clauses if not c.startswith("操作顺序")]


def clause_for_step(clauses, step):
    """取以该步骤开头的去向分句；额外旅程步骤（如签发）允许前置段名。"""
    for clause in clauses:
        if re.match(r"^%s\s*→" % re.escape(step), clause):
            return clause
    for clause in clauses:
        if re.search(r"%s\s*→" % re.escape(step), clause):
            return clause
    return None


def main():
    failures = []
    details = {}

    for page in PAGES:
        if not Path(page).is_file():
            failures.append(f"{page} 缺失")
            continue
        html = read(page)
        hint = flow_hint(html)
        if hint is None:
            failures.append(f"{page} 缺「操作顺序」提示（class=\"flow-hint\"）")
            continue

        # 1) 四步顺序在场且递增
        positions = []
        for step in STEPS:
            index = hint.find(step)
            if index < 0:
                failures.append(f"{page} 操作顺序缺步骤「{step}」")
            positions.append(index)
        if len(positions) == len(STEPS) and all(p >= 0 for p in positions):
            if not bool(positions == sorted(positions)):
                failures.append(
                    f"{page} 操作顺序错误：{[STEPS[i] for i in range(4)]} 位置 {positions}")

        if "完成去向" not in hint:
            failures.append(f"{page} 缺「完成去向」文案")

        # 2) 逐步核对去向文案与落点链接/动作
        page_expect = EXPECTED_DESTINATIONS.get(page, {})
        clauses = destination_clauses(hint)
        for step, expect in page_expect.items():
            clause = clause_for_step(clauses, step)
            if clause is None:
                failures.append(f"{page} 完成去向缺「{step}」步骤分句")
                continue
            links = re.findall(r'href="([^"]+)"', clause)
            code_text = " ".join(re.findall(r"<code>(.*?)</code>", clause, re.S))
            plain = re.sub(r"<[^>]+>", "", clause)
            for href in expect["hrefs"]:
                if href not in links:
                    failures.append(
                        f"{page} 「{step}」去向缺落点链接 {href}（实际链接 {links}）")
            for snippet in expect["code"]:
                if snippet not in code_text:
                    failures.append(
                        f"{page} 「{step}」去向缺动作 {snippet}（实际 <code> {code_text}）")
            for snippet in expect["text"]:
                if snippet not in plain:
                    failures.append(
                        f"{page} 「{step}」去向缺文案「{snippet}」（实际分句：{plain[:80]}）")

        details[page] = {"steps": STEPS,
                         "destinations": sorted(page_expect.keys())}

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "steps": STEPS, "pages": details},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
