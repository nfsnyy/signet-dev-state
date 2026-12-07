# -*- coding: utf-8 -*-
"""读 T40 起草轮事件链（确认 draft→submit→freeze 的既有顺序，不靠推测）。"""
import json
import pathlib
import subprocess
import sys

ITER = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1")
REPO = "project-e26e57cf-a3cb-4bdc-b773-b19940863d32"

result = subprocess.run(
    [sys.executable, "-X", "utf8", str(ITER / "aidev-agent.py"), "log",
     "--repo", REPO, "--task-id", "task-aeb12352-1aaf-46a1-b708-b1aa0064143c"],
    cwd=str(ITER), capture_output=True, text=True, encoding="utf-8", timeout=120)
document = json.loads(result.stdout)
for event in document["result"]["events"]:
    print("%-26s %-13s -> %-13s actor=%-10s obo=%s"
          % (event["event_type"], event.get("before"), event.get("after"),
             event.get("actor"), event.get("on_behalf_of")))
