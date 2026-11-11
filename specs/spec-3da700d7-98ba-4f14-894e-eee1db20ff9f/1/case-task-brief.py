"""case-task-brief：任务说明分区渲染（page-human-readable REQ-5 页面侧）。

render_task_detail 载入 fixture-task.md（分区规范成稿样例）+ 样例验收卡：
  背景/目标：.task-brief 内可见标题（h3），位于任何 <details> 之前（主体展示）；
  范围/不做：折叠进 <details>（settings/PAT 管理 落在 details 内）；
  参考：默认折叠（doc/prototype/ 所在的 <details> 标签无 open 属性）；
  验收卡等合同文本：精确优先、默认折叠（判据文本所在 <details> 无 open）；
  降级：不符合分区规范的 task.md 原稿渲染不抛异常、正文可见。
"""
import json
import re
import sys
from pathlib import Path

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

from aidev.web import pages  # noqa: E402

TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
TITLE = "T7 页面事件流人读渲染"
CARD_FRAGMENT = "概况页「最近事件」对账本事件全覆盖中文人读渲染"
BODY = (Path(__file__).resolve().parent / "fixture-task.md").read_text(encoding="utf-8")


def build_detail(body, card=True):
    return {
        "task_id": TASK, "title": TITLE, "state": "Ready",
        "owner": "nfsnyy", "requirement": "page-product-grade",
        "lease": None, "spec_pin": None,
        "created_at": "2026-11-11T08:40:00Z", "updated_at": "2026-11-11T08:40:00Z",
        "body": body,
        "card": ({"title": "t7-event-caption-card", "criteria": [
            {"criterion_id": "AC-01", "strength": "must", "text": CARD_FRAGMENT},
        ]} if card else None),
        "events": [], "task_titles": {TASK: TITLE},
    }


def inside_collapsed_details(html, marker):
    """marker 位于某个 <details> 内，且该标签无 open 属性。"""
    index = html.find(marker)
    if index < 0:
        return False, "marker 不在页面中"
    tag_start = html.rfind("<details", 0, index)
    if tag_start < 0:
        return False, "marker 不在任何 <details> 内"
    tag_end = html.find(">", tag_start)
    if "open" in html[tag_start:tag_end]:
        return False, "所在 <details> 带 open（非默认折叠）"
    return True, ""


def main():
    failures = []
    html = pages.render_task_detail("nfsnyy", build_detail(BODY))

    if 'class="task-brief"' not in html:
        failures.append("缺任务说明分区容器 class=\"task-brief\"")

    brief_start = html.find('class="task-brief"')
    brief_region = html[brief_start:] if brief_start >= 0 else ""
    first_details = brief_region.find("<details")
    for heading in ("背景", "目标"):
        match = re.search(rf"<h[23][^>]*>\s*{heading}\s*</h[23]>", brief_region)
        if not match:
            failures.append(f".task-brief 内缺可见标题「{heading}」")
        elif first_details >= 0 and match.start() > first_details:
            failures.append(f"「{heading}」被折进 <details>（应主体展示）")

    ok, why = inside_collapsed_details(html, "settings/PAT 管理")
    if not ok:
        failures.append(f"范围/不做未折叠：{why}")
    ok, why = inside_collapsed_details(html, "doc/prototype/（16 页面")
    if not ok:
        failures.append(f"参考未默认折叠：{why}")
    ok, why = inside_collapsed_details(html, CARD_FRAGMENT)
    if not ok:
        failures.append(f"验收卡合同文本未默认折叠：{why}")

    try:
        fallback = pages.render_task_detail(
            "nfsnyy", build_detail("# 旧格式说明\n\n待补充原文。", card=False))
        if "待补充原文。" not in fallback:
            failures.append("降级：非规范 task.md 原稿不可见")
        if "<h1" not in fallback:
            failures.append("降级：页面骨架缺失")
    except Exception as error:  # noqa: BLE001 —— 降级口径就是不得抛异常
        failures.append(f"降级：非规范 task.md 渲染抛异常 {type(error).__name__}: {error}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
