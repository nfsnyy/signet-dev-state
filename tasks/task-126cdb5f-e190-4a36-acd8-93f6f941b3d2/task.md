---
{
  "code_class": true,
  "created_at": "2026-12-07T06:55:07.571Z",
  "interface_class": false,
  "lease": {
    "claimed_at": "2026-12-08T03:29:19.484Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-09T03:35:18.576Z",
    "proposal_id": "proposal-14bbcf9e-8d84-4888-b80c-ca8630c11b92"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3",
    "REQ-4",
    "REQ-5",
    "REQ-6"
  ],
  "requirement": "count-pin-mechanism",
  "spec_id": "spec-a49fb4ad-684a-499e-be39-99eef72eed55",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "9009af21bb7273ac96ee61af560ef7f189663e4103c3dffe4d8b8dd1582e6927",
      "version": "1"
    },
    "contract": {
      "sha256": "62f8b00f2c9fd9cf8ab90bd334efd657d5ce6b4db1273fe06e1d05bf365e23da",
      "version": "1"
    },
    "mapping": {
      "sha256": "f07f08844c3d9092286dbc60da0a7dd8c205193c3cef0628dd3f0cf1669ebdaa",
      "version": "1"
    },
    "spec_id": "spec-a49fb4ad-684a-499e-be39-99eef72eed55"
  },
  "state": "In Progress",
  "task_id": "task-126cdb5f-e190-4a36-acd8-93f6f941b3d2",
  "title": "计数钉机制修复：退役绝对全局计数钉（T39/T40 两处）+ 自证锚新范式成文开钉（§15 #109）",
  "updated_at": "2026-12-08T03:35:18.702Z",
  "void_reason": null
}
---
# 计数钉机制修复：退役绝对全局计数钉（T39/T40 两处）+ 自证锚新范式成文开钉（§15 #109）

## 任务说明

承载需求 `count-pin-mechanism`（REQ-1~5 已确认）。owner 2026-12-07 三段式裁定：
先拆碍事的老钉（本任务）→ 立项修机制（本任务成文）→ 后续任务按新范式开钉。

### 问题机制

历史多张卡把「`python -m tests.run quick --collect-only` 全仓快速层用例总数 == 某绝对值」
钉进冻结案当回归护栏。意图=防「本规格漏交/偷换用例」，但仪器选错了量纲——全仓总数
无法区分「本规格少案」与「别规格加案」，于是任何任务往 tests/ 加案即打红所有仍在复跑的
历史钉案。实证：T40 九案入层（AC-06⑤ 明钉 38→47）撞醒 T39 常驻钉（钉 38），满足 T40
判据 ⟹ T39 冻结案必红，逻辑互斥非实现缺陷。自我增殖性：把 38 改成 47 也只是让下一个
加案任务同时打红两钉——修一钉埋一钉。

### 交付内容

1. **REQ-1 退役（形态=移出 quick 层归档）**：`tests/test_conformance_signet_guard.py`、
   `tests/test_t40_zero_specialization_guard.py` 移入 `tests/_retired_t41/`，**不放
   `__init__.py`**（实测：`unittest.discover` 不收无 `__init__` 的子目录，故既退出收集面
   又保留文件），两件留退役注记（引 §15 #109，含「案体钉值过期」「防漏交职能由自证锚承接」）。
   两案体在 `specs/` 冻结目录零触碰。选归档而非删除的理由见裁决项 D-3。
2. **REQ-2 范式成文（三载体）**：`doc/三件套编写规范.md` 新增 **§2.5**（落点 §2.4 之后、
   `## 3.` 之前）：回归守护案一律钉本规格自身案集合（案数 + 案体 sha256 集合，声明于
   contract.assets/自证锚索引件可机械对账）；**绝对全局计数钉列为禁用反模式**（写侧）；
   强制范围=自下一个新冻结契约起、历史件不回填；另落 §15 #106 的 Git Bash 壳口径声明。
   `skills/aidev-operator/SKILL.md` §7 新增 **§7.12**（对账侧落点）。
   `skills/aidev-agent/SKILL.md` §6.2 后追加计数纪律条款（全仓 collect 仅作观察注记）。
   三处共享同一批字面锚与编号（§2.5/§7.12/#109），既有锚零擦除——锚词单一事实源=
   `draft/cases/t41_probe.PARADIGM_ANCHORS`（成文脚本与案体同源，杜绝"规范说 A、skill 写 B"）。
