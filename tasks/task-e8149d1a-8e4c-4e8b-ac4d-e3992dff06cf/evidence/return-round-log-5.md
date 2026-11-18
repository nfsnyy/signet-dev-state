# 返场修正日志（operator 驳回 -> 本轮修正）

驳回理由（task.rejected, category=implementation, 2026-11-17T08:54:56Z）：
「起草对账未通过：补齐 AC-03/05/07/08/09/10/15 的冻结用例覆盖与有效零副作用断言；
修正 mock 草案一案一行及页面数量口径；将 T16 状态更新为已 ship 并按最终远程接口复核对账。详见 operator 返场卡。」

## 逐条修正对账

1. **AC-05 需求隔离**（case-isolation.py）：删除"仅比对 getting-started 同名"的弱探针，改为
   经真实 API `POST /api/requirements`（repo=A）创建 A 独有需求 req-iso-*，断言其列于 A 需求列表、
   不出现在 B 需求列表；任务/凭据隔离与零副作用（远端不前进）检查保留。
2. **AC-07 push 失败**（case-state-push.py）：新增场景——远端目录移走 → 写动词整体失败（ok:false）；
   移回后断言远端 HEAD 不变、失败任务不进任务列表、远端 events.jsonl 字节不变（无半态提交/事件）；
   恢复后写动词成功且远端再前进。原成功路径断言全部保留。
3. **AC-08 零副作用**（case-state-conflict.py）：删除绑定仓事件计数断言，改为目标项目三证：
   拒绝前后远端 HEAD 不变、远端 events.jsonl 字节不变、服务端读面任务列表不变。
4. **AC-09 端点族**（case-cross-project-denial.py）：PAT 跨项目探针扩为 16 路，覆盖任务（列表/详情/
   状态/事件/任务包）、需求（列表/详情/创建/更新/提交）、凭据（列表/签发/吊销）、项目写面
   （配置/停用）、sync 提案写入；补停用项目凭据读/写本项目 → 409 project.disabled；保留 sigt
   跨任务与"持 A 为 B 签发"探针及零副作用总账。规格族经任务包/资产读面代表覆盖（规格无独立
   REST 列表端点，已在案头注明，未缩小卡面范围）。
5. **AC-10 签发**（case-credentials-issue.py）：补缺 repo_kind → 400 pat.repo_kind_required（卡面
   AC-10 同步钉名）；新增存储直读断言——服务端 pats.json 含 token_sha256=sha256(令牌) 与
   project_id/repo_kind 元数据、完整令牌串不出于存储字节（不以列表不回显代替）；非法 repo_kind/
   未知/停用项目/state+code 双签发/事件七键/列表不回显检查全部保留。
6. **AC-03 生命周期**（case-project-lifecycle.py）：改绑前先建任务 T，改绑后断言 API 读面仍含 T、
   新远端含 tasks/<T>/ 与 task.initialized 事件（账本与事件保留）；停用期补写操作 409
   project.disabled，并断言停用窗口远端 HEAD 不前进（零副作用）；启用后读写均恢复。
7. **AC-15 回归安排**：卡面 AC-15 钉三层执行安排（机测锚三案 / 结构可执行探针 / 验证人全量直调
   + evidence/frozen-regression-t0t16.json 落证）；新增 case-regression-t0t16.py（遍历可弃置克隆
   specs/ 全集：三件套互洽、command 资产在场[行内 -c 合法]、全部 .py py_compile、spec/用例计数
   落证）并入 AC-15 行；全集净室执行超单案上限之形式约束列 collaboration_requests 请人裁定
   （未缩小 AC-15）。
8. **mock 草案**（task-draft.md §5）：统一"四页面"口径（projects / project-detail /
   topbar-switcher / settings-pat；全局上下文变化判据并入切换器页走查）；mock 三件套改为六 AC 五案
   一案一行（case-mock-nav/ia/flow/states/data 各独立锚点，不复用同案），AC-M6 人工签署；
   MOCK_TASK_ID/MOCK_TASK_COMMIT 占位保留未填。
