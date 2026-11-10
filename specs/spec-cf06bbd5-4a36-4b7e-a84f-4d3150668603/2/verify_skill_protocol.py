import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, repo_root

REQUIRED_PHRASES = ("handoff", "status")


def main():
    checker = Checker()
    skill = repo_root() / "skills" / "aidev-agent" / "SKILL.md"
    checker.expect(skill.is_file(), "SKILL.md exists", str(skill))
    if not skill.is_file():
        return checker.emit()

    text = skill.read_text(encoding="utf-8")
    lowered = text.lower()
    for phrase in REQUIRED_PHRASES:
        checker.expect(phrase in lowered, f"SKILL.md mentions '{phrase}'", None)
    for token in ("claim", "--handoff"):
        checker.expect(token in text, f"SKILL.md documents '{token}'", None)
    discipline = any(k in text for k in ("凭据纪律", "不外发", "operator 动词"))
    checker.expect(discipline, "SKILL.md carries credential discipline", None)
    cycle = any(k in text for k in ("每轮", "被拒", "读 log", "read log"))
    checker.expect(cycle, "SKILL.md carries per-round status / rejected-read-log rule", None)

    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    result = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_skill"],
        cwd=repo_root(),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=50,
        check=False,
    )
    tail = "\n".join(((result.stdout or "") + (result.stderr or "")).splitlines()[-3:])
    checker.expect(result.returncode == 0, "test_skill drift-guard suite green after T5 skill update", tail)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
