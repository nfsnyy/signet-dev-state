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
