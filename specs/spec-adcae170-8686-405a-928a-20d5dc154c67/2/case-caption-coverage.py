"""case-caption-coverage：人读渲染覆盖集全覆盖（夹具 FIXTURE_EVENTS 全量）。

断言：每类事件有中文句式映射；payload 关键字段入句；输出不含裸 event_type 串与 36 位 UUID。
"""
import json
import re
import sys

sys.path.insert(0, r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1")
from events_fixture import FIXTURE_EVENTS, TITLE  # noqa: E402
from aidev.web.eventcaption import describe_event  # noqa: E402

TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"

EXPECT_FRAGMENTS = {
    "task.initialized": ["创建了任务"],
    "repository.initialized": ["项目", "初始化"],
    "specification.frozen": ["冻结", "v1"],
    "specification.content_confirmed": ["v2", "内容确认"],
    "specification.consistency_confirmed": ["v2", "一致性确认"],
    "specification.refrozen": ["重冻", "v2", "v3", "夹具断言修复"],
    "task.ready": ["Ready"],
    "task.claimed": ["agent-t6", "领取"],
    "lease.renewed": ["续租"],
    "lease.expired": ["租约到期"],
    "task.submitted": ["agent-t6", "提交", "验收"],
    "verification.initial": ["机器验收", "verifier-t1"],
    "verification.confirm": ["nfsnyy", "确认"],
    "task.verified": ["验收通过"],
    "task.closed": ["关闭", "accept"],
    "task.shipped": ["入库", "6580ddf"],
    "task.rejected": ["驳回", "机验三案未过"],
    "task.void": ["作废", "冻结件缺陷"],
    "task.blocked": ["阻塞", "等待 operator sync"],
    "proposal.rejected": ["提案", "驳回", "claim.not_ready"],
    "enhancement.recorded": ["改进点", "refreeze 前 fixture 冒烟"],
    "discussion.opened": ["讨论", "返场路径"],
}

UUID_RE = re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b")
failures = []

seen = set()
for event in FIXTURE_EVENTS:
    etype = event["event_type"]
    seen.add(etype)
    caption = describe_event(event, TITLE)
    for frag in EXPECT_FRAGMENTS.get(etype, []):
        if frag not in caption:
            failures.append(f"{etype}: 缺少片段 {frag!r} -> {caption}")
    if event["event_type"] in caption:
        failures.append(f"{etype}: 输出含裸 event_type -> {caption}")
    if UUID_RE.search(caption):
        failures.append(f"{etype}: 输出含裸 UUID -> {caption}")
    if not caption.strip():
        failures.append(f"{etype}: 空渲染")

missing = set(EXPECT_FRAGMENTS) - seen
if missing:
    failures.append(f"夹具未覆盖: {sorted(missing)}")

if failures:
    print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
    sys.exit(1)
print(json.dumps({"ok": True, "covered": len(seen)}, ensure_ascii=False))
