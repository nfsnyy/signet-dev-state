import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, run_cli, create_user, unique, PASSWORD

CHOICES = re.compile(r"\{([^{}]+)\}")
REQUIRED = {"create-user", "disable-user", "reset-password", "list-users"}


def main():
    checker = Checker()
    try:
        result = run_cli("aidev-admin.py", ["--help"])
        checker.expect(result.returncode == 0, "aidev-admin.py --help exits 0", result.returncode)
        verbs = set()
        for match in CHOICES.findall(result.stdout or ""):
            for item in match.split(","):
                item = item.strip()
                if item and re.fullmatch(r"[a-z0-9-]+", item):
                    verbs.add(item)
        missing = sorted(REQUIRED - verbs)
        checker.expect(not missing, "admin verbs missing", missing)

        alias = unique("t2audit")
        create_user(alias)
        audit_file = Path.home() / ".signet" / "service-audit.jsonl"
        checker.expect(audit_file.is_file(), "service-audit.jsonl exists after create-user", str(audit_file))
        if audit_file.is_file():
            lines = audit_file.read_text(encoding="utf-8").splitlines()
            matched = [line for line in lines if alias in line]
            checker.expect(bool(matched), "audit log records the created user", alias)
    except RuntimeError as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
