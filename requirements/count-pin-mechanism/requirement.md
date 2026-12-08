---
requirement_id: count-pin-mechanism
title: 计数钉机制修复：退役绝对全局计数钉（T39/T40 两处）+ 自证锚新范式成文开钉（§15 #109）
status: confirmed
priority: P1
owner: nfsnyy
source: 走查反馈
created_at: 2026-12-07T05:56:55.969Z
updated_at: 2026-12-08T00:53:19.839Z
---

# 计数钉机制修复

## 背景

T40（task-aeb12352）验收实证：卡面 AC-06 钉「quick collect=47」与 T39 冻结案（spec-1d5032be case-conformance-signet-guard 探针④）钉「=38」在同一全局命令上互斥——满足 T40 判据必打红 T39 常驻案（enhancement bc223ae5、账本取证 count-pin-conflict.log 两态实跑）。普查 specs/ 共 11 个绝对全局计数钉件（26/34/38/47 各代值），根因=护栏量纲错位：意图防「漏交/偷换本规格用例」，却拿全仓用例总数当仪器——对「别的规格加案」必然敏感，每修一钉埋一钉（n 号任务背 n−1 笔返场）。

owner 2026-12-07 裁定三段式：本次先拆掉碍事的老钉；立项修机制；后续 task 按新范式开钉。T39 已 Done 不可 refreeze（REFREEZABLE_STATES 排除终态），拆钉一律走 wrapper/常驻面退役，**不动任何已冻结案体**。

## 目标

quick 层恢复「无跨规格互斥常驻红」的稳定基线，并以「自证锚」范式替换「绝对全局等值钉」，自下一个新冻结契约起生效；防漏交/防偷换的原意由案数+案体哈希集合承接，不再依赖全仓计数。

## 边界

- 已 close 任务的休眠钉不回填（留档，随其自然触改时机换轨，§24③ 惯例）。
- T40 AC-06 的 47 钉案体与九案本体零触碰（冻结件纪律）；其在 quick 层的常驻 wrapper 是唯一退役面之一。
- §15 #106 环境敏感红（askpass 案 sh PATH 依赖）不并入本案，各走各批。
- freeze 期机械门（拒收新式绝对钉）若需增补另行裁定，本案只成交付判据可机检的范式与锚。

## 判据条目

- REQ-1：碍事老钉退役：两处全局计数钉的 quick 层常驻面退出快速层——① T39 wrapper tests/test_conformance_signet_guard.py（探针④钉=38）；② T40 wrapper tests/test_t40_zero_specialization_guard.py（案体钉=47）。退役形态=删除或移出 quick 层，二选一由三件套定，但必须留可追溯退役注记（引用 §15 #109，含「案体钉值过期、防漏交职能由自证锚承接」语义）；两案体在各自 specs/ 冻结目录零触碰；退役后 `python -m tests.run quick` 在声明字面环境下全绿（含 #106 处置注记或 Git Bash 口径声明，二者择一钉死），且既有 45 案其余各案零回归。
- REQ-2：自证锚新范式成文（开钉依据）：`doc/三件套编写规范.md` 与 operator skill §7/agent 侧相关条款同步改写——① 回归守护案一律钉**本规格自身案集合**（案数 + 案体 sha256 集合，声明于 contract.assets/mapping 可机械对账），杜绝以 `tests.run quick --collect-only` 等全仓聚合数作等值断言；② 绝对全局计数钉明文列为禁用反模式（写侧规范 + 对账侧 §7 清单项双落点），附 T40×T39 互斥案例引注（#109）；③ 新范式自下一个新冻结契约起强制，历史件不回填、随触改换轨——三处文本互洽（规范/skill/§15 编号一致），T39 八锚与既有人工走查锚零擦除。
- REQ-3：机测锚：① 范式有效性案——构造假仓两态对照（他规格增/删案 → 自证锚案不敏感仍绿；绝对钉形态 → 同扰动打红），证明新量纲达成「防漏交/偷换且他规免伤」双目标；② 双载体漂移锚——test_skill/test_operator_skill 同族核对新条款在规范与 skill 文本在场互洽；③ 退役完整性锚——REQ-1 退役后 quick 全绿案 + 两 wrapper 退役注记在位断言（注记缺席即红）；④ 计数随动：本任务自身交付案按 REQ-2 自证锚范式钉自身案数/哈希集合（首个吃新范式，禁再用绝对全局钉），quick 层 collect 新值在卡面声明为观测注记而非断言目标。
- REQ-4：交付面与簿记：client zip 重发行评估（conformance/specs 引擎面零改动即豁免并注明；tests 面不入包）；hints.md 增「计数钉换轨完成」口径条目并删除/改写 #106 邻近的旧计数纪律文本；§15 #109 close 时加已偿还注记；novel 侧外部项目无涉（其验证链不跑 signet 内部 quick 层）。
- REQ-5：时序前置：本任务施工起点=T40 close --ship 完成之后（T40 的 AC-06 safety-veto 案体钉=47、verify --execute 九案复跑与 close 均在 collect=47 现态上进行；先拆任一定点将使 T40 冻结案在其自身验收/未来复跑中打红，违「verify 照冻结版本核对」不变量）。施工期间对 T40 分支与 spec-36b34c92/spec-1d5032be 冻结目录零写入；close 后 §15 #109 加偿还注记时同步记录该时序。
- REQ-6：REQ-6：workspaces 锚路径缺陷类清零（owner 2026-12-08 裁定 D-1 全量并入本批）：平台仓 tests/ quick 层中锚路径指向未跟踪 iteration-1/workspaces/…（被 .git/info/exclude:7 排除）之全部模块，本案一并处置——判定按 AST 推导集合，禁写死件数；其中 REQ-1 退役两件不重复列举。迁移形态=wrapper 锚点改指 git 在案源（specs/ 冻结件复制面为首选；若模块需自包含，案体复制入 tests/ 在案目录为次选），二形态取舍由起草方提交两态论证交 operator 裁；specs/ 案体与冻结件仍零触碰（REQ-5 延续）。硬验收门：全新干净检出（git worktree --detach 或新克隆）仅设 SIGNET_PLATFORM_REPO/SIGNET_STATE_REPO 跑 `python -m tests.run quick` 锚缺席类红=0（#106 壳敏感红另按 Git Bash 口径计）；扩案后案数与案体哈希仍由 REQ-3④ 自证锚承接，禁再引入全局计数钉；hints 提案文本补「结果层（进 git 的测试）不得锚定出生层（workspaces 草稿）」纪律一条。
