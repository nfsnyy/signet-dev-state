"""AC-05：双 skill 同步落地——operator skill §7.10 前向引用句改写为落定口径、
agent skill 自验/收尾面新增分层口径条款；平台防漂移用例
（tests/test_operator_skill.py、tests/test_skill.py）同步新增并归快速层。

规格目标红：基线无上述锚（红理由=缺失能力本身）。
"""

import sys
import time

from case_t26_common import fixture_fail, platform_root, report

OPERATOR_SKILL = "skills/aidev-operator/SKILL.md"
AGENT_SKILL = "skills/aidev-agent/SKILL.md"
OPERATOR_DRIFT_TEST = "tests/test_operator_skill.py"
AGENT_DRIFT_TEST = "tests/test_skill.py"

SHARED_ANCHORS = (
    "快速层全绿 + 集成层影响面关联子集",
    "定时/发布/重大核心变更",
)
AGENT_ONLY_ANCHORS = ("除非卡面另有钉名",)
OPERATOR_FORBIDDEN = ("随 #54 立项后修订三件套编写规范",)
DRIFT_TEST_ANCHOR = "layering_wording"


def main():
    started = time.monotonic()
    failures = []

    checked = {}
    for label, rel in (
        ("operator_skill", OPERATOR_SKILL),
        ("agent_skill", AGENT_SKILL),
        ("operator_drift_test", OPERATOR_DRIFT_TEST),
        ("agent_drift_test", AGENT_DRIFT_TEST),
    ):
        path = platform_root() / rel
        if not path.is_file():
            return fixture_fail(started, f"同步面文件缺失: {rel}")
        checked[label] = path.read_text(encoding="utf-8")

    for anchor in SHARED_ANCHORS:
        for label in ("operator_skill", "agent_skill"):
            if anchor not in checked[label]:
                failures.append(f"{label} 缺分层口径锚: {anchor}")
    for anchor in AGENT_ONLY_ANCHORS:
        if anchor not in checked["agent_skill"]:
            failures.append(f"agent_skill 缺自验纪律锚: {anchor}")
    for anchor in OPERATOR_FORBIDDEN:
        if anchor in checked["operator_skill"]:
            failures.append(f"operator_skill 仍含已落定前向引用句: {anchor}")
    for label in ("operator_drift_test", "agent_drift_test"):
        if DRIFT_TEST_ANCHOR not in checked[label]:
            failures.append(f"{label} 缺防漂移用例锚: {DRIFT_TEST_ANCHOR}")

    return report(not failures, failures, started, extra={
        "checked": sorted(checked),
    })


if __name__ == "__main__":
    sys.exit(main())