3. **REQ-3 机测锚（六案）**：范式有效性两态对照（AC-03 safety-veto）、三载体文本互洽
   漂移锚、退役完整性锚、本规格自证锚计数随动（首个吃新范式）、zip 重发行评估、
   零写入与失效面盘点（AC-06 safety-veto）。
4. **REQ-4 交付面与簿记**：client zip 重发行评估由机测取证（引擎面零改动即豁免，
   并含"豁免被自身改动证伪即改判"的反向锚）；状态仓 `hints.md` 簿记以
   `draft/cases/hints-proposal-entries.md`（被 contract 钉值的提案件）交付，账本写入归
   operator；§15 #109 close 时加已偿还注记；novel 侧无涉。
5. **REQ-5 时序与写入门**：施工起点=T40 close --ship 之后（已满足，账本 4466d88）。
   施工期间对 T40 分支与 `specs/spec-36b34c92-*/`、`specs/spec-1d5032be-*/` 冻结目录零写入
   （只读复跑允许），由 AC-06 逐件哈希恒等承证。

## 基线实测（起草轮取证，非卡面转述）

`python -m tests.run quick`（cwd=平台仓工作副本，注入 SIGNET_PLATFORM_REPO，PowerShell 壳）：
**Ran 47，failures=10，errors=1，耗时 304.7s**。11 项非绿分解：

| 因由 | 件数 | 本案处置 |
|---|---|---|
| T39 wrapper 计数钉漂移（47≠38，案体在位） | 1 | REQ-1 退役 |
| T40 wrapper 锚路径指 `iteration-1/workspaces/t40-draft/…`（不存在） | 9 | 1 件随 REQ-1 退役；**8 件列 D-1** |
| #106 askpass 案 sh PATH 依赖 | 1 | 卡面择一钉死=Git Bash 壳口径声明 |

关键取证（`evidence/`，均为实测非推断）：

- **锚缺席是"类"而非"9 件"**：`iteration-1/workspaces/` 被 `.git/info/exclude:7` 排除、
  未被跟踪（`git ls-tree HEAD workspaces` 输出为空）。按 AST 推导锚路径不可得的模块：
  工作副本面 **9 件**（全 T40 系），临时 worktree（≡ clean checkout）面 **11 件**——
  多出 `test_conformance_external_sut`、`test_conformance_override`、
  `test_surface_schema_c2` 三件 T39 系（其锚 `iteration-1/workspaces/t39-impl/contract`
  本机存在故本地绿，换机/换 worktree 即红）。本案退役 2 件，**余 10 件同类红列 D-1**。
  → 卡面「环境实测事实」所称"两红/8 案"低估了该类规模，且件数随宿主目录状态漂移，
  故本案判定一律按**红因归属**而非名单或计数。
- 9 个 T40 案体在 `workspaces/t40-draft/draft/cases/` 与 `specs/spec-36b34c92-*/1/cases/`
  **逐字节相同**（9/9 identical），从案体真实目录跑 **9/9 全绿**（TALLY green=9）
  → 该 9 件红纯因 wrapper 的 `CASES_DIR` 写错 workspaces 根，非案体缺陷、非计数钉冲突。
- 只有 `case-zero-specialization-guard.py` 内含绝对全局钉（`QUICK_PIN = 47`），
  其余 8 个案体零计数钉 → 那 8 件红与 §15 #109 病灶**不同因**。
- 冻结面钉值：`spec-1d5032be` v1/v2 的 `case-conformance-signet-guard.py` 同为
  `9b036d84…`；`spec-36b34c92` v1 的 `case-zero-specialization-guard.py` = `b7c0e549…`
  （与卡面一致），全目录 33 件哈希入 `cases/frozen-baseline.json`。
