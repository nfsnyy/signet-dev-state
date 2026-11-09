import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import (
    Checker, claim_with_sigt, cli_login, create_user, fresh_home,
    ready_task, request, sha256_bytes, unique,
)


def main():
    checker = Checker()
    assets = []
    try:
        alias = unique("t5dl")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5asset"))

        status, data = claim_with_sigt(task_id, sigt)
        checker.expect(status == 200, "re-claim for package", status)
        assets = (((data or {}).get("result") or {}).get("package") or {}).get("assets") or []
        checker.expect(bool(assets), "assets manifest non-empty", None)

        mismatches = []
        for asset in assets:
            name = asset.get("name")
            expected = asset.get("sha256")
            if not name or not expected:
                mismatches.append({"asset": asset, "issue": "missing name/sha256"})
                continue
            status, _, content = request("GET", f"/api/tasks/{task_id}/assets/{name}", sigt=sigt, raw=True)
            if status != 200:
                mismatches.append({"asset": name, "issue": f"download status {status}"})
                continue
            if sha256_bytes(content) != expected:
                mismatches.append({"asset": name, "issue": "sha256 mismatch"})
        checker.expect(not mismatches, "all assets downloadable with matching sha256", mismatches)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit(downloaded=len(assets))


if __name__ == "__main__":
    sys.exit(main())
