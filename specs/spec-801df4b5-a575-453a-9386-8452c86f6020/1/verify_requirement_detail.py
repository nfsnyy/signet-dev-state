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
        alias = unique("t3rd")
        create_user(alias)
        cookie = login_cookie(alias)

        text = requirement_file(RID).read_text(encoding="utf-8")
        fields, _ = parse_yaml_frontmatter(text)
        marker = "\n---\n"
        end_index = text.find(marker, 4)
        checker.expect(end_index > 0, "frontmatter end marker found", None)
        expected_body = text[end_index + len(marker):]

        status, _, data = request("GET", f"/api/requirements/{RID}", cookie=cookie)
        checker.expect(status == 200, "GET requirement detail with cookie", status)
        detail = (data or {}).get("result") or data or {}
        checker.expect(detail.get("body") == expected_body, "body equals raw file slice after frontmatter (exact)",
                       {"api_len": len(str(detail.get("body"))), "file_len": len(expected_body)})
        for key in ("title", "status", "priority", "owner"):
            checker.expect(detail.get(key) == fields.get(key), f"detail {key} matches frontmatter",
                           {"api": detail.get(key), "file": fields.get(key)})

        matched = tasks_by_requirement(RID)
        api_tasks = detail.get("tasks") or []
        api_ids = sorted(item.get("task_id") if isinstance(item, dict) else item for item in api_tasks)
        checker.expect(api_ids == sorted(matched.keys()), "reverse-lookup task set equals filesystem",
                       {"api": api_ids, "fs": sorted(matched.keys())})
        done = sum(1 for meta in matched.values() if meta.get("state") == "Done")
        denominator = sum(1 for meta in matched.values() if meta.get("state") != "Void")
        expected = (done / denominator) if denominator else 0
        checker.expect(abs(detail.get("progress", -1) - expected) < 1e-9, "progress == Done / (total - Void)",
                       {"api": detail.get("progress"), "expected": expected})
    except (RuntimeError, ValueError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
