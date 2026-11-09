import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t4_common import Checker, cli_login, create_user, fresh_home, implemented_task, login_cookie, request, unique

CARD_TITLE = "验收卡"


def page_of(body):
    if isinstance(body, dict):
        return str(body.get("raw") or body)
    return str(body)


def main():
    checker = Checker()
    try:
        alias = unique("t4cr")
        create_user(alias)
        cookie = login_cookie(alias)
        token = cli_login(alias, fresh_home())
        task_id = implemented_task(token, unique("t4card"))

        status, _, data = request("GET", f"/api/tasks/{task_id}", cookie=cookie)
        checker.expect(status == 200, "implemented task detail", status)
        detail = (data or {}).get("result") or data or {}
        card = detail.get("card") or detail.get("acceptance_card") or {}
        checker.expect(bool(card), "detail carries the pinned acceptance card", sorted(detail.keys()))
        if card:
            checker.expect(bool(card.get("title")), "card title present", sorted(card.keys())[:6])
            criteria = card.get("criteria") or []
            checker.expect(bool(criteria) and bool(criteria[0].get("text")), "card criteria text present",
                           len(criteria))
            if criteria:
                checker.expect(CARD_TITLE in (card.get("title") or "") or any(CARD_TITLE in c.get("criterion_id", "") + c.get("text", "") for c in criteria),
                               "card content mentions 验收卡", (card.get("title") or "")[:40])
        pin = detail.get("spec_pin") or {}
        checker.expect(str(pin.get("acceptance_card", {}).get("version", "")) != "", "pin version visible", pin.get("acceptance_card"))
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
