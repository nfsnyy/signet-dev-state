---
{
 "created_at": "2026-11-13T02:02:37.898Z",
 "lease": {
  "claimed_at": "2026-11-13T06:15:44.485Z",
  "claimed_by": "nfsnyy",
  "expires_at": "2026-11-14T06:16:06.886Z",
  "proposal_id": null
 },
 "owner": "nfsnyy",
 "req_items": [
  "REQ-1",
  "REQ-2",
  "REQ-3",
  "REQ-4",
  "REQ-5"
 ],
 "requirement": "contract-conformance",
 "spec_id": "spec-fb64d0cb-bfd4-4b69-9ad9-8b3f0f6ad965",
 "spec_pin": {
  "acceptance_card": {
   "sha256": "5813dd4856190e01d42475978e949da8d393a546e55864fce4bac747f89acc6a",
   "version": "2"
  },
  "contract": {
   "sha256": "8c3747d6f04f093d17faa12b48a7f9047318510b4633ce752496fb76ddc68255",
   "version": "2"
  },
  "mapping": {
   "sha256": "38cf99de909134baa79b7deb3143666fa8dab99064e4856aa2ae5658bdd82294",
   "version": "2"
  },
  "spec_id": "spec-fb64d0cb-bfd4-4b69-9ad9-8b3f0f6ad965"
 },
 "state": "In Progress",
 "task_id": "task-4112326d-a12d-438b-ac56-be49da4e0ee8",
 "title": "T12 契约机检化：interfaces 声明 schema + verify conformance 阶段 + 三件套规范/skill 条款",
 "updated_at": "2026-11-13T06:05:00.000Z",
 "void_reason": null
}
---
# T12 契约机检化：interfaces 声明 schema + verify conformance 阶段 + 三件套规范/skill 条款

## 背景

2026-11-13 验收体系复盘（nfsnyy 提问"agent 写的代码和 contract 有出入现在会 check 吗"引出）：形态类出入（字段删除/类型漂移/状态码矩阵/授权范围）机器可检但平台未检——T9「名称」字段未 refreeze 即删事故即此类（该字段当时只存在于卡面自然语言，无机器断言把守，靠用户走查才暴露；处置见设计稿 §17.5.1，合规教训入债务 #24/#26/#27）。设计稿 §15 #35 将"契约机检化"升为主方向：契约携带机器可读接口声明，verify 自动 conformance diff；分层边界=形态层（字段/类型/状态码/授权）归机检、语义层（"人话/友好/合理"）归人工。

## 目标

contract.json 增加 interfaces 机器可读声明段（API 端点/页面表单/事件负载三类），verify --execute 新增 conformance 阶段对活体端点逐项 diff 冻结声明——形态层出入（缺字段/多字段/类型漂移/状态码矩阵不符/授权矩阵不符）机检必红，错误指向声明条目；接口类任务不声明 interfaces 不给冻结。T9 事故类（冻结声明字段被删）在此机制下必被抓，"口头裁定改字段"被物理封死。

## 谁触发

- **声明侧（freeze/refreeze）**：operator 冻结三件套时，平台对 contract.interfaces 做良构校验（c2 族新门），并按任务 metadata `interface_class` 判定接口类任务缺省即拒冻（c2.interfaces_missing）。
- **机检侧（verify --execute）**：验收人执行 verify 时，conformance 步自动对活体（默认 in-proc app，取 SIGNET_PLATFORM_REPO 工作副本构建；对账面对实现可注入）逐项 diff 冻结声明；不合即 verify 红（c8.conformance_* 族）。
- **规范侧（人与 agent 起草）**：三件套编写规范 + operator skill 增补 interfaces 强制条款与编写范式，后续接口类任务照范式声明。

## 怎么发生

1. **interfaces 声明 schema（REQ-1）**：contract.json 新增 `interfaces` 段（`version` 固定 1），三类声明——
   - `endpoints[]`：`id`（全声明唯一，EP-NN 形态）+ `method` + `path` + `auth` 四系授权矩阵（键恰好为 anonymous/user_token/sigt/session_cookie，值为 HTTP 状态码或状态码列表，范围 100–599）+ `responses.success`/`responses.rejection`（JSON schema 子集：type∈{object,array,string,integer,number,boolean,null}、required、properties、items、const；required 必须 ⊆ properties 键）；
   - `forms[]`：`id` + `page`（GET 可达页面路径）+ `fields[]`（name/type/required，type 取 input type 原值或 select/checkbox/textarea）；
   - `events[]`：`id` + `event_type` + `payload`（JSON schema 子集，对状态仓 events.jsonl 该类型事件逐项校验）。
   良构校验入 freeze：结构非法（类型错、缺键、version≠1、auth 键族缺失/越界、schema 子集违规等）→ `c2.interfaces_invalid`；声明间冲突（id 重复、endpoint 的 (method,path) 重复、form 的 page 重复、event_type 重复）→ `c2.interfaces_conflict`。新校验并入既有 c1-c7 门（validate_three_piece 链路），既有键（operation_set/endpoints/allowed_env 等）语义不变。本任务 contract.json 自带完整 interfaces 段（3 端点 + 2 表单 + 1 事件，全部对照现行活体面真实声明），即编写范式示例，本任务验收时自身被 conformance 实跑（首个 dogfood 样板）。