- **#106 复验**：PATH 注入 Git `usr\bin` 后 `tests.test_git_credential_hygiene`
  **7/7 绿（118.5s）** → 采「Git Bash 壳口径声明」，不改案体（卡面二选一之钉死者）。
- **本案夹具自纠**：首版夹具用 `LOCALAPPDATA` 定位 sh.exe，而 `allowed_env` 钉的是
  Windows 标准 9 项（不含 `LOCALAPPDATA`/`PROGRAMFILES`）→ 沙箱内注入静默失效、
  askpass 案假红。改用 `Path.home()`（USERPROFILE，在钉定 9 项内）派生后 run2 全绿。
  该教训入裁决项 D-5 与 `hints-proposal.md`。

## REQ-6 并入（返场第二轮，owner 2026-12-08 裁定 D-1 全量入批，账本 2ffb37d）

### 清零面（实测，静态 AST 形态集合）

返场卡记「12 件」，实测校正为 **13 件**静态锚模块（卡面自身枚举 4+9 亦=13）：

| 锚指向 | 件数 | 模块 |
|---|---|---|
| `workspaces/t39-impl/contract` | 4 | test_conformance_external_sut / test_conformance_override / test_conformance_signet_guard / test_surface_schema_c2 |
| `workspaces/t40-draft/draft/cases` | 9 | test_t40_client_package_031 / test_t40_external_project_effect_baseline / test_t40_probe_account_scope / test_t40_probe_body_by_declaration / test_t40_probe_declaration_c2 / test_t40_probe_path_generality / test_t40_signet_legacy_parity / test_t40_signet_orchestration_parity / test_t40_zero_specialization_guard |

REQ-1 已退役其中 2 件（signet_guard / zero_specialization），**REQ-6 实际迁移面=11 件**。
全部数字仅取证叙述；判据=AST 推导集合空集，禁写死名单/件数（扩案改名自动跟随）。

等价性实证（迁移前后行为不变的字节级证据）：

- `workspaces/t39-impl/contract/*` ≡ `specs/spec-1d5032be…/2/*`（4 案体 sha256 全等，
  含兄弟件 t39_probe.py `5e2413df…`）；
- `workspaces/t40-draft/draft/cases/*` ≡ `specs/spec-36b34c92…/1/cases/*`（9 案体 sha256
  全等，evidence/probe_t40_wrappers.py 上轮已证，本轮 req6-anchor-map 复证）；
- 案体兄弟依赖：T39 系 4 案 `from t39_probe import`（同目录，形态 A cwd 天然命中）；
  T40 系 8 案 `from t40_probe import` + case-signet-legacy-parity 读同目录
  legacy-findings-baseline.json / legacy-signet-endpoints.json（62KB）——形态 A 全免复制，
  形态 B 须连带复制（+~160KB 入 tests/ 树）。

### 两态门实测（clean checkout = `git worktree add --detach tmp HEAD` @37ffc5c）

| 态 | quick rc | 末行 count | 锚缺席类红 | 无归因红 | 壳红 |
|---|---|---|---|---|---|
| baseline（未迁移） | 1 | 47 | **13** | 0 | 0 |
| 形态 A（wrapper 锚→specs/ 经 case_dir） | **0** | 45 | **0** | **0** | 0 |
| 形态 B（案体复制入 tests/cases_t41 + 同源台账+守卫） | **0** | 45 | **0** | **0** | 0 |

（evidence/req6-gate-baseline/forma/formb.out.txt；R1 退役两件不在门现场面内——其归档件
仍含 workspaces 字面，但 `tests/_retired_t41/` 无 __init__.py 不入 discover，且静态判据
排除 `_` 前缀目录，见下 D-6 论证。门现场用 worktree（取证脚本，跑完即 remove+prune）；
案体 ④ 用临时 clone（verify 现场不许写平台仓 .git）——两机制 tracked 面等价，
检出面均含 .git，见「机制实证」段。）

