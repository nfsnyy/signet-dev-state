import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import (
    Checker, claim_with_sigt, cli_login, create_user, fresh_home,
    ready_task, task_events, unique,
)

RID = "iteration-3-platform"


def main():
    checker = Checker()
    assets = []
    try:
        alias = unique("t5pk")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        task_id, sigt = ready_task(token, unique("t5pkg"), requirement=RID)

        status, data = claim_with_sigt(task_id, sigt)
        checker.expect(status == 200 and (data or {}).get("ok"), "sigt re-claim succeeds", status)
        package = ((data or {}).get("result") or {}).get("package") or {}
        checker.expect(bool(package), "response carries task package", sorted(((data or {}).get("result") or {}).keys()))

        checker.expect(bool(package.get("task_md")), "package has task_md", sorted(package.keys()))
        card = package.get("acceptance_card") or {}
        checker.expect(bool(card.get("title")), "package has pinned acceptance card", sorted(card.keys())[:6])
        checker.expect(bool(package.get("requirement_body")), "package has requirement body", None)
        body = package.get("requirement_body") or ""
        checker.expect("平台产品化" in body or "把已验证的 MVP" in body, "requirement body is the real document text", body[:60])
        checker.expect("inbox" in package, "inbox field present", sorted(package.keys()))
        checker.expect(bool(package.get("lease_expires_at")), "lease_expires_at present", package.get("lease_expires_at"))

        assets = package.get("assets") or []
        checker.expect(bool(assets), "assets manifest non-empty", sorted(package.keys()))
        for asset in assets:
            checker.expect(bool(asset.get("name")) and bool(asset.get("sha256")), "asset entry has name+sha256", asset)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit(assets=len(assets))


if __name__ == "__main__":
    sys.exit(main())
