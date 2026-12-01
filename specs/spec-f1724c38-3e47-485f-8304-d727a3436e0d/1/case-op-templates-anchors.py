"""AC-01（must）：operator skill command-templates 三节改写 + :42 注记（#65 + T30 追加①）。

静态锚（skills/aidev-operator/references/command-templates.md）：
- 在场：签发节 body 身份键 {"on_behalf_of"、首派引导（首派/handoff_token/无尾换行/
  handoff-inspect 实测）、sigt 重铸节逻辑 project_id 口径与 CLI 首选 sigt-reissue、
  verify 模板 #72 修门退役注记（#72/过渡纪律退役）。
- 缺席：旧 body '{"actor":"nfsnyy"}'、旧 mint 形态 ensure_repository('<状态仓>')。
基线红=现行文本即债务本体（#65①②③、T30 追加①）；修后绿。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import (  # noqa: E402
    assert_tokens, fixture_fail, read_platform_text, report,
)

CASE = "case-op-templates-anchors"
TARGET = "skills/aidev-operator/references/command-templates.md"

PRESENT = [
    '{"on_behalf_of"',
    "首派",
    "handoff_token",
    "无尾换行",
    "handoff-inspect",
    "sigt-reissue",
    "逻辑 project_id",
    "#72",
    "过渡纪律退役",
]
ABSENT = [
    '{"actor":"nfsnyy"}',
    "ensure_repository('<状态仓>')",
]


def main():
    started = time.monotonic()
    failures = []
    try:
        text = read_platform_text(TARGET)
    except Exception as error:
        return fixture_fail(f"读取 {TARGET} 失败：{error!r}", started, CASE)
    assert_tokens(text, PRESENT, ABSENT, "command-templates.md", failures)
    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture",
             "case": CASE}, ensure_ascii=False))
        sys.exit(1)