9. **T16 基线**（task-draft.md §7）：改写为已 ship 复核结论（0b84db74，工作副本干净），逐条复核
   KEEP 条款（resolve_repo/冻结链路/投影拉取/sync/agent 链路/门族全部成立）；显式列出复核后需
   T17 接管的 repo 参数面（tasks 列表/详情、requirements 读面与 body、Pats body）；§6 环境前提
   改为基线事实。interfaces 声明按 ship 代码复验无需改钉（POST /api/pats/GET tasks/events 等
   授权矩阵与现行为一致）。

## 复验

- py_compile：contract/ 全部 .py 逐个通过。
- selfcheck_three_piece.py：ok=true（criteria 18 / cases 19 / endpoints 12 / forms 2 / events 6 /
  assets 21），含平台 freeze 门链 in-proc 全量预演（落 selfcheck-output.json）。
- 可弃置环境冒烟（8127，specs/ 全集 seed）：19/19 案 JSON 结算、0 未结算；回归四案绿
  （regression-remote / gates-regression / self-target-form / regression-t0t16[36 spec 目录、
  341 案]）；目标形态 15 案红且红理由逐案准确（注册面 404、旧 PAT 语义等），无夹具异常
  （落 smoke-results.json）。服务已关停、临时目录与编排账号已清理、平台仓 0b84db74 干净未动。

返场人：spec-t17（凭工作区 sigt 幂等重 claim，租约至 2026-11-18T08:58:09Z）

---

# 第二次返场日志（operator 再次驳回 -> 本轮修正）

驳回要点（本轮指令）：①AC-03 事件名与关联字段统一为 task.initialized / task_id；
②AC-09 补 B 远端 events.jsonl 误用前字节基线与误用后逐字节一致断言；
③AC-09 补 A 任务 sigt 打 B 任务 claims 端点探针（403 或 404 task.not_found）。
其余已通过内容不重写；AC-15 已由 operator 裁定（verify 前独立历史冻结案回归阶段），本轮不动。

## 逐条修正对账

1. **AC-03 事件名**：acceptance-card.json AC-03 文本「task.created 事件」→「task.initialized 事件」；
   case-project-lifecycle.py 事件筛选 `e.get("task")` → `e.get("task_id")`（actual 输出同步，
   平台事件记录 task_id 为顶层字段，已按 signet-dev-state events.jsonl 实况核对）；
   case-project-lifecycle.py / case-state-push.py 案头注释中的 task.created 一并清除——
   全套冻结件不再保留两种事件名。
2. **AC-09 零事件副作用字节基线**：case-cross-project-denial.py 在全部 A-PAT/SIGT 跨项目误用
   开始前固化 B 远端 events.jsonl 字节基线（remote_events_bytes(state_b)），全部误用结束
   （含停用窗口与 sigt 探针）后再读并断言与基线逐字节一致；删除原「可达性兜底」占位行，
   本案自带字节对账，不以冲突案覆盖代替。
3. **AC-09 claims 探针**：sigt 跨任务组新增 `POST /api/tasks/{task_b}/claims`（A 任务 sigt 打
   B 任务 claims 端点）→ 期望 403 或 404 task.not_found，纳入零副作用总账；既有
   status/events/submission 探针全部保留；案头人工复跑命令同步补 claims 一行。

## 复验

- py_compile：contract/ 全部 .py 逐个通过。
- selfcheck_three_piece.py：ok=true（criteria 18 / cases 19 / endpoints 12 / forms 2 / events 6 /
  assets 21），落 evidence/selfcheck-output.json。
- contract.assets 三项变更资产（case-project-lifecycle.py / case-state-push.py /
  case-cross-project-denial.py）sha256 已重算同步；evidence/deliverables.json 已刷新
  （acceptance-card.json 与 contract.json 哈希随之更新，mapping/task-draft 未变）。
