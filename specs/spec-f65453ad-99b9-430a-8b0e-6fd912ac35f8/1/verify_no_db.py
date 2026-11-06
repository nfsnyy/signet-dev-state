import json
import os
import re
import sys
from pathlib import Path

DB_PATTERNS = re.compile(
    r"\b(sqlite3|sqlalchemy|sqlmodel|alembic|pymongo|motor|psycopg2?|pymysql|"
    r"mysql-connector|redis|peewee|dataset|tinydb|cassandra|scylla|"
    r"clickhouse|elasticsearch|opensearch)\b",
    re.IGNORECASE,
)
IMPORT_LINE = re.compile(r"^\s*(?:from|import)\s+\S")


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    hits = []
    web = repo / "aidev" / "web"
    if not web.is_dir():
        print(json.dumps({"ok": False, "reason": "aidev/web/ missing"}, ensure_ascii=True))
        return 1
    for path in sorted(web.rglob("*.py")):
        for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if IMPORT_LINE.match(line) and DB_PATTERNS.search(line):
                hits.append(f"aidev/web/{path.relative_to(web).as_posix()}:{lineno}: {line.strip()}")
    requirements = repo / "requirements.txt"
    if not requirements.is_file():
        hits.append("requirements.txt missing at repository root")
    else:
        for lineno, line in enumerate(requirements.read_text(encoding="utf-8").splitlines(), start=1):
            stripped = line.split("#")[0].strip()
            if stripped and DB_PATTERNS.search(stripped):
                hits.append(f"requirements.txt:{lineno}: {stripped}")
    if hits:
        print(json.dumps({"ok": False, "hits": hits}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "checked": "aidev/web + requirements.txt"}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
