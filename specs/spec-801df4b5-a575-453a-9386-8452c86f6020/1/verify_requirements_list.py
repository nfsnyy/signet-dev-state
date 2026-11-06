import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t3_common import (
    Checker, create_user, login_cookie, parse_yaml_frontmatter,
    requirement_file, request, tasks_by_requirement, unique,
)

RID = "iteration-3-platform"


def main():
    checker = Checker()
    try:
        alias = unique("t3rl")
        create_user(alias)
        cookie = login_cookie(alias)

        status, _, data = request("GET", "/api/requirements", cookie=cookie)
        checker.expect(status == 200, "GET /api/requirements with cookie", status)
        result = (data or {}).get("result") or data or {}
        items = result if isinstance(result, list) else result.get("requirements") or result.get("items") or []
        checker.expect(isinstance(items, list) and bool(items), "requirements list non-empty", type(items).__name__)

        entry = next((item for item in items if item.get("requirement_id") == RID), None)
        checker.expect(entry is not None, f"list contains {RID}", [i.get("requirement_id") for i in items][:5])
        if entry:
            fields, _ = parse_yaml_frontmatter(requirement_file(RID).read_text(encoding="utf-8"))
            for key in ("title", "status", "priority", "owner"):
                checker.expect(entry.get(key) == fields.get(key), f"{RID} {key} matches file frontmatter",
                               {"api": entry.get(key), "file": fields.get(key)})
            progress = entry.get("progress")
            checker.expect(isinstance(progress, (int, float)) and 0 <= progress <= 1, "progress within 0..1", progress)
            matched = tasks_by_requirement(RID)
            counter = entry.get("task_count", entry.get("tasks"))
            checker.expect(counter == len(matched), "task count equals reverse-lookup",
                           {"api": counter, "actual": len(matched)})
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
