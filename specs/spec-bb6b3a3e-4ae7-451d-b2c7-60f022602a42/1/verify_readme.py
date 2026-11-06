"""T0 verification fixture (frozen): assert README.md contains required sections.

Environment: SIGNET_PLATFORM_REPO must point at the platform repository root.
Usage: python verify_readme.py <needle> [<needle> ...]
Exits 0 and prints {"ok": true} when README.md exists and every needle is found.
"""
import json
import os
import sys

needles = sys.argv[1:]
repo = os.environ.get("SIGNET_PLATFORM_REPO")
if not repo:
    print(json.dumps({"ok": False, "reason": "SIGNET_PLATFORM_REPO not set"}))
    sys.exit(1)
readme = os.path.join(repo, "README.md")
if not os.path.isfile(readme):
    print(json.dumps({"ok": False, "reason": "README.md missing"}))
    sys.exit(1)
with open(readme, encoding="utf-8") as handle:
    text = handle.read()
missing = [needle for needle in needles if needle not in text]
if missing:
    print(json.dumps({"ok": False, "missing": missing}))
    sys.exit(1)
print(json.dumps({"ok": True}))
