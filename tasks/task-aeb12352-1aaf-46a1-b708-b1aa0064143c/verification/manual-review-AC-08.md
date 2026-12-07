# AC-08 人工走查记录 — T40 conformance 探测通用化（task-aeb12352 / spec-36b34c92 v1）

- 走查人：owner nfsnyy；组织与复核：operator（nfsnyy 凭证）
- 走查日期：2026-12-07
- 走查结论：**通过**（owner 明确回复"通过"，四条走查项逐条确认）

## 1. §2.1 修订整体质量（交付面②）

对象：实现分支 `feature/t40-conformance-probe-generality`（commit 37ffc5c，基线 2eb4fd6）中
`doc/三件套编写规范.md` §2.1 改写段。

判定要点与结论：

- 三段新范式文本在场且连贯：占位符通用合成、`endpoint.request.body` 声明式探测体合成、
  `surface.probe_supplies` 探测资源供给钩子；缺省期望容纳 400/404/422 的口径写明，
  GET 面不容纳的边界写明。
- 与 c2 校验（specs.py）和引擎行为（conformance.py）一致，无文档超前于代码或落后于代码之处。
- T39 成文锚零擦除：`{user}`、`{name}`、"事后清理"、#38① 写端点探测口径字面均在位
  （由本卡 case-probe-declaration-c2 探针⑤ 反向守护，实测绿）。
- 编写纪律段明确"外部项目模板/请求体一律走声明，禁止依赖检查器内置路径知识"，
  与 owner 既有裁定（源码零 signet 特化字面量，§15 #105/#107）同向。

## 2. 两基线资产对账

- `cases/legacy-signet-endpoints.json`：46 条去重端点声明（含 placeholder_names / legacy_substituted 标记），
  与 operator 独立普查的存量声明全集数一致。
- `cases/legacy-findings-baseline.json`：10 findings @ 基线 2eb4fd6，含 generated_at_head / engine /
  inventory_digest 三件溯源键；与 AC-04 恒等律断言的对面一致，实现轮未再生成（禁改冻结资产纪律，
  执行者在 not_executed 中如实申报）。
- 两件的 sha256 均已钉入 contract.assets，冻结目录与提交副本逐字节核验一致（operator 独立复算 mismatch=0）。

## 3. 三裁决项处置确认（D-1 / D-2 / D-3）

- D-1 降级留痕通道：`check_contract` 增 `skips` 出参，随 bootstrap JSON 与 findings 并列输出；
  未新增 c8 finding 码（降级非漂移，不污染"findings 非空即失败"语义）。按建议口径落地。
- D-2 零特判守卫豁免面：豁免探测协议运载面（signet_session cookie 名 / sigt / Bearer 前缀 /
  占位值 "conformance-probe" 字面、docstring 面）；红线仅钉执行态业务路径字面与 signet 资源名供给字面。
  cookie 名一并通用化留作独立需求候选，不入本单范围。
  （注：卡面 notes 第 12 条该段中 `\conformance-probe\` 为引号转义笔误，owner 走查裁定接受现状，
  纯叙述性文字、不涉任何用例断言，随下次触改卡机会修。）
- D-3 signet 供给面载体：新建 `aidev/probes_signet.py`；AIDEV_ENGINE_MEMBERS 不增
  （probes_signet 不入 client zip，外部项目 probe_supplies 指向被测面自有模块）；
  LEGACY_DEFAULT_SURFACE 不补 probe_supplies 键。三处子项均按建议口径落地，
  AC-07 反向钉（probes_signet 不可从 zip 装载）实测绿。

## 4. 两态冒烟记录复核

- 红态（基线 2eb4fd6）：9/9 真红、stage=assert、0 假绿 0 崩溃 —— 起草方 evidence/red-smoke.log
  与 operator 独立复跑 red-recon-smoke.log 两态互洽。
- 绿态（参考修复面）：9/9 全绿 —— 起草方 green-smoke.log / green-recon-smoke.log 互洽。
- 实现轮（交付 commit 37ffc5c）：operator 从**冻结目录**取件独立复跑 9/9 全绿（stage=assert，
  最长 14.8s），且施工 worktree 内 12 件案体与冻结目录逐字节一致（复跑对象防替换核验通过）。

## 5. DEV-1（跨规格计数钉互斥）处置记录

现象：T40 AC-06 钉 quick collect=47，T39 冻结案 case-conformance-signet-guard 探针④ 钉 =38，
同一命令（`python -m tests.run quick --collect-only`）上绝对等值互斥；满足 T40 冻结判据必打红
T39 历史案。归因：跨规格冻结件随动义务漏盘（起草轮两态冒烟只跑九案、未跑全量快速层），
非实现缺陷；起草轮参考实现复现同红（refwt-signet-guard-47pin.log）。

处置（owner 2026-12-07 裁定三段式）：

1. 本次不阻断 T40 验收：T40 冻结九案全绿（互斥红发生在 tests/ 层的历史规格 wrapper，
   不属本单冻结判据面），按 §7.10 基线+delta 口径逐条裁定记录随 close 放行。
2. 已立项修复：需求 `count-pin-mechanism`（§15 #109 承载）——拆掉碍事的老钉（两处 wrapper 全局
   计数断言退役，冻结案体零触碰）+ 换轨"自证锚"范式（本规格案数 + 案体哈希集合）；
   已 submitted，待 owner 逐条确认后派生任务。
3. 后续任务按新范式开钉，新冻结契约起强制，历史休眠件随自然触改换轨。

## 6. DEV-2 / DEV-3 / DEV-4 / DEV-5 逐条裁定

| 偏差 | 类别 | 裁定 | 依据 |
|---|---|---|---|
| DEV-2 两 wrapper 方法名去 `_probe_account`/`_probe_body` 字面 | 实现侧自由裁量 | 接受 | wrapper 非冻结件；案体逐字未动、计数钉 47 不变；改名系避让本卡 AC-06④ 守卫（git grep 跟踪件），属冻结判据正确生效而非绕开 |
| DEV-3 probes_signet docstring 较参考 +4 行 | 实现侧自由裁量 | 接受 | D-3 裁决文本要求口径留痕于载体；可执行代码与参考逐字节一致（ref-diff-audit.md） |
| DEV-4 wrapper 案体定位钉 workspaces/t40-draft/draft/cases | 实现侧自由裁量 | 接受 | 系本卡 case-6 探针⑤ 与 AC-06⑤ 明钉 + T39 先例；物化副本与冻结目录 12 件逐字节一致（operator 独立复算 mismatch=0），无替换风险 |
| DEV-5 集成层既有环境红（test_concurrent_claims…，duplicate 断言） | 非本改动引入 | 记录放行 | 基线 2eb4fd6 同案原样复现同败（integration-baseline-raw.log）；operator 侧独立复现一致；不属本单冻结判据面，已在 §15 有既往登记通道 |