count 45 = 47 − 2（REQ-1 退役），与上轮 run2 观察值互证；两形态门 quick 全绿意味着
#106 壳敏感红也顺带兑现（Git Bash usr/bin 注入在门 env 里）。

### 形态 A/B 两态论证（交 operator 裁，deviations 同文）

**形态 A（推荐）：wrapper 锚点改指 git 在案源**（tests/frozen_cases.py:case_dir）
- 改动面：11 个 wrapper 各 2 行（锚行 + import 行）+ 新增 tests/frozen_cases.py 一个助手；
  案体零复制零改写。
- 跨机可复现：输入全部 git 可跟踪（平台仓 wrapper + 状态仓 specs/）；case_dir 最新版
  优先/逐旧回退/缺席人话 FileNotFoundError；clean-checkout 门实测 rc=0。
- REQ-5 影响：只读 specs/，零写入（门实录为证）；specs/ 哈希恒等由 AC-06 继续把关。
- 漂移风险：refreeze 升版自动跟随（读最新版）；spec_id 被改名/删除→wrapper 红且有名字
  有路径，不存在静默假绿。**残余风险**=specs/ v2→v3 案体变化使 quick 层跑的是新内容
  ——这是正确语义（在案源=权威），不是缺陷。
- 成本：每跑一次 wrapper 多一次文件系统定位（微秒级）；无仓库体积增量。

