"""case-skeleton：统一版式骨架——导航区/页面头/卡片分区/入口可达/全站无 JS。

对 6 个既有页面渲染函数直调断言（REQ-2）：
  每页具备 导航区（class="topbar"：项目名 brand、主导航 概况//tasks、需求//requirements、
  当前用户位）与 页面头（<h1> 页标题 + 紧随其后的 <p class="muted"> 一句说明）；
  正文为卡片化分区（至少落地一种卡片容器类名）；
  导航/链接可达全部既有入口（概况 /、任务看板 /tasks、新建 /tasks/new、
  需求列表 /requirements、任务详情 /tasks/{id}、需求详情 /requirements/{id}）；
  全站无 <script>（无 JS v1：交互仅原生 details/form/link）。
"""
import json
import re
import sys

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

from aidev.web import pages  # noqa: E402

TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
TITLE = "T7 页面事件流人读渲染"
REQ_ID = "page-human-readable"

CARD_CLASSES = ("task-card", "stat-card", "op-area", "handoff-card",
                "dispatch-card", "task-brief", "feed", "card")


def rendered_pages():
    snapshot = {
        "task_counts": {"In Progress": 1},
        "pending_verification": [
            {"task_id": TASK, "title": TITLE, "owner": "nfsnyy"}],
        "recent_events": [],
        "task_titles": {TASK: TITLE},
        "project": {"name": "signet", "owner": "nfsnyy"},
        "repo": "signet-dev-state",
        "commit": "b4011fa0000000000000000000000000000000000",
    }
    entries = [{
        "requirement_id": REQ_ID, "title": "页面人面可读性",
        "status": "confirmed", "priority": "P1", "owner": "nfsnyy",
        "progress": 0.5, "task_count": 1,
    }]
    requirement_detail = {
        "requirement_id": REQ_ID, "title": "页面人面可读性",
        "status": "confirmed", "priority": "P1", "owner": "nfsnyy",
        "progress": 0.5, "body": "# 正文\n\n样例。",
        "tasks": [TASK],
    }
    detail = {
        "task_id": TASK, "title": TITLE, "state": "Implemented",
        "owner": "nfsnyy", "requirement": REQ_ID,
        "lease": {"claimed_by": "agent-t6", "expires_at": "2026-11-12T06:46:21Z"},
        "spec_pin": {"acceptance_card": {"version": 1}, "contract": {"version": 1},
                     "mapping": {"version": 1}},
        "created_at": "2026-11-10T08:40:00Z", "updated_at": "2026-11-10T08:40:00Z",
        "body": "# 样例\n\n待补充。",
        "card": {"title": "样例卡", "criteria": [
            {"criterion_id": "AC-01", "strength": "must", "text": "样例判据"}]},
        "events": [], "task_titles": {TASK: TITLE},
    }
    tasks = [{
        "task_id": TASK, "title": TITLE, "state": "In Progress",
        "requirement": REQ_ID,
        "lease": {"claimed_by": "agent-t6", "expires_at": "2026-11-12T06:46:21Z"},
        "spec_pin": {"version": 1},
        "updated_at": "2026-11-10T08:40:00Z",
    }]
    return {
        "概况页": pages.render_overview("nfsnyy", snapshot),
        "任务看板": pages.render_board("nfsnyy", tasks),
        "任务详情": pages.render_task_detail("nfsnyy", detail),
        "新建任务": pages.render_task_form("nfsnyy", REQ_ID),
        "需求列表": pages.render_requirements("nfsnyy", entries),
        "需求详情": pages.render_requirement_detail("nfsnyy", requirement_detail),
    }


def main():
    pages_html = rendered_pages()
    failures = []

    for name, html in pages_html.items():
        if '<script' in html.lower():
            failures.append(f"{name}：出现 <script>（违反无 JS v1）")
        if 'class="topbar"' not in html:
            failures.append(f"{name}：缺导航区 class=\"topbar\"")
        else:
            topbar_region = html.split('class="topbar"', 1)[1][:2000]
            if 'class="brand"' not in topbar_region:
                failures.append(f"{name}：导航区缺项目名 brand")
            for href, label in (("/", "概况"), ("/tasks", "任务"), ("/requirements", "需求")):
                if f'href="{href}"' not in topbar_region:
                    failures.append(f"{name}：主导航缺 {label}（{href}）")
            if "nfsnyy" not in topbar_region:
                failures.append(f"{name}：导航区缺当前用户位")
        if "<h1" not in html:
            failures.append(f"{name}：缺页标题 <h1>")
        if not re.search(r"<h1[^>]*>.+?</h1>\s*<p class=\"muted\">", html, re.S):
            failures.append(f"{name}：页面头缺「标题 + 一句说明」（h1 后未随 <p class=\"muted\">）")
        if not any(f'class="{cls}' in html for cls in CARD_CLASSES):
            failures.append(f"{name}：正文无卡片化分区容器类名 {CARD_CLASSES}")

    combined = "".join(pages_html.values())
    for href in ("/tasks/new", f"/tasks/{TASK}", f"/requirements/{REQ_ID}"):
        if f'href="{href}"' not in combined:
            failures.append(f"全部入口不可达：缺 {href} 链接")

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True, "pages": sorted(pages_html)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
