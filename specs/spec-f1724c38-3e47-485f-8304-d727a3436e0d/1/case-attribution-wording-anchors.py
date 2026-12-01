"""AC-03（must）：归因与 repo 口径措辞（#68①② + #70）。

静态锚：
- operator SKILL.md 在场：需求动词/活动项目/project_id（§3 需求动词显式钉 repo 提示）。
- agent SKILL.md 在场：缺省回落/登录缓存身份/显式传/执行者标签/逻辑 project_id/
  repo.invalid_identifier（§1.1 归因改写 + 动词表 log/status 注）；
  缺席：「覆盖请求体中的」（旧 §1.1 措辞）、「填任务 owner」（旧 §2-5 措辞）。
基线红=新措辞缺席且旧措辞在场；修后绿。
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t31_common import (  # noqa: E402
    assert_tokens, fixture_fail, read_platform_text, report,
)

CASE = "case-attribution-wording-anchors"
OPERATOR = "skills/aidev-operator/SKILL.md"
AGENT = "skills/aidev-agent/SKILL.md"

OPERATOR_PRESENT = ["需求动词", "活动项目", "project_id"]
AGENT_PRESENT = ["缺省回落", "登录缓存身份", "显式传", "执行者标签",
                 "逻辑 project_id", "repo.invalid_identifier"]
AGENT_ABSENT = ["覆盖请求体中的", "填任务 owner"]


def main():
    started = time.monotonic()
    failures = []
    try:
        operator_text = read_platform_text(OPERATOR)
        agent_text = read_platform_text(AGENT)
    except Exception as error:
        return fixture_fail(f"读取 skill 文件失败：{error!r}", started, CASE)
    assert_tokens(operator_text, OPERATOR_PRESENT, [], "operator SKILL.md", failures)
    assert_tokens(agent_text, AGENT_PRESENT, AGENT_ABSENT, "agent SKILL.md", failures)
    return report(not failures, failures, started, CASE)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        print(__import__("json").dumps(
            {"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture",
             "case": CASE}, ensure_ascii=False))
        sys.exit(1)
