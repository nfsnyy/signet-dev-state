import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, repo_root


def main():
    checker = Checker()
    design = repo_root().parent.parent / "doc" / "迭代3-平台产品化设计.md"
    if not design.is_file():
        alt = Path(r"C:/myFolder/dsh/ai-registry/辅助开发平台/doc/迭代3-平台产品化设计.md")
        design = alt if alt.is_file() else design
    checker.expect(design.is_file(), "design document exists", str(design))
    if not design.is_file():
        return checker.emit()

    text = design.read_text(encoding="utf-8")
    checker.expect("v0.9" in text, "change history has v0.9 entry", None)
    checker.expect("债务" in text, "debt section present", None)
    for token in ("请求队列", "验收能力令牌", "主动通知"):
        checker.expect(token in text, f"debt list mentions {token}", None)
    eliminated = ("已解决" in text) or ("已消除" in text) or ("（v0.8" in text)
    checker.expect(eliminated, "eliminated debts marked", None)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