2. **verify conformance 阶段（REQ-2）**：`verify --execute` 在冻结用例执行之外新增 conformance 步（对账入口钉名 `aidev.conformance.check_contract(interfaces, surface, repository=None)`，surface 为 ASGI app 或 base URL，repository 为事件对账的状态仓路径）——
   - 端点：按 auth 矩阵逐凭据族探测（anonymous=无凭据；user_token=验收场境操作者 Bearer；sigt=为在验任务现场签发的 sigt；session_cookie=为临时探测账号现场建立的会话），实际状态 ∉ 声明集合 → `c8.conformance_status_mismatch`（详情含声明 id、method、path、credential_family、expected、actual）；允许/拒绝位反转（声明可访实际拒，或声明拒实际可访）→ `c8.conformance_auth_mismatch`；2xx 对照 responses.success、非 2xx 对照 responses.rejection 逐字段 diff：缺字段 `c8.conformance_field_missing`、多字段 `c8.conformance_field_unexpected`、类型漂移 `c8.conformance_type_drift`（详情含字段路径、期望/实际类型）；
   - 表单：GET page（带探测会话）解析表单控件，字段名/类型/必填不符走同一组字段级错误码，详情指向表单声明 id 与字段；
   - 事件：repository 内 events.jsonl 全部该 event_type 事件 payload 逐项校验；该类型零事件则该项零输出跳过；
   - 全部通过零输出；任一不合即 verify 红（抛首个 finding 的错误码，全部 findings 入 details）。interfaces 为 null/缺省的任务本步零输出跳过，不产生任何 conformance 记录。
3. **规范与门禁条款（REQ-3）**：任务判型信号=task.md frontmatter `interface_class`（operator 建任务/派生时按"新增/变更端点、表单、事件负载"标注，缺省 false）。接口类任务 freeze 时 contract 必须含非空 interfaces 段，缺省或为 null → `c2.interfaces_missing` 拒冻；非接口类 interfaces 可显式 null（亦容许携带声明，本任务即非接口类携带范式声明的样板）。`doc/三件套编写规范.md` 增补强制条款 + 编写范式（指引 T12 冻结契约 interfaces 段为示例）；`skills/aidev-operator/SKILL.md` 同步增补同条款；两文件机测锚定落盘。
4. **T9 事故类回归钉扎（REQ-4）**：`case-t9-form-pinning.py` 双段固化——Part A（stub 对账面精确复演）：fixture 冻结声明两字段表单（FORM-01：label(text,必填)、scope(text,必填)，忠实缩小自 T9 PAT 表单），对账活体只渲染 scope 一字段（=实现删一字段），断言恰 1 条 finding：c8.conformance_field_missing，指向 declaration_id=FORM-01、field=label；Part B（真实 verify 端到端）：fixture 任务冻结较真实 /login 活体面多报一字段的表单声明（FORM-99 多报 otp），verify --execute 必须红且错误详情指向 FORM-99/otp。起草期对现行平台两Part均规格目标红，红态理由写入 submit 报告。
5. **既有行为不回归（REQ-5）**：conformance 步不改变 verify 现有流程与语义——interfaces 为 null 的任务全生命周期（freeze→claim→submit→verify --execute）原样：冻结用例照常执行、verification.initial/confirm 事件与 workspace_fingerprint（ship 指纹）落账不变、self_review 归因照常、人审行缺 --manual-results 照常拒；c1-c7 门族逐项现行拒收语义不变；operation_set/endpoints/allowed_env 语义不变。既有已关闭任务的冻结件（interfaces 缺省）验收路径原样——历史任务不追溯补声明。

## 边界（本期不做）

- 不对卡面自然语言语义做机检（#35 的异源评审/措辞 lint/verify 抽 must/隐瞒威慑不在本期）；
- 不改动既有 endpoints 字段语义（名称→地址映射，继续服务用例编排）；
- 历史任务（interfaces 缺省）不追溯补声明；
- 语义层判断（可读性/友好度）不机检化，维持人工走查；
- conformance 探测的写端点正向分支副作用问题：本任务范式示例只选读端点回避之；写动词端点的探测规则待债务/裁决跟进（见 handoff.md 裁决项）。

## 判据条目

- REQ-1：interfaces 声明 schema——contract.json 新增 interfaces 段：API 端点声明（方法+路径+授权矩阵（匿名/用户令牌/sigt/会话 cookie 四系组合）+响应 JSON schema，覆盖成功与拒绝形态）、页面表单字段清单（字段名/类型/必填）、事件负载形态声明；声明自身良构校验入 freeze（结构非法/与既有 contract 结构冲突 → 拒冻，c2/c3 族错误码）。
- REQ-2：verify conformance 阶段——verify --execute 在冻结用例之外新增 conformance 步：按冻结 interfaces 对活体（in-proc app 或被测实例）逐项 diff，响应字段缺/多、类型漂移、状态码矩阵不符、授权矩阵不符即红；错误码 c8.conformance_* 族，失败详情精确指向（端点/字段/声明条目号）；interfaces 为 null 的任务本步零输出跳过。
- REQ-3：规范与门禁条款——三件套编写规范 + operator skill 增补：接口类任务（新增/变更端点、表单、事件负载）必须声明 interfaces，缺省即 freeze 拒收（c2 族新校验并入既有 c1-c7 门）；非接口类任务 interfaces 可显式 null；声明编写范式随规范给例。
- REQ-4：T9 事故类回归钉扎——表单字段级出入必抓：至少一个机测用例钉扎「冻结声明的表单字段被删除/重命名/改类型 → verify conformance 红」（fixture 任务：声明两字段表单，实现删一字段，断言红且错误指向该字段声明）。
- REQ-5：既有行为不回归——conformance 阶段不改变 verify 现有流程与语义（冻结用例执行/人审落证/归因 self_review/ship 指纹）；既有已关闭任务的冻结件在 interfaces 缺省下验收路径原样（回归护栏用例随本任务冻结）；operation_set/endpoints/allowed_env 语义不变。