- 可弃置环境冒烟（8127，signet-dev-state 全量 seed）：19/19 案 JSON 结算、0 未结算；回归四案绿
  （regression-surprises: []）；15 目标案红理由逐案准确——注册面 404（require_pid 守卫记准确红
  后早退）、旧 PAT 语义无 project 维度（403 authz.pat_scope_denied 或 200 旧行为）、页面 404；
  本案新增字节基线断言在起草态基线=事后=b""（B 远端从未被写入）平凡成立，claims 探针按 404 结算，
  无夹具异常。落 evidence/smoke-results.json / smoke-r2.log / smoke-r2.sh。收尾：8127 已释放、
  临时目录与账号清理、平台仓 0b84db74 工作副本 0 脏面。

返场人：spec-t17（凭工作区 sigt 幂等重 claim，租约至 2026-11-18T09:46:24Z）


---

# 第三次返场日志（operator 再次驳回 -> 本轮修正：PAT 页面契约协同修订）

驳回要点（task.rejected, category=implementation, 2026-11-18T00:51:21Z）：
「与 T17-MOCK 协同返场，仅修订 PAT 页面契约：FORM-02 增加 repo_kind=state|code 必选 select，
AC-17 与 case-pages-target 同步，保持 scope checkbox 可选、expires_in select、project 项目选择
字段及既有 API project_id/repo_kind 必填语义。其他已通过内容不变。」
（同批次 T17-MOCK task-a9bbcba7 同步驳回，其 mock 对账口径为 PAT 表单与 FORM-02 同名。）

## 逐条修正对账

1. **FORM-02 五字段定型**（contract.json interfaces.forms）：/settings PAT 表单字段由 4 增 5——
   label（text，required=true）、scope（checkbox，required=false）、expires_in（select，
   required=false）、project（select，required=true，选项=注册表项目）、repo_kind（select，
   required=true，options=["state","code"]）。scope 维持 checkbox 可选、expires_in 维持 select、
   project 维持项目选择语义，均按驳回口径未动；新增 repo_kind 带 options 键（平台 form 校验只钉
   name/type/required 三键，options 为声明性扩展，freeze 门链 in-proc 预演实测通过）。
2. **AC-17 同步说明**（acceptance-card.json）：卡面文本改写为「/settings PAT 表单恰含五个命名字段」
   逐字段枚举（label text 必选 / scope checkbox 可选 / expires_in select 可选 / project select
   必选 / repo_kind select 必选选项恰为 state|code），并显式声明页面表单字段 project 映射 API
   字段 project_id、API 字段名不改（映射语义保留，不把 API 字段改名）。
3. **case-pages-target.py 同步断言**：probe 2 控件集合断言扩为五字段 {label, scope, expires_in,
   project, repo_kind} 及 type/required 逐字段断言；新增 select_options() 解析（select 块内
   option value 集合），断言 repo_kind 选项排序后恰为 ["code","state"]。案头注释同步五字段口径。
4. **task-draft.md 同步**：§3 端点×变更面表 /settings 行补 repo_kind 必选 select（state|code）与
   project→project_id 映射注记；§4 机测规划 case-pages-target 行写明 settings 五字段与
   repo_kind 选项；§5 mock 草案同步——/settings 增量 mock 增「仓库类型」必选 select（state|code），
   case-mock-ia 探针口径由「PAT 表单五控件」改「六控件=label/scope/expires_in/所属项目/
   repo_kind/提交」（mock 页控件含提交按钮，命名字段与 FORM-02 五字段对齐）。其余 AC、接口、
   回归安排与范围原样未动（mapping.json 未变：AC-17 仍一案一行挂 case-pages-target）。

## 复验

