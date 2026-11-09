import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, all_task_dirs, create_user, login_cookie, request, unique


def main():
    checker = Checker()
    try:
        status, _, _ = request("GET", "/api/tasks")
        checker.expect(status == 401, "anonymous GET /api/tasks must be 401", status)

        alias = unique("t4bd")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, data = request("GET", "/api/tasks", cookie=cookie)
        checker.expect(status == 200, "GET /api/tasks with cookie", status)
        result = (data or {}).get("result") or data or {}
        items = result if isinstance(result, list) else result.get("tasks") or []
        checker.expect(isinstance(items, list), "tasks is a list", type(items).__name__)

        actual = all_task_dirs()
        checker.expect(len(items) == len(actual), "board size equals filesystem task count",
                       {"api": len(items), "fs": len(actual)})
        missing_fields = []
        for item in items:
            for key in ("task_id", "title", "state", "spec_pin", "lease", "updated_at"):
                if key not in item:
                    missing_fields.append(f"{item.get('task_id', '?')} missing {key}")
        checker.expect(not missing_fields, "task fields present", missing_fields[:5])
        sample = next((i for i in items if isinstance(i.get("spec_pin"), dict)), None)
        if sample:
            checker.expect("version" in sample["spec_pin"], "spec_pin carries version", sample["spec_pin"].keys())
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
