"""AC-02（must）：组卡「人审账号面规划」双落点 + 派活卡 $(cat) 统一（#67/#73 + #75 模板侧）。

静态锚：
- skills/aidev-operator/references/dispatch-card.md 在场：人审账号面规划、$(cat、
  submit 归因、verifier、confirmed_by；缺席：旧占位形态 `claim --handoff <sigt>`。
- skills/aidev-operator/SKILL.md §6 组卡节在场：人审账号面规划。
基线红=条目与形态缺席；修后绿。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import (  # noqa: E402
    assert_tokens, fixture_fail, read_platform_text, report,
)

CASE = "case-dispatch-card-anchors"
CARD = "skills/aidev-operator/references/dispatch-card.md"
SKILL = "skills/aidev-operator/SKILL.md"

CARD_PRESENT = ["人审账号面规划", "$(cat", "submit 归因", "verifier", "confirmed_by"]
CARD_ABSENT = ["claim --handoff <sigt>"]
SKILL_PRESENT = ["人审账号面规划"]


def main():
    started = time.monotonic()
    failures = []
    try:
        card_text = read_platform_text(CARD)
        skill_text = read_platform_text(SKILL)
    except Exception as error:
        return fixture_fail(f"读取 skill 文件失败：{error!r}", started, CASE)
    assert_tokens(card_text, CARD_PRESENT, CARD_ABSENT, "dispatch-card.md", failures)
    assert_tokens(skill_text, SKILL_PRESENT, [], "SKILL.md(§6)", failures)
    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture",
             "case": CASE}, ensure_ascii=False))
        sys.exit(1)