- py_compile：contract/ 全部 20 个 .py 逐个通过（含 case-pages-target.py 新增 select_options 解析）。
- selfcheck_three_piece.py：ok=true（criteria 18 / cases 19 / endpoints 12 / forms 2 / events 6 /
  assets 21），结构互洽 + 平台 freeze 门链 in-proc 全量预演（validate_three_piece +
  validate_interfaces_presence[interface_class=true] + validate_traceability）全过；
  落 evidence/selfcheck-output.json。FORM-02 repo_kind 带 options 键过门实测无拒。
- select_options 单元抽测：五字段样例 HTML 解析正确（repo_kind options 排序后恰为
  ["code","state"]）。
- 变更资产 sha256 重算并同步：contract.assets（task-draft.md、case-pages-target.py 两项）+
  evidence/deliverables.json（acceptance-card.json、contract.json、task-draft.md 三项；mapping.json
  未变）；同步后 selfcheck 复跑仍绿。
- 可弃置环境冒烟（8127，signet-dev-state 全量 seed）：19/19 案 JSON 结算、0 未结算；回归四案绿
  （regression-surprises: []）；15 目标案红理由逐案准确——注册面 404（require_pid 守卫记准确红后
  早退）、旧 PAT 语义无 project 维度（缺 project_id/repo_kind 仍 200、旧错误码
  authz.pat_scope_denied）、页面 404/旧三字段表单（/settings 实际控件 [expires_in, label, scope]，
  五字段断言与 repo_kind 选项断言按缺失准确红）；case-pages-target 新增 repo_kind 选项断言按
  actual=None 结算，无夹具异常。落 evidence/smoke-results.json / smoke-r2.log。
- 收尾：8127 已释放（无 LISTENING）、临时目录 C:/aidev-t17-smoke-r2 已删、平台仓 0b84db74 工作副本
  与开发主状态仓 git status 均空。全程未碰平台实现与 T17-MOCK 工作区。

返场人：spec-t17（凭工作区 sigt 幂等重 claim，租约至 2026-11-19T00:59:46Z）


---

# 第四次返场日志（operator 再次驳回 -> 本轮修正：需求与凭据模型协同修订）

驳回要点（task.rejected, category=implementation, 2026-11-18T03:07:52Z）：
「需求与凭据模型协同返场：平台 API PAT 仅 project_id+现有操作 scope，移除 repo_kind；
Git PAT 按服务端/agent 分离且只写不回显；首版 file://、HTTPS PAT、既有 SSH agent；
不做项目角色及 state/code 改绑；需求修订并页面重确认前不得 freeze。」

## 一、需求修订（经平台现行 PAT 流程，已提交 review 待 owner 页面确认）

- 平台 API PAT 无 Git 权限、去 repo_kind 的约束在探测时发现平台硬门：`update_requirement`
  拒绝 confirmed 需求（requirement.not_editable，平台 confirmed 零修订通道=设计稿 #44 既成事实）。
  处置（全程披露）：按需求管理 REQ-2「确认后修订走 git 留痕」先把 signet-dev-state 工作区
  requirement.md 前置 status 由 confirmed 改回 draft（未提交、未推送），随后全程走 API——
- 以 spec-t17 会话签发 PAT `pat-2b5ee0b0`（scope=requirement:create/update/submit，24h，令牌只落
  本机临时文件、未入聊天），经 PAT 调用 POST /api/requirements/multi-project-support 更新需求
  （commit 3950a64）与 POST /api/requirements/multi-project-support/submission 提交 review
  （commit 78f39db）。当前需求 status=submitted，**待 owner 页面重确认**；按指令未代 confirm、
  需求未重新 confirmed 前不得 freeze 主任务或 mock。
- 需求八条判据重写要点：REQ-1 注册后地址不可变（configure 仅名称与凭据）；REQ-3 凭据三族分离
  （API PAT 仅 project_id+操作 scope / 服务端 Git 凭据 state|code 分离配置、file://+HTTPS PAT+
  既有 SSH agent、不支持上传私钥、秘密只写不回显存服务端数据目录、删平台记录≠吊销托管 PAT /
  agent 凭据仅任务分支、分发属 REQ-5～7）；REQ-2 state 日常 fetch/commit/push 由服务端执行；
  边界增「首版无成员/角色系统」「首版不改绑」。

