"""AC-04：三件套编写规范增补分层口径条款——机测案与验收卡禁止"全量回归"
无差别措辞，必写分层口径（默认=快速层全绿 + 集成层影响面关联子集；全量集成层
仅定时/发布/重大核心变更），并衔接 operator skill §7.10 基线+delta 适用条件。

规格目标红：基线无该条款（红理由=缺失能力本身）。
"""

import sys
import time

from case_t26_common import fixture_fail, platform_root, report

NORMS = "doc/三件套编写规范.md"

REQUIRED_ANCHORS = (
    "无差别",
    "快速层全绿 + 集成层影响面关联子集",
    "定时/发布/重大核心变更",
    "既有测试集跑绿",
)


def main():
    started = time.monotonic()
    path = platform_root() / NORMS
    if not path.is_file():
        return fixture_fail(started, f"规范文件缺失: {NORMS}")
    text = path.read_text(encoding="utf-8")
    failures = [
        f"规范缺分层口径锚: {anchor}"
        for anchor in REQUIRED_ANCHORS
        if anchor not in text
    ]
    return report(not failures, failures, started, extra={
        "norms": NORMS,
        "anchors": list(REQUIRED_ANCHORS),
    })


if __name__ == "__main__":
    sys.exit(main())
