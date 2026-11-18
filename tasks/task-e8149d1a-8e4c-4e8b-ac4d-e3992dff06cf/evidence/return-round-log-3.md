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