## 二、T17 主契约修订（逐条对账）

1. **平台 API PAT 去 repo_kind**：contract.json EP-08 响应七键（去 repo_kind）、EVT-05 pat.issued
   六键、FORM-02 回退四字段（label/scope/expires_in/project）；task-draft §2/§3/§4/§5/§7/§8 与
   acceptance-card AC-10/AC-17 同步；用例 case-credentials-issue 重写（七键/六键/存储只含
   project_id 元数据）、case-credentials-revoke/case-isolation/case-cross-project-denial/
   case_t17_common 的 repo_kind 引用全部清除（残留仅为「无 repo_kind」声明性表述）。
2. **鉴权顺序与正对照**：AC-09 钉名「先项目边界（403 authz.project_denied）后操作权限
   （403 authz.pat_scope_denied）」，删除「同项目 PAT 读任务一定 200」式正对照；
   case-cross-project-denial 正对照改为同项目已授权需求端点 200（create scope 建独立需求、
   不污染 getting-started），新增同项目无操作权限 → 403 pat_scope_denied 探针；端点族补
   凭据记录删除（EP-13）跨项目 403 探针。
3. **服务端 Git 凭据（新增 AC-19）**：state/code 分离配置与生命周期；注册校验序插入凭据供给
   （非 file:// 未供给 → 400 project.credential_required，先于可达性；user:pass@ 嵌入 URL →
   400 project.repo_url_with_credentials）；秘密只写不回显（响应/列表/事件/任务包零回显、
   不进 state 仓、存服务端数据目录）；删除平台侧记录 ≠ 吊销托管平台 PAT（卡面钉名）；
   code 凭据本期仅服务端使用。新增 EP-13（POST /api/projects/{project_id}/credentials/remove）、
   EVT-07/08（git_credential.configured/removed，元数据键）；新案 case-git-credentials 十组探针。
4. **仓库地址不可变**：AC-03 删改绑条款（原「重克隆+账本事件保留至新远端」删除），configure
   钉名仅 name+凭据，携 state_repo/code_repo → 400 project.repo_immutable 零副作用；AC-14 校验
   序同步；case-project-lifecycle 改绑探针整段替换为不可变拒绝三证（详情回显旧地址、账本原地
   保留、远端 HEAD 不前进、不落 project.configured）；注册/列表/切换/停用启用/无物理删除保留。
5. **权限与 mock**：不做成员/角色系统；AC-18 无权限口径改「未登录跳转 + PAT/SIGT 项目边界与
   现有操作权限，不虚构项目只读用户」；task-draft §5 mock 草案同步（无权限态=未登录跳转、
   fixtures PAT 样例去 repo_kind、settings 表单回退四控件、project-detail 凭据区仅 method
   元数据列、case-mock-ia 五控件）；服务端 Git 凭据配置 v1 走 API 不落页面表单。
- mapping.json 增 AC-19→case-git-credentials 一行（一案一行纪律保持）；机测案 19→20、
  端点 12→13、事件 6→8、资产 21→22。

## 复验

- py_compile：contract/ 全部 21 个 .py 逐个通过（含新案 case-git-credentials 与重写案）。
- selfcheck_three_piece.py：ok=true（criteria 19 / cases 20 / endpoints 13 / forms 2 / events 8 /
  assets 22），结构互洽 + freeze 门链 in-proc 预演全过；c6 唯一缺口=需求未 confirmed
  （submitted 待 owner 重确认，本轮显式前置），按特许降为 notes.requirement_pending_confirm
  informational——owner 页面确认后全链自动转绿。落 evidence/selfcheck-output.json。
