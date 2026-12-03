# -*- coding: utf-8 -*-
"""case-operator-manual-resync：operator手册.md 以 operator skill 为准重同步（REQ-12②，#95）。

三处钉名漂移（派活卡 §范围-2）+ 权威声明保留：
  ① 「建 agent-tN 账号 + 收官 disable」旧纪律退役（凭票零登录 sigt 单轨取代）；
  ② mint_sigt 本地重铸指引退役，改指 sigt-reissue（跨机不可用问题）；
  ③ 硬编码平台仓绝对路径（C:/myFolder/...）清除，示例 OS 中性；
  ④ 手册头部「权威以 skill 为准」声明保留。
现行基线三处漂移全在场（红态根因），本批重同步后转绿。
"""
import sys
from pathlib import Path

from t37_probe import PLATFORM, settle


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    manual = Path(PLATFORM) / "doc" / "operator手册.md"
    if not manual.is_file():
        print('{"ok": false, "stage": "fixture", "failures": ["doc/operator手册.md 缺失"]}')
        sys.exit(1)
    text = manual.read_text(encoding="utf-8")

    # ④ 权威声明保留（头部「以 skill 为准」）
    if "skills/aidev-operator/SKILL.md" not in text:
        failures.append("权威声明缺席：头部应指 skills/aidev-operator/SKILL.md 为权威版本")
    if "以 skill 为准" not in text:
        failures.append("权威声明缺席：「与 skill 冲突时以 skill 为准」语义句不在场")

    # ① agent-tN 建号旧纪律退役
    if "agent-tN" in text:
        failures.append("旧纪律未退役：手册仍含「agent-tN」建号/停用指引（凭票零登录 sigt 单轨已取代）")

    # ② 本地重铸指引退役、改指 sigt-reissue
    if "mint_sigt" in text:
        failures.append("旧指引未退役：手册仍含 mint_sigt 本地重铸段（应改指 sigt-reissue）")
    if "sigt-reissue" not in text:
        failures.append("新指引缺席：手册应含 sigt-reissue 重铸口径")

    # ③ 硬编码平台仓路径清除（OS 中性）
    for literal in ("C:/myFolder", "C:\\myFolder", "myFolder"):
        if literal in text:
            failures.append(f"硬编码路径未清除：手册仍含 {literal!r}（示例应 OS 中性，如 <平台仓> 占位）")
            break

    settle(failures)


if __name__ == "__main__":
    main()
