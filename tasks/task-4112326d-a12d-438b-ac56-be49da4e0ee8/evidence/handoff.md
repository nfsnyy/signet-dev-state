# T12 起草会话交接摘要

## 进展
- 任务 task-4112326d-a12d-438b-ac56-be49da4e0ee8（Draft 领取，spec-fb64d0cb 未冻结）起草完成，**等 operator 对账**，起草侧不宣布完成、不 freeze、不 push。
- 交付物（工作区 contract/，共 10 文件）：task-draft.md（六节：背景/目标/谁触发/怎么发生/边界/判据条目）、acceptance-card.json（AC-01..AC-07；AC-06 人工；AC-07 must-not 回归护栏；reqs 锚点全部命中 REQ-1~5）、contract.json（6 用例 + 标准 9 项 allowed_env + interfaces 声明段范式示例 + 7 资产 sha256）、mapping.json（一案一行，机测∪人工=卡全集）、用例脚本 6 个。
- 用例分工：case-interfaces-schema（REQ-1 良构校验：1 合法放行 + 22 变体拒冻锚定 c2.interfaces_invalid/c2.interfaces_conflict）、case-conformance-diff（REQ-2 diff 语义：stub 对账面五类错误码 + 表单三不符 + 事件全量/零事件跳过 + null 跳过，入口钉名 aidev.conformance.check_contract）、case-freeze-gate（REQ-3 interface_class 门禁两探针 + 规范/skill 七锚）、case-t9-form-pinning（REQ-4 T9 钉扎：Part A stub 复演删字段恰 1 finding 指向 FORM-01/label；Part B 真实 verify 端到端红指向 FORM-99/otp）、case-verify-flow-unchanged（REQ-5 现行即绿）、case-gates-regression（AC-07 现行即绿，12 项拒收码锚定）。
- 证据（evidence/）：three-piece-self-check.json（资产哈希对账 + 平台 validate_three_piece 原样校验 + 覆盖/环境/interfaces 范式纪律，全过）、smoke-summary.txt + 6 份净室冒烟日志（仅 allowed_env 9 项白名单，红 4 绿 2，颜色异常 0）、selfcheck_and_smoke.py、submit-report.json。
- 经验教训提案：hints-proposal.md（5 条）。

## 下一步（operator）
1. 对账 submit 提案（Implemented 未钉扎；核三件套内容与证据，红态理由见 smoke 日志逐条 failures）。
2. 裁决项定夺（见下节），需要改卡/改锚走 refreeze 口径一并裁定。
3. freeze 冻结：H1/H2 由 nfsnyy 签署；**请把 contract/task-draft.md 一并作资产上传**（债务 #30：task-draft.md 上传缺口，不上传则连冻结规格目录都不在、内容寻址不可找回）。
4. AC-06 人工走查留给实现任务 verify 阶段（owner 走查声明→偏离→红→refreeze→绿闭环，--manual-results 落证据）。

## 裁决/留意项（operator 定夺，起草侧未自行扩语义）
1. **接口类判型信号**：起草钉 task.md frontmatter `interface_class`（缺省 false）。实现若改判型机制 → refreeze。
2. **对账入口钉名**：`aidev.conformance.check_contract(interfaces, surface, repository=None)`（surface=ASGI app 或 base URL；repository=状态仓路径）。实现改名 → refreeze。
3. **错误码钉名**：freeze 门 c2.interfaces_invalid / c2.interfaces_conflict / c2.interfaces_missing；conformance c8.conformance_field_missing / field_unexpected / type_drift / status_mismatch / auth_mismatch（status=允许位不变码不符；auth=允许/拒绝位反转）。实现想改名 → refreeze。
4. **错误码族归属**：REQ-1 原文"c2/c3 族错误码"，起草统一钉 c2 族（interfaces 属契约结构域）；若认为部分应归 c3 → 裁决。
5. **事件对账口径**：起草按「repository 内 events.jsonl 全部该类型事件逐项校验；零事件跳过」。备选口径（仅本任务事件 / 仅本次 verify 新产生事件）→ 裁决。现行口径已实证：signet-dev-state 全仓 28 条 task.submitted payload 均为 {report, evidence:[{path,sha256,size}]}，本任务自身验收对账可过。
6. **探测凭据合成**：user_token=验收场境操作者令牌、sigt=为在验任务现场签发、session_cookie=临时探测账号现场建立、anonymous=无凭据；unprobeable 族报告 skip 不算失败。远程被测实例（SIGNET_BASE_URL 模式）凭据供给未落笔；**写端点正向探测副作用问题未解**（范式示例只选读端点回避）——建议入 enhancement 跟进，不挡本期。
7. **T12 自身 dogfood**：本任务 contract 携带真实活体面 interfaces 声明（3 端点 EP-01 /api/tasks/{task_id}/events、EP-02 /api/inbox、EP-03 /api/health；2 表单 FORM-01 /login、FORM-02 /tasks/new；1 事件 EVT-01 task.submitted），是首个非 null 冻结件，验收时 conformance 对自身实跑。若认为首任务不宜自担此风险 → 裁决改 null + 示例移至规范文档（需 refreeze）。起草已逐字段核对现行活体面（含 /api/health 非 ok() 包装、登录页 input 无 type 默认为 text、sigt 正向探针须签发给在验任务）。
8. **规范锚文本**：机测锚「T12」字样（doc 指引「示例见 T12 冻结契约 interfaces 段」）；operator 调整措辞时同步用例锚（refreeze）。

## 环境残留
- 私有 HOME：workspaces/t12-draft/.home（spec-t12 的 client.json）。
- 领取路径：派活卡 sigt（workspaces/t12-draft.sigt）直 claim（Draft 放行，claim_authoritative），租约至 2026-11-14T02:04:53Z；事件归因 actor=nfsnyy（sigt 签发人），执行者标签 spec-t12 经 --on-behalf-of 落 obo。
- 全程 in-proc 直调，平台代码零改动；无新增常驻进程、无端口占用（未起任何服务实例；8000 常驻实例非本会话所起、未动）。
- spec-t12 账号为本会话新建（工作区 .home 下 users.json），验收后可 disable；口令由 spec-t12 会话本地留存，未外发。