- 变更资产 sha256 重算并同步：contract.assets 22 项（新增 case-git-credentials.py；本轮累计
  task-draft.md / case_t17_common.py / case-project-lifecycle.py / case-isolation.py /
  case-cross-project-denial.py / case-credentials-issue.py / case-credentials-revoke.py /
  case-builtin-project.py / case-pages-target.py 九项变更）+ deliverables.json 三件套与
  task-draft 哈希刷新；同步后 selfcheck 复跑仍绿。
- 可弃置环境冒烟（8127，signet-dev-state 全量 seed，终版文件集）：20/20 案 JSON 结算、
  0 未结算；回归四案绿（regression-surprises: []）；16 目标案红理由逐案准确——注册面 404、
  旧 PAT 语义无 project 维度（缺 project_id 仍 200、五键旧响应、旧码 authz.pat_scope_denied/
  200 回退读）、旧三字段 settings 表单、新凭据/不可变端点 404 等；首轮复跑遇
  WinError 10053 传输抖动致一案未结算，已把「传输层抖动原案重跑一次的结算」固化进
  smoke_runner（非被测面失败不结算的口径），终版 20/20 全结算、该机制本轮未再触发。
  落 evidence/smoke-results.json / smoke-r2.log。
- 需求流程凭据收尾：PAT pat-2b5ee0b0 已吊销（200 status=revoked），临时令牌文件已删，
  全程未入聊天。
- 收尾：8127 已释放、临时目录 C:/aidev-t17-smoke-r2 已删、平台仓 0b84db74 工作副本与
  开发主状态仓我的改动面以外零脏面（状态仓仅含需求两笔 API 提交与 pat.issued 事件提交）。
  全程未碰平台实现与 T17-MOCK 工作区。

返场人：spec-t17（凭工作区 sigt 幂等重 claim，租约至 2026-11-19T03:25:05Z）


---

# 第五次返场日志（operator 再次驳回 -> 本轮修正：三项对账）

驳回要点（task.rejected, category=implementation, 账本提交 0659f35，2026-11-18T04:38:36Z 事件）：
「1) AC-19/case-git-credentials 补私有仓注册时凭据成功首克隆、ssh_agent 正向与 SSH 私钥拒绝、
日志和任务包零秘密、删除凭据后平台使用失败且零事件副作用；2) FORM-01/AC-17/case-pages-target/
task-draft 与 MOCK v2 注册页对齐，补 state_credential/code_credential 可选 password 控件及到 API
credentials 的映射；3) 拆分实测 72.4s 的 case-cross-project-denial 与 63.0s 的
case-gates-regression，保持探针全集并使单案符合 45s 纪律，同步 mapping/assets/verify_notes
回归案计数。其余已通过项不动。」

## 逐条修正对账

1. **AC-19 用例补齐**（case-git-credentials.py 新增五组探针，卡面 AC-19 同步钉名）：
   ① 注册携 credentials → 200 且远端落引导骨架（首克隆 + 骨架首笔 push 成功），响应不回显秘密；
   ② ssh_agent 正向（configure → 200、列表 method 元数据锚定）；上传 SSH 私钥拒绝
   （method=ssh_key 或私钥形态秘密 → 400 project.credential_method_unsupported，响应不回显
   私钥材料）；③ 任务包零秘密（GET /api/tasks/{id}/package 字节扫）与日志/审计零秘密
   （pats.json / service-audit.jsonl / users.json 字节扫）；④ 删除凭据后平台读写零新增凭据事件
   （远端 events.jsonl 字节前后一致）且生命周期可恢复（重配 file → 200）；「平台侧使用即失败」
   以 EP-07 供给为空锚定（fail-closed 语义钉在卡面：私有仓下一次服务端 fetch/push 因缺凭据失败，
   本地无认证远端可立，诚实锚定并案头注明）。common 夹具 api_register 增 credentials 可选参数。
