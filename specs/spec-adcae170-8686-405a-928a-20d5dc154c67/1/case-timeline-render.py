"""case-timeline-render：任务详情页事件时间线人读渲染（AC-05）。

构造假 detail（events/task_titles 走 readmodel.task_detail 扩充后的形态）过
render_task_detail，断言（基准 doc/prototype/task-detail-done.html 时间线注解块）：
- 「事件时间线」区存在，每条事件一行人读摘要，与概况页同一套句式；
- 结构化负载可展开（details/summary）：判据结果表、报告摘要、证据清单、
  commit/指纹、完整理由均字段化呈现，裸 JSON 不上页面；
- 时间线区无裸 event_type、无 36 位 UUID（悬停 title 除外），悬停 title 给完整绝对时间。
"""
import json
import re
import sys

sys.path.insert(0, r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1")
from events_fixture import FIXTURE_EVENTS, TASK, TITLE  # noqa: E402
from aidev.web import pages  # noqa: E402

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
REPORT_IMPLEMENTED = "实现事件流人读渲染与时间线"
STORY = ["task.claimed", "task.submitted", "verification.initial", "verification.confirm",
         "task.verified", "task.closed", "task.shipped"]
CAPTION_FRAGMENTS = {
    "task.claimed": "领取",
    "task.submitted": "提交",
    "verification.initial": "机器验收",
    "verification.confirm": "确认",
    "task.verified": "验收通过",
    "task.closed": "关闭",
    "task.shipped": "入库",
}

by_type = {}
for event in FIXTURE_EVENTS:
    by_type.setdefault(event["event_type"], event)
story_events = [by_type[etype] for etype in STORY]

detail = {
    "task_id": TASK, "title": TITLE, "state": "Done", "owner": "nfsnyy",
    "requirement": "page-human-readable",
    "created_at": "2026-11-10T06:00:00Z", "updated_at": "2026-11-10T07:25:26Z",
    "lease": None, "spec_pin": None, "body": "（任务说明正文，分区渲染另案）",
    "card": None, "events": story_events, "task_titles": {TASK: TITLE},
}
html = pages.render_task_detail("nfsnyy", detail)

failures = []
if "事件时间线" not in html:
    failures.append("缺「事件时间线」区")
region = html.rsplit("事件时间线", 1)[1] if "事件时间线" in html else ""

for etype, frag in CAPTION_FRAGMENTS.items():
    if frag not in region:
        failures.append(f"{etype}: 摘要缺片段 {frag!r}")
    if etype in region:
        failures.append(f"{etype}: 时间线区含裸 event_type")
if "<details" not in region or "<summary" not in region:
    failures.append("结构化负载不可展开（缺 details/summary）")
for frag in ("AC-01", "AC-02"):
    if frag not in region:
        failures.append(f"展开区缺判据结果表行 {frag}")
if REPORT_IMPLEMENTED not in region:
    failures.append("展开区缺报告摘要")
if "evidence/coverage.log" not in region:
    failures.append("展开区缺证据清单")
if "6580ddf" not in region:
    failures.append("缺 commit 短码")
if "cecd1e45" not in region:
    failures.append("缺验收指纹")
for raw in ('"event_type"', '"payload"', '{"'):
    if raw in region:
        failures.append(f"时间线区含裸 JSON 片段 {raw}")
visible = re.sub(r'title="[^"]*"', "", region)
if UUID_RE.search(visible):
    failures.append("时间线区含裸 36 位 UUID")
if 'title="2026-11-10T' not in region:
    failures.append("悬停 title 缺完整绝对时间")

if failures:
    print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
    sys.exit(1)
print(json.dumps({"ok": True, "timeline_events": len(story_events)}, ensure_ascii=False))
