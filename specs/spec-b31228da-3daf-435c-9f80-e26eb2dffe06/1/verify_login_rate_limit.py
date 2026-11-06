import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, create_user, request, unique


def main():
    checker = Checker()
    statuses = []
    try:
        alias = unique("t2rate")
        create_user(alias)
        for attempt in range(6):
            status, _, _ = request("POST", "/api/login", body={"user": alias, "password": f"bad-{attempt}"})
            statuses.append(status)
        checker.expect(statuses[0] == 401, "first failures give 401", statuses)
        checker.expect(statuses[-1] == 429, "6th consecutive failure gives 429", statuses)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit(statuses=statuses)


if __name__ == "__main__":
    sys.exit(main())