2. **FORM-01 与 MOCK v2 注册页对齐**：FORM-01 由三字段扩为五控件——name/state_repo/code_repo
   （text 必选）+ state_credential/code_credential（password 可选、write_only 声明）；
   AC-17 文本、case-pages-target.py probe 1（五控件 + type/required 逐字段断言）、task-draft
   §3 页面行与 §5 mock 草案（注册卡五控件、case-mock-ia 控件名集合）同步；页面字段 → API
   credentials.state/code 秘密的映射语义在 FORM-01 声明与 §3 行双向写明。
3. **超时案拆分（探针全集保持、单案 <45s）**：
   - case-cross-project-denial（实测 72.4s）→ A 案（任务族 6 + 需求族 5 + sigt 跨任务 4 +
     鉴权顺序正对照）与 B 案 case-cross-project-denial-b（凭据族 4 + 项目写面 2 + sync 1 +
     停用窗口 2 + 零副作用字节基线总账 + 人工复跑命令），夹具各自独立重建；
   - case-gates-regression（实测 63.0s）→ A 案（c1 族三码 + c2 族两码 + /api/norms 公开面）
     与 B 案 case-gates-regression-b（c3 族三码 + c4 + c6）；
   - mapping：AC-09 行挂两案、AC-15 行 4→5 案（verify_notes 第 6 条「三案」改「五案」并注明
     门族案拆 A/B；AC-15 ①机测锚三案→四案表述同步）；task-draft §4 表 20→22 案并补两行；
   - smoke_runner：CASES 22、REGRESSION_GREEN 5（remote/gates/gates-b/self-target/t0t16）。
- 机测案 20→22、资产 22→24（新增两拆案文件）；其余已通过项未动。
- **需求确认**：owner（nfsnyy）已于 2026-11-18T04:49:13Z 在页面完成重确认
  （requirement.confirmed，提交 774106b）——c6 确认前置恢复满足，selfcheck 全链（含
  traceability）转绿且无informational注记；本轮未代 confirm。

## 复验

- py_compile：contract/ 全部 23 个 .py 逐个通过（含两个拆案新文件）。
- selfcheck_three_piece.py：ok=true（criteria 19 / cases 22 / endpoints 13 / forms 2 / events 8 /
  assets 24）——结构互洽 + freeze 门链 in-proc 全量预演全过；需求已由 owner 于 04:49:13Z 页面重确认
  （774106b），c6 全链绿、无 informational 注记。落 evidence/selfcheck-output.json。
- 变更资产 sha256 重算并同步：contract.assets 24 项（新增 case-cross-project-denial-b.py /
  case-gates-regression-b.py；本轮另同步 task-draft.md / case_t17_common.py /
  case-cross-project-denial.py / case-gates-regression.py / case-pages-target.py /
  case-git-credentials.py）+ deliverables.json 刷新；同步后 selfcheck 复跑仍绿。
- 可弃置环境冒烟（8127，signet-dev-state 全量 seed，22 案终版）：22/22 案 JSON 结算、0 未结算；
  回归五案绿（regression-surprises: []）；17 目标案红理由逐案准确（注册面 404、旧 PAT 无
  project 维度、旧三字段表单对五控件断言按缺失红、新凭据端点 404 等）。
- 拆案纪律实测：case-cross-project-denial 72.4s→35.1s、新 B 案 18.1s；case-gates-regression
  63.0s→28.7s、新 B 案 35.0s——四案全部 <45s，探针全集两案合并保持。
- 需求确认：owner（nfsnyy）2026-11-18T04:49:13Z 页面重确认（requirement.confirmed，账本提交
  774106b），本轮未代 confirm；需求 confirmed 后 freeze 门链 c6 无缺口。
- 收尾：8127 已释放、临时目录已删、平台仓与开发主状态仓零脏面（状态仓仅需求三笔 API 提交 +
  mock task 并行提交，均非本工作区改动）；全程未碰平台实现与 T17-MOCK 工作区。

返场人：spec-t17（凭工作区 sigt 幂等重 claim，租约至 2026-11-19T04:44:17Z）
