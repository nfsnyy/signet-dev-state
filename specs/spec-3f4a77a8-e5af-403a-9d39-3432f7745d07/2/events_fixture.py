"""events_fixture：requirement.* 新事件类型的 caption 样例（T7 教训反哺——
eventcaption 对覆盖集外事件有兜底句，但覆盖集内须有人读映射且可回归；
本夹具把 requirement.created/updated/submitted/confirmed 与 pat.issued/
pat.revoked 样例补进覆盖集，供 case-confirm-channel 断言「不得退化为裸
event_type / 裸 36 位 UUID」）。
"""
import json

SAMPLE_REQUIREMENT = "req-caption-sample"
SAMPLE_TASK = "task-5186ad73-777d-4ba9-9cae-d30c30ea1e4c"
SAMPLE_SPEC = "spec-3da700d7-98ba-4f14-894e-eee1db20ff9f"

FIXTURE_EVENTS = [
    {
        "event_id": "event-caption-01",
        "event_type": "requirement.created",
        "task_id": None,
        "timestamp": "2026-11-11T09:00:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "spec-t9",
        "before": None,
        "after": "draft",
        "payload": {"requirement_id": SAMPLE_REQUIREMENT, "title": "样例需求", "status": "draft"},
    },
    {
        "event_id": "event-caption-02",
        "event_type": "requirement.updated",
        "task_id": None,
        "timestamp": "2026-11-11T09:05:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "spec-t9",
        "before": "draft",
        "after": "draft",
        "payload": {"requirement_id": SAMPLE_REQUIREMENT, "fields": ["body", "entries"]},
    },
    {
        "event_id": "event-caption-03",
        "event_type": "requirement.submitted",
        "task_id": None,
        "timestamp": "2026-11-11T09:30:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "spec-t9",
        "before": "draft",
        "after": "submitted",
        "payload": {"requirement_id": SAMPLE_REQUIREMENT},
    },
    {
        "event_id": "event-caption-04",
        "event_type": "requirement.confirmed",
        "task_id": None,
        "timestamp": "2026-11-11T10:00:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "nfsnyy",
        "before": "submitted",
        "after": "confirmed",
        "payload": {
            "requirement_id": SAMPLE_REQUIREMENT,
            "entries": ["REQ-1", "REQ-2"],
            "spec_id": SAMPLE_SPEC,
        },
    },
    {
        "event_id": "event-caption-05",
        "event_type": "pat.issued",
        "task_id": None,
        "timestamp": "2026-11-11T08:00:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "nfsnyy",
        "before": None,
        "after": None,
        "payload": {"pat_id": "pat-a1b2c3d4", "obo": "spec-t9",
                    "scope": ["requirement:create", "requirement:update", "requirement:submit"]},
    },
    {
        "event_id": "event-caption-06",
        "event_type": "pat.revoked",
        "task_id": None,
        "timestamp": "2026-11-11T08:30:00Z",
        "actor": "nfsnyy",
        "on_behalf_of": "nfsnyy",
        "before": None,
        "after": None,
        "payload": {"pat_id": "pat-a1b2c3d4"},
    },
]


def main():
    print(json.dumps({"ok": True, "events": len(FIXTURE_EVENTS)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
