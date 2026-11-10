import json
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, base_url, create_user, login_cookie, state_repo, unique


def find_ready_task():
    tasks_dir = state_repo() / "tasks"
    for directory in sorted(tasks_dir.iterdir()):
        task_md = directory / "task.md"
        if not task_md.is_file():
            continue
        text = task_md.read_text(encoding="utf-8")
        try:
            end = text.index("\n---\n", 4)
            metadata = json.loads(text[4:end])
        except (ValueError, json.JSONDecodeError):
            continue
        if metadata.get("state") == "Ready":
            return directory.name
    return None


def main():
    checker = Checker()
    try:
        alias = unique("t5dc")
        create_user(alias)
        cookie = login_cookie(alias)
        task_id = find_ready_task()
        checker.expect(bool(task_id), "a Ready task exists in state repo")
        if not task_id:
            return checker.emit()
        request = urllib.request.Request(
            base_url() + f"/tasks/{task_id}",
            headers={"Cookie": cookie},
        )
        with urllib.request.urlopen(request, timeout=20) as response:
            html = response.read().decode("utf-8", "replace")
        checker.expect("派活" in html, "dispatch card heading present")
        checker.expect(task_id in html, "dispatch block carries the task id")
        checker.expect("aidev-agent" in html, "dispatch block mentions agent CLI/skill")
        checker.expect("push" in html.lower(), "dispatch block carries the no-push boundary")
    except Exception as error:
        checker.expect(False, f"exception: {error}")
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
