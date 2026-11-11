"""case-api-stable：账本与 snapshot 事件结构零变更。

临时仓写入已知 events.jsonl：recent_events 字段集不得缺改造前字段；
snapshot 新增 task_titles 不得破坏既有键。
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1")
from events_fixture import FIXTURE_EVENTS, TASK  # noqa: E402
from aidev import readmodel  # noqa: E402

EXPECTED_EVENT_FIELDS = {"event_id", "event_type", "actor", "on_behalf_of", "before",
                         "after", "payload", "task_id", "project_id", "proposal_id",
                         "timestamp"}
EXPECTED_SNAPSHOT_KEYS = {"repo", "project", "task_counts", "task_total",
                          "pending_verification", "recent_events", "commit"}

with tempfile.TemporaryDirectory(prefix="t7-api-stable-") as tmp:
    root = Path(tmp)
    (root / "events").mkdir()
    with open(root / "events" / "events.jsonl", "w", encoding="utf-8") as handle:
        for event in FIXTURE_EVENTS:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
    (root / "tasks").mkdir()
    # project_snapshot 的 commit 键取 git HEAD：临时仓须先 init 并落一个空提交。
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    subprocess.run(["git", "-C", str(root), "-c", "user.email=case@t7.local",
                    "-c", "user.name=case-t7", "commit", "-q", "--allow-empty",
                    "-m", "init"], check=True)

    events = readmodel.recent_events(root, limit=50)
    snapshot = readmodel.project_snapshot(root)

failures = []
for event in events:
    missing = EXPECTED_EVENT_FIELDS - set(event)
    if missing:
        failures.append(f"{event.get('event_type')}: 缺字段 {sorted(missing)}")

missing_snapshot = EXPECTED_SNAPSHOT_KEYS - set(snapshot)
if missing_snapshot:
    failures.append(f"snapshot 缺既有键: {sorted(missing_snapshot)}")
titles = snapshot.get("task_titles")
if titles is not None and not isinstance(titles, dict):
    failures.append("task_titles 必须是 dict（允许缺省，不得破坏结构）")

if failures:
    print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
    sys.exit(1)
print(json.dumps({"ok": True, "events": len(events)}, ensure_ascii=False))
