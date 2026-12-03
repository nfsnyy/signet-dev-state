# T38 freeze/refreeze interfaces 校验健壮性修复（REQ-13，P0）——任务说明正文草案

> 本文件为任务说明正文草案（task.md 正文候选），与 draft/acceptance-card.json、draft/contract.json、draft/mapping.json 配套。
> 溯源：REQ-13（iteration-3-platform，confirmed）①②④；dogfood signet-feedback.md F-07/F-08（novel-platform-foundation 部署实例，2026-12-03）。

## 背景

novel-assistant foundation 任务（task-fb97a80a，另一部署实例）freeze 完整三件套（39 判据卡 + 21 端点完整 interfaces 段 + 39 行 mapping + 38 资产）→ 服务端 internal.error TypeError: unhashable type 'list'，freeze/refreeze 同错，任务在 Implemented 死锁。黑盒门序实测：c1→c3→actor→c2(endpoints 处理)→TypeError→账本写入前（零账本污染）。这是新 freeze 路径上首个携带完整 interfaces 段的真实契约——T12/T36 的 interfaces 契约全用单类型，该路径从未被 exercised。

探针事故放大：黑盒定位时 `{"version":1}` 变体本意验证校验严格性、预期被拒，实际通过 c2 并直接冻结成功（spec-4962e351 v1=interfaces 抽空变体，非 owner 签署内容，不得作为实现依据；恢复=novel 侧 operator 修复部署后 refreeze v2，非本任务范围）。

## 起草轮本地实证（红态证据，evidence/）

- **F-07 锚证实**：`evidence/probe-f07-f08.py`（直调 validate_interfaces）——`"type": ["object","null"]` → `TypeError: unhashable type: 'list'`，锚=aidev/specs.py:299 `schema_type not in SCHEMA_SUBSET_TYPES`（SCHEMA_SUBSET_TYPES 为 set，list 不可哈希）。日志：`evidence/probe-f07-f08.log`。
- **F-08 证实**：`{"version": 1}`（缺 endpoints/forms/events）通过 validate_interfaces——三键全部「缺键即跳过」（specs.py:354/383/408 `interfaces.get(...)` 为 None 不 engage）。
- **用例红态**（`evidence/red-*.log`，SIGNET_PLATFORM_REPO=平台仓工作副本）：
  - case-type-as-list **红**：4 变体（props/top/items/event 位）全 `TypeError: unhashable type: 'list'` 逃逸（应干净拒 c2.interfaces_invalid）；
  - case-interfaces-keys **红**：8 变体（version-only×2/逐键缺席×3/键为 null×3）全「应拒 c2.interfaces_invalid，实际冻结成功」；同案 empty-lists 合法形态与 iface-class-absent（c2.interfaces_missing 既有门）两探针现行即过；
  - case-full-endpoints-freeze **绿**（守护面：完整契约 freeze+refreeze 现行即成功）；
  - case-c2-regression-guard **绿**（守护面：T12 拒绝面 22 探针错误码全对 + 计数钉 25/12/34 实测吻合）。
- **基线冒烟**：快速层 34/34 绿（68.2s，基线 HEAD=e767fe6，`evidence/baseline-quick.log`）；计数钉实测 operator 25 / agent 12 / quick collect 34。

## 目标（修复形态，实现轮按冻结卡执行）

1. **F-07**：`_validate_schema_subset` 对 type 值先做类型判别再进集合成员测试——list/其他不可哈希或非字符串类型不再抛 TypeError，按裁决项-1 处置（建议=干净拒 c2.interfaces_invalid，消息人话：指明该位置不支持联合类型/可空写法、给出 where 路径）。
2. **F-08**：`validate_interfaces` 补齐三键在场性校验——endpoints/forms/events 缺键或为 null → 拒冻（错误码按裁决项-2，建议=c2.interfaces_invalid）；空列表合法；携带即校验（不依赖 interface_class）。
3. **同族排查**：`_validate_schema_subset` 与 `validate_interfaces` 全函数扫「不可哈希对象进 set/dict 成员测试」——起草轮初扫结论：schema 键（JSON 对象键恒 str）、endpoint_id/method_path/event_type/page（均先经 str 校验）、required 元素（先校验 str 列表）均安全，**唯一命中即 specs.py:299**；实现轮修复时复核并出正式结论表（AC-05 人工审）。
4. **复现载荷**：novel draft/ 六件只读取用为 fixtures 蓝本，裁剪入案（用例内联声明，未整体拷贝 38 资产）。

## 裁决项（报 owner，草案按建议落笔）

