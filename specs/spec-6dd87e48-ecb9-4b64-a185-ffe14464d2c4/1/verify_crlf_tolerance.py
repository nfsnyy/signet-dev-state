import json
import subprocess
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, request, state_repo

TEMPLATE = """---
{
  "created_at": "2026-11-10T00:00:00.000Z",
  "lease": null,
  "owner": "nfsnyy",
  "requirement": "iteration-3-platform",
  "state": "Ready",
  "title": "crlf tolerance fixture",
  "updated_at": "2026-11-10T00:00:00.000Z"
}
---

# crlf tolerance fixture

body line.
"""


def git(repo, *args):
    result = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=signet-t6", "-c", "user.email=t6@fixture.local",
         "-c", "core.autocrlf=false", *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: " + (result.stderr or "")[-300:])
    return result


def main():
    checker = Checker()
    task_id = str(uuid.uuid4())
    repo = state_repo()
    task_dir = repo / "tasks" / task_id
    task_dir.mkdir(parents=True, exist_ok=True)
    crlf_content = TEMPLATE.replace("\n", "\r\n")
    (task_dir / "task.md").write_bytes(crlf_content.encode("utf-8"))
    git(repo, "add", f"tasks/{task_id}/task.md")
    git(repo, "commit", "-m", f"crlf fixture {task_id}")
    # 不落盘推送：编排副作用留在可弃置克隆本地提交，服务端 fetch 不影响本地超前提交
    status, _, data = request("GET", f"/api/tasks/{task_id}")
    checker.expect(status == 200 and (data or {}).get("ok"), "CRLF task detail should parse (200)", f"{status} {data}")
    status2, _, data2 = request("GET", f"/api/tasks/{task_id}/status")
    checker.expect(status2 == 200 and (data2 or {}).get("ok"), "CRLF task status should parse (200)", f"{status2} {data2}")
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
