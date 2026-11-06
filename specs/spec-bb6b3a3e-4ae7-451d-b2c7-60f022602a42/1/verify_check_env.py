"""T0 verification fixture (frozen): run the delivered check_env.py both ways.

Environment: SIGNET_PLATFORM_REPO must point at the platform repository root.
Default mode: run check_env.py, expect exit 0 and the pinned JSON schema.
--negative mode: run with --require-version 99.99, expect non-zero exit and a reason field.
"""
import json
import os
import subprocess
import sys

repo = os.environ.get("SIGNET_PLATFORM_REPO")
if not repo:
    print(json.dumps({"ok": False, "reason": "SIGNET_PLATFORM_REPO not set"}))
    sys.exit(1)
script = os.path.join(repo, "scripts", "check_env.py")
if not os.path.isfile(script):
    print(json.dumps({"ok": False, "reason": "check_env.py missing"}))
    sys.exit(1)

negative = "--negative" in sys.argv
if negative:
    proc = subprocess.run(
        [sys.executable, script, "--require-version", "99.99"],
        capture_output=True, text=True, timeout=60,
    )
    try:
        data = json.loads(proc.stdout)
    except json.JSONDecodeError:
        print(json.dumps({"negative_ok": False, "stdout": proc.stdout[:200]}))
        sys.exit(1)
    ok = bool(proc.returncode != 0 and isinstance(data.get("reason"), str) and data["reason"])
    print(json.dumps({"negative_ok": ok, "exit_code": proc.returncode}))
    sys.exit(0 if ok else 1)

proc = subprocess.run([sys.executable, script], capture_output=True, text=True, timeout=60)
try:
    data = json.loads(proc.stdout)
except json.JSONDecodeError:
    print(json.dumps({"ok": False, "reason": "stdout not json", "stdout": proc.stdout[:200]}))
    sys.exit(1)
required = {"python", "git", "project_json"}
checks = data.get("checks", {})
ok = proc.returncode == 0 and data.get("ok") is True and required <= set(checks)
print(json.dumps({"ok": ok, "checks": checks}))
sys.exit(0 if ok else 1)