**形态 B：案体复制入 tests/cases_t41/**（自包含 + 同源台账 COPY_SOURCE.json +
integration 层守卫件 test_cases_t41_copies 三方对账副本==台账==specs/ 原件）
- 改动面：11 wrapper 锚行 + 复制 11 案体+2 probe+2 数据件（~160KB，含 62KB JSON）
  + 台账 + 守卫件。
- 跨机可复现：同样 rc=0；不依赖 SIGNET_STATE_REPO（守卫件缺账本时 skipTest 非假绿：
  其本体在 integration 层）。
- **结构性弱点**：副本=权威内容的**再发布**。specs/ 原件漂移而副本未跟随时，quick 层
  绿的是旧真相；守卫件只在 integration 层触改跑，漏跑=静默分叉。这正是 §2.5 反对
  「静态抄一份当事实源」的形态变体——B 用台账+守卫把风险压小，但没有把它归零。
- 漂移风险：spec 升版后须重新复制+更新台账（多一道人工/脚本同步义务）。
- 适用场景：需要 tests/ 面**离线自包含**（无状态仓）跑快层时才有额外价值——本平台
  verify 装配恒有账本在场（SIGNET_STATE_REPO 为字面环境），该价值落空。

**推荐：形态 A**。理由：单一事实源（specs/ 冻结面即权威，wrapper 是引用不是复制）、
零副本漂移面、REQ-5 只读合规天然成立、改动面最小（23 行+1 助手）。B 的全部正当性
押在守卫件上，而守卫件在 integration 层=quick 全绿时**没有被执行**，防线存在空窗。

**机制实证（两态共用结论）**：干净检出面**必须含 .git**。首版 ④ 探针用
`git archive HEAD` 裸解包，run2 抓到 test_t40_signet_legacy_parity「无归因红」——
其案体活体 conformance 在无 .git 检出面走降级路径、两路 anonymous GET 假红 400；
同 HEAD 的 clone 面 27.8s 绿（复现 evidence/dbg_parity_export.py →
evidence/parity-gitface-probe.out.txt）。故 ④ 与两态门统一为 **HEAD 临时 clone**
（本地源零网络、不写平台仓 .git；worktree 虽含 .git 但把元数据写进平台仓 .git/
worktrees/，verify 现场不可接受）。tracked 字节面三机制等价、运行语义面不等价——
这条同时是 A/B 之外的第三裁决候选（若 owner 愿钉"检出面含 .git"，三机制皆可）。

## 两态自验（模拟 local_verify 执行面）

`draft/sandbox_smoke.py` 复刻 `execute_cases_locally` 装配口径（临时 exec_dir 只复制
`contract.dependency_files ∪ 各案 fixtures`，env 按 `allowed_env` 白名单装配）：

| 态 | 对象 | TALLY | 说明 |
|---|---|---|---|
| run1 | 平台仓工作副本（未改动） | green=3 / red=4 / fixture=0 / crash=0 | 红=规格目标四类：AC-01（两对象仍在收集面+HEAD 锚集合 13≠空）、AC-02（三载体 17 锚未成文）、AC-03（规范 2 锚未成文）、**AC-08（REQ-6 静态清零面 13 件在盘）**；AC-04/05/06 守护案当场绿。返场前口径为 3/3（6 案），REQ-6 并入后 +1 目标红 |
| run2 | 已提交克隆（clone→R1~R4→形态 A→commit cb90d51） | **green=7 / red=0** | 整层跑在 HEAD clone：count 观察值 45（=47−2 退役）、锚缺席红 0、无归因红 0；REQ-6 静态面 0/0；三载体文本+归档注记全锚在场 |

证据：`evidence/r2-smoke-run1.txt`、`evidence/r2-smoke-run2.txt`（返场重钉字节面，
机制=clone 后复跑）；上轮 `evidence/sandbox-smoke-run1/2.txt` 保留作 round-1 快照。

## 失效面盘点（REQ-2 语义变更，机器扫描可复现）

`draft/cases/invalidation-inventory.json`（`make_inventory.py` 生成）八面扫描（返场+1）：

| 面 | 命中件数/行数 | 结论 |
|---|---|---|
| specs-frozen-cases | 23 件 / 77 行 | 历史冻结案体内嵌钉（含各版本目录与措辞命中）——**休眠钉，owner 已裁不回填**，本案零触碰 |
| specs-cards | 33 件 / 82 行 | 历史卡面计数钉措辞——同上，不回填 |
| platform-tests | 4 件 / 11 行 | 两退役对象 + test_skill/test_operator_skill 的**方法计数钉注释**（10/13，属本规格自身集合钉，非全仓 collect 钉；本案只并入既有方法不触改） |
| norms / skills / dispatch-template | **0 / 0 / 0** | 否定性结论留证：三处文档面无旧钉措辞需删除 → REQ-2 是**纯增条款** |
| hints | 1 件 / 2 行 | :232 计数口径条、:249 全扫历史内嵌钉条——REQ-4 加换轨注记（提案文本见 `cases/hints-proposal-entries.md`） |
| workspaces-anchor-sites（返场新增） | 50 件 / 75 行 | REQ-6 站点面：13 件 wrapper 锚行 + hints/docs/skills/template 全部 workspaces 字面提及逐站点行号；迁移后其中"wrapper 锚 workspaces"类描述即成历史（disposition.migrate_actions 11 件登记在盘） |

## 自证锚范式的落地形态（本契约首例）

量纲声明住在**被 contract 钉值的独立索引件** `cases/self-anchor.json`
（case_count=7 + 七件案体 sha256 + 全交付件 asset_sha256 + discipline 五锚），
不是住在 contract 本体——`contract_asset_paths` 要求每个 dependency/fixture 都在
`assets` 有 64 位哈希，而 contract 无法钉自身哈希（自指不可能）。
这是新范式落地必须带一枚索引资产件的结构性原因，已由 `case-self-anchoring-count` 机检。

## 验收口径要点

1. **quick 全绿**按红因归属判定：退役对象不得红 + #106 壳口径须兑现 +
   其余每个红模块必须落在 AST 推导的锚缺席类内（类外红=真回归）。
   run2 实测整层红=11、推导类=11，零无归因红。
2. **计数随动**：本规格钉自身 7 案 + 七件案体 sha256，全仓 collect 现值仅观察注记
   （run1 47 → run2 45）。首个吃新范式的契约即本契约自身（AC-04 自证）；返场扩案
   （6→7）即该范式第一次实战扛扩案——self-anchor 三处案集恒等随之重算并跑绿。
3. **红线**：AC-03（新范式成立性两态对照）、AC-06（零写入/盘点完备）与 AC-08
   （REQ-6 清零面，返场新增）为 safety-veto，verify 不过即整批停手，不得逐案解释放行。

## 裁决项（随 submit 交，起草方不自行处置）

- **D-1** workspaces 锚路径缺陷类归属：**owner 2026-12-08 已裁全量并入本批为 REQ-6**
  （账本 2ffb37d），本条结案，处置面见「REQ-6 并入」节与 AC-08。
- **D-2** 「quick 全绿」字面口径：本案采红因归属定义（见验收口径要点 1），
  与卡面「既有 45 案其余各案零回归」的字面歧义相比更严也更可执行。
- **D-3** 退役形态=归档 `tests/_retired_t41/`（保留注记载体与可复跑性）vs 直接删除；
  如裁删除须 refreeze 改 AC-01。
- **D-4** §15 #109 已偿还注记中 T40 AC-06⑤ 的 47 钉换轨时机措辞（需求边界已裁不回填）。
- **D-5** 夹具 Git Bash env 注入与 `allowed_env` 标准 9 项的关系：本案用 `USERPROFILE`
  派生定位 sh.exe 绕开 `LOCALAPPDATA` 不在白名单的问题；若 operator 认为
  「整层案应自带壳口径」不如「卡面声明壳环境」干净，可裁把注入去掉、改由 verify 在
  Git Bash 下执行（须同步改 AC-01 ④ 与 §2.5 措辞）。

- **D-6（本轮新增，REQ-6 迁移形态二选一）**：A=锚在案源（推荐，论证实见 REQ-6 节）/
  B=自包含复制+同源台账。两态门实测均 rc=0（req6-gate-forma|formb），差别在漂移风险
  与副本纪律负担。选 B 则 AC-08 ④ 的台账分支生效、守卫件入 integration 面。

## 实现轮清单（冻结后执行）

0a. REQ-6（按 owner 裁定的形态执行；下述为形态 A 版）：
    - 新建 `tests/frozen_cases.py`（draft/fix_form_a.py 内嵌全文，唯一改动=无）；
    - 11 个 wrapper 各改锚行 + import 行（draft/fix_form_a.py 的 apply() 即参考实现，
      逐文件唯一匹配断言）；
    - 门：HEAD 临时 clone（或 `git worktree add --detach <tmp> HEAD`，检出面须含 .git）
      + 仅两 env 跑 quick → rc=0 且锚缺席红=0（evidence/req6_gate.py 同机制，
      或 case-req6-anchor-zero + case-retirement-integrity ④ 直跑）。
    若裁形态 B：跑 draft/fix_form_b.py（自带 COPY_SOURCE.json + 守卫件），门同左，
    另跑一次 `python -m unittest tests.test_cases_t41_copies`（integration）证同源。


1. `git mv tests/test_conformance_signet_guard.py tests/test_t40_zero_specialization_guard.py tests/_retired_t41/`，
   两件写退役注记（三锚：§15 #109 / 案体钉值过期 / 防漏交职能由自证锚承接），
   确认 `tests/_retired_t41/` 无 `__init__.py`（可直接复用 `draft/apply_reference_edits.py` R1 段）。
2. `doc/三件套编写规范.md` 插入 §2.5（含 §15 #106 Git Bash 壳口径声明），
   §2.1 既有十二锚零擦除（R2 段）。
3. `skills/aidev-operator/SKILL.md` §7 追加 12 项（R3 段）；
   `skills/aidev-agent/SKILL.md` §6.2 追加计数纪律条款（R4 段）。
4. 双 skill/tests 漂移核对：`tests/test_skill.py`、`tests/test_operator_skill.py`
   若需新锚，**只并入既有方法**（方法计数钉 10/13 不破）。
5. 状态仓簿记（operator）：按 `draft/cases/hints-proposal-entries.md` 合入 `hints.md`
   两条换轨注记；design §15 #109 close 时加已偿还注记（含 REQ-5 时序记录）。
6. 复跑六案 + `python -m tests.run quick` 整层，重算 `frozen-baseline.json` 与
   `invalidation-inventory.json` 并同步 contract 钉值（改资产必同步清单，否则 c3 拒），
   全绿后交 operator verify。
