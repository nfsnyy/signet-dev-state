"""T0 verification fixture (frozen): README must not contain credential patterns.

Environment: SIGNET_PLATFORM_REPO must point at the platform repository root.
"""
import json
import os
import sys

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
patterns = ["github_pat_", "ghp_", "BEGIN PRIVATE KEY", "-----BEGIN"]
hits = [pattern for pattern in patterns if pattern in text]
if hits:
    print(json.dumps({"ok": False, "hits": hits}))
    sys.exit(1)
print(json.dumps({"ok": True}))
