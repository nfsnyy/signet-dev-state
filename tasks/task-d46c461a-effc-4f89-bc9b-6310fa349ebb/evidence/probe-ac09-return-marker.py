# -*- coding: utf-8 -*-
"""AC-09 返场直接探针：propagate_pin_invalidation 返回完整 marker，
且 specification.invalidated 事件 payload 不再是 null。

仅使用可弃置临时目录，不触碰主账本。
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1")

from aidev.service import (  # noqa: E402
    init_repository,
    init_task,
    propagate_pin_invalidation,
)
from aidev.lifecycle import invalidate_specification  # noqa: E402
from aidev.taskfile import read_task, write_task  # noqa: E402

root = Path(tempfile.mkdtemp(prefix="t20-ac09-probe-"))
repo = root / "repo"
ws = root / "ws"
repo.mkdir()
ws.mkdir()

# ---------- 探针 A：直接调用 propagate_pin_invalidation ----------
init_repository(str(repo), actor="owner", name="probe", owner="owner")
pin = {
    "spec_id": "spec-ac09-probe",
    "acceptance_card": {"sha256": "a" * 64, "version": "1"},
    "contract": {"sha256": "b" * 64, "version": "1"},
    "mapping": {"sha256": "c" * 64, "version": "1"},
}
changed, events, extra = {}, [], []
marker = propagate_pin_invalidation(
    str(repo), pin, "owner", "probe-reason", "task-none",
    changed, events, extra, supersedes="2", veto_id="veto-1",
)
assert marker is not None, "propagate_pin_invalidation returned None"
assert isinstance(marker, dict), type(marker)
expected_keys = {"spec_id", "version", "invalidated_at", "invalidated_by", "reason", "supersedes", "veto_id"}
missing = expected_keys - set(marker)
assert not missing, f"marker missing keys: {missing}"
assert marker["spec_id"] == "spec-ac09-probe" and marker["version"] == "1"
assert marker["invalidated_by"] == "owner" and marker["reason"] == "probe-reason"
assert marker["supersedes"] == "2" and marker["veto_id"] == "veto-1"
print("PROBE-A OK propagate_pin_invalidation returned full marker:")
print(json.dumps(marker, sort_keys=True, ensure_ascii=False))

# ---------- 探针 B：经 invalidate_specification 核对事件 payload ----------
created = init_task(str(repo), str(ws), "ac09-probe-task", "probe", "owner", "owner")
task_id = created["task_id"]
task_md = repo / "tasks" / task_id / "task.md"
metadata, body = read_task(task_md)
pin_b = {
    "spec_id": "spec-ac09-probe-b",
    "acceptance_card": {"sha256": "a" * 64, "version": "1"},
    "contract": {"sha256": "b" * 64, "version": "1"},
    "mapping": {"sha256": "c" * 64, "version": "1"},
}
metadata["spec_pin"] = pin_b
write_task(task_md, metadata, body)

invalidate_specification(str(repo), task_id, "owner", "definition-defect")

events_file = repo / "events" / "events.jsonl"
records = [json.loads(line) for line in events_file.read_text(encoding="utf-8").splitlines() if line]
invalidated = [e for e in records if e.get("event_type") == "specification.invalidated"]
assert invalidated, "specification.invalidated event not found"
payload = invalidated[0].get("payload")
assert payload is not None, "specification.invalidated payload is null"
assert isinstance(payload, dict) and payload.get("spec_id") == "spec-ac09-probe-b"
assert payload.get("version") == "1" and payload.get("reason") == "definition-defect"
print("PROBE-B OK specification.invalidated payload:")
print(json.dumps(payload, sort_keys=True, ensure_ascii=False))

print("ALL-PROBES-PASS")