1. **type-as-list 处置**：干净拒（建议——§2.1 子集规范本意即七类单类型；联合类型需求等真实出现再扩）vs 支持联合类型（type 列表逐元素校验）。**翻案失效面**：case-type-as-list WANTED 翻转（docstring 已注）；若裁=支持，case-full-endpoints-freeze fixture 可回填 type-as-list 作红→绿主案；§2.1 规范文本同步扩（派活卡「明确不做」解冻）。
2. **F-08 错误码**：c2.interfaces_invalid（建议——形状错误非缺席，与 §2.1「结构非法→invalid」口径一致）vs c2.interfaces_missing。翻案失效面：case-interfaces-keys WANTED 常量翻转。
3. **复现 fixtures 入案形态**：裁剪最小契约（建议——3 端点覆盖路径模板/嵌套 schema/auth 矩阵/空列表，novel 崩溃面以 4 变体内联保真）vs 全量 21 端点（保真但重、含业务措辞脱敏成本）。

## 用例表（时长纪律 §2.2 对账）

| case_id | 对应 AC | 起草轮实测 | 声明 timeout | 子进程/理由 |
|---|---|---:|---:|---|
| case-full-endpoints-freeze | AC-03 | ~25s | 120 | in-proc freeze+refreeze 各 1 次（各建临时 git 仓） |
| case-type-as-list | AC-01 | ~15s | 120 | in-proc 4 探针；红→绿主案 |
| case-interfaces-keys | AC-02 | ~45s | 120 | in-proc 10 探针（8 拒+2 守护） |
| case-c2-regression-guard | AC-04 | ~75s | 240 | in-proc 22 探针 + 3 子进程计数钉（--help×2、quick --collect-only） |

均声明 timeout_seconds 放宽缺省 60s（§2.2：声明只放宽运行期上限）；argv[0]='python' 跨 OS 可执行名注记（#93）。

## 机测环境（字面环境）

- runner=python；allowed_env=SIGNET_PLATFORM_REPO + Windows 标准 9 项；用例 in-proc 直调 freeze_task/refreeze_task（临时 git 仓 + 临时 HOME，进程内自举），零服务依赖、零状态仓写入、不占端口；SIGNET_STATE_REPO 仅 verify 编排惯例携带（可弃置克隆），SIGNET_BASE_URL 不需要。
- 被测平台仓一律经 SIGNET_PLATFORM_REPO 定位（规范 §2 禁硬编码）；平台仓代码改动对 in-proc 用例即时生效（无服务重载问题）。

## 失效面盘点（语义变更类硬闸）

本批为校验加严（拒冻面扩大），盘点将被证伪/受影响的现存文本与制品：
- `c2.interfaces_invalid` 触发面扩大（type-as-list、缺键/null）——三件套编写规范 §2.1 校验口径句与错误码词典（§5 表 c2 行）语义兼容（结构非法→invalid），**无需改文本**；若裁决项-1 翻案=支持联合类型，则 §2.1 子集句（type∈七类）必须同步扩——已列裁决项-1 失效面。
- 既有冻结契约全量回查：本地状态仓全部既有 spec 的 interfaces 均为 null（F-07 反馈第 4 条实测），无缺键/type-as-list 存量契约——加严不产生历史冻结件追溯红。
- novel 部署实例：修复部署后其 refreeze v2 需先把契约里 3 处 type-as-list 改写（若裁=干净拒）——属 novel 侧 operator 动作，本任务仅在汇报中知会。
- 双 skill/模板/hints：无文本承诺「缺键可通过」或「type 可为列表」，零漂移。
- conformance（c8）对账：缺键契约不再可能钉入，c8 对缺键契约无声明可对的敞口随之关闭（F-08 影响面条目）。

## 边界（明确不做，派活卡钉死）

- 不碰 novel 部署实例与其账本（误钉 v1 的 refreeze v2 恢复由对面 operator 在修复部署后执行）。
- 不改 §2.1 规范文本本身（裁决项-1 若=支持联合类型，规范同步另列失效面走 refreeze）。
- 不 freeze、不 push、不改实现（本轮=起草轮）；实现轮改动面预计仅 aidev/specs.py 校验函数族。

## 冻结前待办（operator/起草侧）

1. owner 裁定裁决项 1/2/3；翻案项按上文失效面改断言后重跑红态留证。
2. freeze 前复测计数钉 25/12/34 与四案红/绿形态（红态理由逐条抄入对账），资产 sha256 重算核对（当前值已按 LF 字节钉入 contract.assets）。
3. code_class=true 旗标 freeze 后 operator 簿记补写（attest 口径=#55）。
