"""case-doc-sync：AC-11——落地同步修订清单（四文档 + 护栏测试）。

锚点（实现修订后必须满足，全部基于平台仓工作副本 SIGNET_PLATFORM_REPO 定位）：
  · skills/aidev-operator/SKILL.md：旧单机假设声明消失（"单机假设声明（api-remote-ready 落地前）"
    与 "仅当 CLI 与服务同机" 不得出现）；新远程就绪表述落地（"repo 逻辑 id" 出现）；
    freeze 命令模板换新（"freeze --repo <状态仓> --task-id" 与 "CWD 必须在 contract/ 上级" 不得出现；
    "card_sha256" 出现——内容上传摘要校验写进模板）。
  · tests/test_operator_skill.py：python -m unittest tests.test_operator_skill 全绿（护栏同步更新）。
  · doc/operator手册.md：命令模板同步（"freeze --repo <状态仓>" 不得出现；"card_sha256" 出现）。
  · doc/三件套编写规范.md：用例编写条款落地（"SIGNET_PLATFORM_REPO" 与 "禁止硬编码绝对路径" 同时出现）。
起草态：四文档未改 → 旧锚俱在、新锚尽缺（红=目标）。
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import Checker, platform_root


def main():
    checker = Checker()
    root = platform_root()
    skill = (root / "skills" / "aidev-operator" / "SKILL.md").read_text(encoding="utf-8")
    manual = (root / "doc" / "operator手册.md").read_text(encoding="utf-8")
    norms = (root / "doc" / "三件套编写规范.md").read_text(encoding="utf-8")

    for marker in ("单机假设声明（api-remote-ready 落地前）", "仅当 CLI 与服务同机",
                   "freeze --repo <状态仓> --task-id", "CWD 必须在 contract/ 上级"):
        checker.expect(marker not in skill, f"SKILL.md 旧锚应消失: {marker}", None)
    for marker in ("repo 逻辑 id", "card_sha256"):
        checker.expect(marker in skill, f"SKILL.md 新锚应出现: {marker}", None)

    checker.expect("freeze --repo <状态仓>" not in manual, "operator手册.md freeze 旧模板应消失", None)
    checker.expect("card_sha256" in manual, "operator手册.md 应含 card_sha256 新模板锚", None)

    checker.expect("SIGNET_PLATFORM_REPO" in norms and "禁止硬编码绝对路径" in norms,
                   "三件套编写规范.md 应含 env 取值条款与禁止硬编码锚", None)

    result = subprocess.run(
        [sys.executable, "-m", "unittest", "tests.test_operator_skill"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=120, cwd=str(root),
    )
    checker.expect(result.returncode == 0,
                   f"test_operator_skill 应全绿: {(result.stderr or result.stdout)[-300:]}",
                   result.returncode)
    try:
        summary = (result.stderr or result.stdout).strip().splitlines()[-1]
        checker.expect("OK" in summary, f"unittest 汇总应含 OK，实际 {summary}", summary)
    except IndexError:
        checker.expect(False, "unittest 无输出")
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
