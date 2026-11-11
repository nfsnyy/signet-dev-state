"""case-render-fields：任务引用短码+标题+链接，时间相对化，详情→时间线锚点。

构造假 snapshot 过 render_overview，断言：事件条目含 #短码、标题、/tasks/ 链接、
#timeline 时间线锚点与相对时间；事件区无裸 UUID/裸 event_type。
"""
import json
import re
import sys

sys.path.insert(0, r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1")
from events_fixture import FIXTURE_EVENTS, TASK  # noqa: E402
from aidev.web import pages  # noqa: E402

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
TITLE = "T7 页面事件流人读渲染"

snapshot = {
    "task_counts": {"Done": 1},
    "pending_verification": [],
    "recent_events": FIXTURE_EVENTS[:8],
    "task_titles": {TASK: TITLE},
    "project": {"name": "signet", "owner": "nfsnyy"},
    "repo": "signet-dev-state",
    "commit": "b4011fa0000000000000000000000000000000000",
}
html = pages.render_overview("nfsnyy", snapshot)

failures = []
if "#5186ad73" not in html:
    failures.append("缺任务短码 #5186ad73")
if TITLE not in html:
    failures.append("缺任务标题")
if f"/tasks/{TASK}" not in html:
    failures.append("缺任务详情链接")
if f"/tasks/{TASK}#timeline" not in html:
    failures.append("缺时间线锚点 #timeline")
if "前" not in html:
    failures.append("缺相对时间")
region = html.split("最近事件")[-1]
if UUID_RE.search(region):
    failures.append("事件区含裸 UUID")
if "task.claimed" in region:
    failures.append("事件区含裸 event_type")

if failures:
    print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
    sys.exit(1)
print(json.dumps({"ok": True}, ensure_ascii=False))
