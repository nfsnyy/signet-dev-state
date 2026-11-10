import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t5_common import Checker, repo_root

KEYWORDS = [
    "返场",
    "自验环境",
    "可弃置克隆",
    "C:/",
    "收尾",
    "hints.md",
    "handoff.md",
    "hints-proposal",
    "enhancement",
    "重 claim",
    "operator sync",
]


def main():
    checker = Checker()
    skill = repo_root() / "skills" / "aidev-agent" / "SKILL.md"
    checker.expect(skill.is_file(), "SKILL.md exists", str(skill))
    if not skill.is_file():
        return checker.emit()
    text = skill.read_text(encoding="utf-8")
    for keyword in KEYWORDS:
        checker.expect(keyword in text, f"SKILL.md missing keyword: {keyword}")
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
