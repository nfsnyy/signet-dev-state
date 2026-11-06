import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_common import Checker, all_tasks, create_user, login_cookie, request, unique


def main():
    checker = Checker()
    try:
        alias = unique("t3pr")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, data = request("GET", "/api/project", cookie=cookie)
        checker.expect(status == 200, "GET /api/project with cookie", status)
        project = (data or {}).get("result") or data or {}
        for key in ("repo", "task_counts", "pending_verification", "recent_events", "commit"):
            checker.expect(key in project, f"project response missing '{key}'", sorted(project.keys()))

        counts = project.get("task_counts") or {}
        checker.expect(isinstance(counts, dict) and bool(counts), "task_counts is a non-empty dict", counts)
        total = sum(counts.values()) if isinstance(counts, dict) else -1
        actual = len(all_tasks())
        checker.expect(total == actual, "task_counts sum equals task directories", {"sum": total, "dirs": actual})
        checker.expect(isinstance(project.get("pending_verification"), list),
                       "pending_verification is a list", type(project.get("pending_verification")).__name__)
        checker.expect(isinstance(project.get("recent_events"), list) and bool(project.get("recent_events")),
                       "recent_events is a non-empty list", project.get("recent_events"))
        checker.expect(bool(project.get("commit")), "commit identifier present", project.get("commit"))
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
