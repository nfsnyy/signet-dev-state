# -*- coding: utf-8 -*-
"""case-text-anchor-triad：REQ-2 三处文本互洽 + REQ-4 簿记面（双载体漂移锚，规格目标红）。

载体的单一事实源 = t41_probe.PARADIGM_ANCHORS / SPEC_LEGACY_ANCHORS / LAYERING_ANCHORS：
规范 §2.5、operator SKILL §7.12、agent SKILL 新条款必须共用同一批字面锚，
「规范说 A、skill 写 B」即红（#109 ③ 三处文本互洽的可机检形态）。

探针：
① 规范新增 §2.5：自证锚量纲 + 绝对全局计数钉=禁用反模式（写侧落点）+ 强制范围口径；
② operator SKILL §7 新增 §7.12 清单项：对账侧落点（禁用反模式 + 案集合对账动作）；
③ agent SKILL 新条款：回归自验口径（观察注记而非断言目标）；
④ 三载体互洽：共享锚逐件在三处字面在场，编号字面一致（§2.5 / §7.12 / #109）；
⑤ 既有锚零擦除：规范 §2.1 T39/T40 锚 + 双 skill 分层口径锚不回退；
⑥ REQ-4 簿记提案面：cases/hints-proposal-entries.md（被 contract 钉值的提案件）在场，
   含「计数钉换轨完成」条目、旧计数纪律条「换轨注记」，且编号锚与三载体一致
   （账本 hints.md/design 的实际写入归 operator，列 AC-07 人工核销）；
⑦ §15 #109 承载锚在场（design 文档现行即绿守护）。
"""
import sys
from pathlib import Path

from t41_probe import (LAYERING_ANCHORS, PARADIGM_ANCHORS, SPEC_LEGACY_ANCHORS, fail,
                       load_source, platform_repo, settle, state_repo)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    ledger = state_repo()
    spec = load_source(platform / "doc" / "三件套编写规范.md")
    operator_skill = load_source(platform / "skills" / "aidev-operator" / "SKILL.md")
    agent_skill = load_source(platform / "skills" / "aidev-agent" / "SKILL.md")

    # ① 规范 §2.5
    if "### 2.5" not in spec:
        fail("规范缺 §2.5 节（自证锚范式落点，REQ-2 指定位置：§2.4 之后、## 3. 之前）")
    for key in ("measure", "banned", "banned_verdict", "scope", "reconcile"):
        token = PARADIGM_ANCHORS[key]
        if token not in spec:
            fail("规范缺 §2.5 锚「%s」（探针①）" % token)
    if PARADIGM_ANCHORS["onward"] not in spec or PARADIGM_ANCHORS["no_backfill"] not in spec:
        fail("规范缺 §2.5 强制范围锚（%s / %s）——REQ-2③ 未成文"
             % (PARADIGM_ANCHORS["onward"], PARADIGM_ANCHORS["no_backfill"]))

    # ② operator SKILL §7.12（对账侧落点）
    if "7.12" not in operator_skill:
        fail("operator SKILL §7 未新增 §7.12 清单项（现 11 项，卡面指定 §7.12 起）")
    for key in ("banned", "banned_verdict", "scope"):
        token = PARADIGM_ANCHORS[key]
        if token not in operator_skill:
            fail("operator SKILL 缺对账侧锚「%s」——禁用反模式双落点缺一（REQ-2②）" % token)

    # ③ agent SKILL 条款
    for token in (PARADIGM_ANCHORS["banned"], "观察注记"):
        if token not in agent_skill:
            fail("agent SKILL 缺回归口径锚「%s」（REQ-2 agent 侧同步改写）" % token)

    # ④ 三载体互洽（逐锚三处齐在场；§15 编号一致）
    for key, token in PARADIGM_ANCHORS.items():
        faces = {"规范": token in spec, "operator": token in operator_skill,
                 "agent": token in agent_skill}
        if key in ("debt_ref", "section_ref", "mutual_exclusion"):
            if not all(faces.values()):
                bad = [name for name, hit in faces.items() if not hit]
                fail("共享锚「%s」（%s）在三载体缺席：%s——编号/措辞不一致"
                     % (token, key, ",".join(bad)))
    if PARADIGM_ANCHORS["debt_ref"] not in spec:
        fail("规范 §2.5 未引注 §15 #109（T40×T39 互斥案例引注，REQ-2②）")

    # ⑤ 既有锚零擦除
    for token in SPEC_LEGACY_ANCHORS:
        if token not in spec:
            fail("规范既有锚「%s」被擦除（REQ-2 T39/T40 既有锚零擦除约束）" % token)
    for token in LAYERING_ANCHORS:
        for name, text in (("operator", operator_skill), ("agent", agent_skill)):
            if token not in text:
                fail("双 skill 分层口径锚「%s」在 %s 侧缺席（§2.3 不回退）" % (token, name))

    # ⑥ REQ-4 簿记提案面（账本写入归 operator，本案核对提案面在场且与三载体互洽）
    proposal = Path(__file__).resolve().parent / "hints-proposal-entries.md"
    if not proposal.is_file():
        fail("⑥ 簿记提案件 cases/hints-proposal-entries.md 缺席（REQ-4 换轨口径无载体）")
    else:
        hints_proposal = load_source(proposal)
        if "计数钉换轨完成" not in hints_proposal:
            fail("⑥ 提案缺「计数钉换轨完成」口径条目（REQ-4）")
        if "换轨注记" not in hints_proposal:
            fail("⑥ 提案未给旧计数纪律条（:232 计数口径 / :249 全扫历史内嵌钉）"
                 "加「换轨注记」（REQ-4）")
        for token in ("§2.5", "§7.12", "#109"):
            if token not in hints_proposal:
                fail("⑥ 提案缺编号锚「%s」——与三载体编号一致性声明不互洽" % token)
        # REQ-6（返场并入）：分层锚纪律提案条必须在场
        for token in ("结果层（进 git 的测试）不得锚定出生层（workspaces 草稿）",
                      "过程层测试随便依赖工作区"):
            if token not in hints_proposal:
                fail("⑥ REQ-6 提案缺分层锚纪律条「%s」" % token)

    # ⑦ 设计稿 #109 承载锚（现行即绿守护）
    design = load_source(ledger / "design" / "迭代3-平台产品化设计.md")
    if "109. 计数钉方法论缺陷" not in design:
        fail("§15 #109 条目缺席（编号引用链断裂）")
    for token in ("自证锚", "绝对全局", "禁用反模式"):
        if token not in design:
            fail("§15 #109 缺口径锚「%s」——与三载体措辞不互洽" % token)

    settle()


if __name__ == "__main__":
    main()
