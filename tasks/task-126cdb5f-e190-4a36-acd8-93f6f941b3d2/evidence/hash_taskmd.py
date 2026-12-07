# -*- coding: utf-8 -*-
"""T41 入场取证：权威账本 task.md frontmatter 损坏的单字节判因与最小修复方案验证。

只读：打印各形态 sha256 与解析结果，不写任何文件。
"""
import hashlib
import json
import pathlib
import subprocess
import sys

TASK_ID = "task-126cdb5f-e190-4a36-acd8-93f6f941b3d2"
REPO = pathlib.Path("C:/myFolder/dsh/ai-registry/辅助开发平台/signet-dev-state")
REL = f"tasks/{TASK_ID}/task.md"

sys.path.insert(0, "C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1")
from aidev import taskfile  # noqa: E402

work = (REPO / REL).read_bytes()
print("worktree == HEAD blob:", hashlib.sha256(work).hexdigest())

for rev in ("a7d9b77", "70e90fc", "57fb49b"):
    blob = subprocess.run(["git", "cat-file", "-p", f"{rev}:{REL}"],
                          cwd=str(REPO), capture_output=True).stdout
    try:
        taskfile.loads(blob)
        verdict = "parses OK"
    except Exception as exc:  # noqa: BLE001
        verdict = f"REJECTED {exc}"
    print(f"{rev} len={len(blob)} head={blob[:6]!r} {verdict}")

fixed = b"---\n" + work[3:]
print("proposed repair = insert single 0x0A at offset 3")
print("repaired sha256:", hashlib.sha256(fixed).hexdigest(), "len", len(fixed))
meta, body = taskfile.loads(fixed)
print("repaired parses OK | state=%s spec_pin=%s lease_by=%s req_items=%s code_class=%s"
      % (meta["state"], meta["spec_pin"], (meta["lease"] or {}).get("claimed_by"),
         meta["req_items"], meta.get("code_class")))
canonical = taskfile.dumps(meta, body)
print("byte-identical to platform canonical dumps():", canonical == fixed)
print("body unchanged by repair:", body.encode("utf-8") == work[790 + 5:])
print("frontmatter json (repaired):")
print(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=2))
