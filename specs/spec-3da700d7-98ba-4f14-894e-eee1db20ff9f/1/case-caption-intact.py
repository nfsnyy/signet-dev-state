"""case-caption-intact：T7 人读能力在新版式下不回退（REQ-4 机器护栏之一）。

构造假 snapshot/detail（事件取 T7 夹具），直调 render_overview / render_task_detail，
断言 T7 已验收的人读标记在新版式 HTML 中仍然成立：
  事件流：#短码 + 标题 + /tasks/{id} 链接 + 「详情 →」#timeline 锚点 + 相对时间
          + 悬停完整绝对时间；事件区无裸 event_type、无裸 36 位 UUID。
  时间线：h2 id="timeline"、一行摘要 + <details>/<summary> 可展开负载、
          紧凑绝对时间（MM-DD HH:MM）、悬停完整绝对时间。
"""
import json
import re
import sys

PLATFORM = r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1"
sys.path.insert(0, PLATFORM)

from events_fixture import FIXTURE_EVENTS, TASK, TITLE  # noqa: E402
from aidev.web import pages  # noqa: E402

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
COMPACT_RE = re.compile(r"\d{2}-\d{2} \d{2}:\d{2}")


def main():
    failures = []
    titles = {TASK: TITLE}
    snapshot = {
        "task_counts": {"Done": 1},
        "pending_verification": [],
        "recent_events": FIXTURE_EVENTS[:8],
        "task_titles": titles,
        "project": {"name": "signet", "owner": "nfsnyy"},
        "repo": "signet-dev-state",
        "commit": "b4011fa0000000000000000000000000000000000",
    }
    overview = pages.render_overview("nfsnyy", snapshot)

    if "#5186ad73" not in overview:
        failures.append("事件流缺任务短码 #5186ad73")
    if TITLE not in overview:
        failures.append("事件流缺任务标题")
    if f"/tasks/{TASK}" not in overview:
        failures.append("事件流缺任务详情链接")
    if f"/tasks/{TASK}#timeline" not in overview:
        failures.append("事件流缺「详情 →」#timeline 锚点")
    if "前" not in overview and "刚刚" not in overview:
        failures.append("事件流缺相对时间")
    if 'class="feed-time" title="2026-' not in overview:
        failures.append("事件流缺悬停完整绝对时间")
    feed_region = overview.split("最近事件")[-1]
    if "task.claimed" in feed_region:
        failures.append("事件流出现裸 event_type")
    if UUID_RE.search(feed_region):
        failures.append("事件流出现裸 36 位 UUID")

    detail = {
        "task_id": TASK, "title": TITLE, "state": "Done",
        "owner": "nfsnyy", "requirement": "page-human-readable",
        "lease": None, "spec_pin": {"version": 1},
        "created_at": "2026-11-10T08:40:00Z", "updated_at": "2026-11-10T08:40:00Z",
        "body": "# 样例\n\n待补充。",
        "card": {"title": "t7-event-caption-card", "criteria": [
            {"criterion_id": "AC-01", "strength": "must", "text": "样例判据"}]},
        "events": FIXTURE_EVENTS[:6],
        "task_titles": titles,
    }
    timeline = pages.render_task_detail("nfsnyy", detail)
    timeline_region = timeline.split('id="timeline"')[-1]

    if 'id="timeline"' not in timeline:
        failures.append("时间线缺锚点 id=\"timeline\"")
    if "<details>" not in timeline_region and "<details " not in timeline_region:
        failures.append("时间线缺 <details> 可展开负载")
    if "<summary>" not in timeline_region:
        failures.append("时间线缺 <summary> 一行摘要")
    if not COMPACT_RE.search(timeline_region):
        failures.append("时间线缺紧凑绝对时间（MM-DD HH:MM）")
    if 'title="2026-' not in timeline_region:
        failures.append("时间线缺悬停完整绝对时间")
    if "task.claimed" in timeline_region:
        failures.append("时间线出现裸 event_type")
    if UUID_RE.search(timeline_region):
        failures.append("时间线出现裸 36 位 UUID")

    if failures:
        print(json.dumps({"ok": False, "failures": failures},
                         ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
