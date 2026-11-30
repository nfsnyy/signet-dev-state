---
{
  "created_at": "2026-11-27T09:52:05.966Z",
  "lease": {
    "claimed_at": "2026-11-30T00:35:55.854Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-01T00:35:55.854Z",
    "proposal_id": "proposal-810a985d-dd30-4980-94f0-cf5f23b1f2b6"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-6548ed80-72f0-465d-832a-e20db31f9c04",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "78d1975626c7d6abaa9ef0d62ec63019e3084401b34ecbaf3c62510ab79c9979",
      "version": "1"
    },
    "contract": {
      "sha256": "65abeb83a291f15cad3c641e52a0902c68a06a5cef370a17e80658ed1f36e440",
      "version": "1"
    },
    "mapping": {
      "sha256": "5801710bdf0ff78d478ed8304671fbfb2ec7d1855b5679913f3653fe0399913a",
      "version": "1"
    },
    "spec_id": "spec-6548ed80-72f0-465d-832a-e20db31f9c04"
  },
  "state": "In Progress",
  "task_id": "task-8c1387d5-e0f6-40c1-92fe-59a717b5da5a",
  "title": "T28 claim/sigt 安全模型修正（REQ-10：claim 人的授权+sigt 身份派生）",
  "updated_at": "2026-11-30T00:35:55.854Z"
}
---
# T28 claim/sigt 安全模型修正（REQ-10：claim 人的授权 + sigt 身份派生）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = remote-platform-usage 的 REQ-10（含 2026-11-25 两修正案），机测覆盖其点名五面；凭据语义遵循 operator-session-credentials 权限矩阵，不重复建设；independent-tester-role 的 tester 权限语义列为裁决项（§8-1），不起草定死。

## 1. 背景与债务口径

- **实害事件（2026-11-25，修正案一）**：编排账号经共享 HOME 串身份完成权威 claim（task-1dd8437e 租约被 agent-t23 抢占后作废），暴露两点缺口：
  1. `claim_authoritative`（aidev/service/claims.py:40）对 claim 主体**零鉴权**——任何登录账号（含 agent-*/spec-* 编排账号）可 claim 任意 Draft/Ready 任务；
  2. sigt 可无租约重 claim / Draft 抢占——`claim_with_sigt`（claims.py:137）在 `state in ("Ready","In Progress") and not events` 分支（:190-211）对无活跃租约任务落新 `task.claimed`，Draft 抢占同路径。
- **身份派生原则（修正案二）**：sigt 是 claim 的产物，其身份一律从任务 claim 记录派生，任何凭据不得携带调用方自由填写的身份字段：
  1. claim 响应必携带该任务 sigt（claim 与铸票同一动作；`claim_authoritative` :88 已携 `handoff_token`，本案保持并纳入判据）；
  2. sigt-reissue 收敛为仅按 task_id 由最近一次 claim 记录确定性重铸，**取消自由 --actor**（更换执行者走 claim 委托转交通道）——现行 `task_sigt_reissue_endpoint`（aidev/web/routes_tasks.py:144-156）按请求体 `body.actor` 自由铸票，CLI `sigt-reissue --actor` 为 required（signet_client/cli.py:158），均为本案修正点；
  3. 签发时钉死执行者身份，agent 会话凭票工作、**零平台登录**，编排账号退出 agent 任务面（入场协议修订见交付⑤）。
- **T28 起草轮实害标本（2026-11-27，本任务入场实况）**：operator 派活 sigt 误铸 actor=spec-t28（应为签发人 nfsnyy、执行者走 --on-behalf-of），sigt actor ≠ 租约持有人（claims.py:170）正中 `claim.lease_active`，委托转交路径（:172）未触发；重铸后 takeover 通畅（task.claimed actor=nfsnyy obo=spec-t28）。该教训已入 hints.md，REQ-10 落地后此类错票问题自然消亡（身份派生自 claim 记录）。
- **安全模型变更属性**：本案触碰 safety-veto 面（安全红线）——强度指派逐条提案于 §7-9 并整体列裁决项 §8-3，由 owner 裁定。

## 2. 交付

### 交付①：权威 claim 人本人授权主体门禁（REQ-10 主文）

`POST /api/tasks/{task_id}/claims` 无 workspace 路径（`claims_endpoint` → `claim_authoritative`）增加授权主体校验：

- **交互会话（kind=user）actor 为编排账号标签（`agent-*`/`spec-*` 前缀，最终清单见裁决项 §8-4）→ 403 拒绝**（提案错误码 `authz.claim_human_only`），权威账本零副作用（无事件、无状态/租约变更、无 git 提交）。
- owner/operator 交互会话 claim Draft/Ready → 受理（200），**受理时记录请求体 on_behalf_of（缺省=凭据身份）于 task.claimed 事件——签发时钉死执行者身份**（现行 `claims_endpoint` 无 workspace 路径丢弃 body obo，`claim_authoritative` obo 恒=actor，本案修正）；响应必携 `handoff_token`（该任务 sigt，actor=凭据身份=签发人，claim 与铸票同一动作）；响应七键（T27 恰增 package 后）语义与类型不回退。
- Draft 编排预冻结领取（T6 语义）对**人本人授权主体**保持受理；与"零租约拒收"的边界措辞见裁决项 §8-2。
- PAT 路径：凭据矩阵归属 operator-session-credentials，本案**不自建** scope。现行 `pat_path_allowed`（aidev/web/authnz.py:160）对 claims 端点一律 403 `authz.pat_scope_denied`，保持；若 owner 裁定"owner/operator 的 PAT 可 claim"，由矩阵增相应 scope 后本案同步放行（裁决项 §8-5）。

### 交付②：sigt 无租约拒收（REQ-10 主文）

`claim_with_sigt` 收敛：

- **无活跃租约任务出示 sigt → 拒绝（提案 403 + `claim.not_claimed`，REQ-10 点名错误类）+ 零副作用**（无 `task.claimed`/`lease.*` 事件、无状态/租约变更、无包写入）。覆盖：Ready 无租约、Draft、Void/Done、**租约已过期**（未被 `collect_expired_leases` 清收前同样拒收）。
- **删除两条路径**：无租约重 claim（现行 :190 分支）、Draft 抢占。
- **保留路径**（既有行为不回退）：In Progress + 活跃租约 + `claimed_by==sigt.actor` + 委托人与最近一次 claim 一致 → `lease.renewed`（+24h）；委托不一致 → 委托转交（新 `task.claimed`）。
- 既有 submit/block/enhancement 租约卡控（`submit.lease_expired`/`lease_owner_mismatch`，aidev/service/submissions.py:25-56）不回退。

### 交付③：sigt-reissue 按 claim 记录确定性重铸（修正案二）

`task_sigt_reissue_endpoint` 收敛（T23/REQ-5 授权面不回退：仅本人登录、sigt/PAT 403 `authz.operator_only`、动作落 service-audit.jsonl）：

- 仅按 task_id 重铸：actor = 该任务**最近一次 `task.claimed` 事件的 actor**（签发人，AC-16 问责锁定），repo = 任务所属项目 project_id；**请求体所携带的 actor 字段一律不采纳**（自由 --actor 取消：服务端派生优先；CLI `sigt-reissue --actor` 参数移除）。
- 响应 `{task_id, actor, repo, sigt}` 回显 actor/task 供操作者核对（修正案一"签发时回显"保持）；同参数重发逐字一致（T23 确定性不回退）。
- 无 `task.claimed` 记录的任务 → 拒绝（提案 409 + `claim.not_claimed`，码名裁决项 §8-6）。
- **obo 派生补强**（凭票零登录的前提）：`claim_with_sigt` 的 on_behalf_of 缺省时回落**最近一次 claim 记录的 obo**（现行回落 sigt.actor，见 hints.md :191 事故链），保证执行者零登录接管时归因正确。

### 交付④：越权零副作用（REQ-10 机测面）

全部越权探针（错任务 sigt→`authz.task_mismatch`、跨项目 sigt→`authz.project_denied`、sigt 打 operator 面端点→`authz.operator_only`、编排账号 claim→`authz.claim_human_only`、无租约 sigt→`claim.not_claimed`）统一红线：HTTP 4xx 且**权威账本零变更**（events.jsonl 行数不变、任务 metadata 不变、无租约创建、无 git 提交）。拒绝尝试是否落 service-audit.jsonl 见裁决项 §8-7（默认：授权拒绝不落审计，审计仅管理动作）。

### 交付⑤：双 skill 与机测锚同步修订（修正案二"凭票零登录、编排账号退出 agent 任务面"的合同面）

- **operator skill**（skills/aidev-operator/SKILL.md）：
  - §1 岗位边界 do-list 删"环境与账号维护（8000 服务、**agent-tN 账号建/停**）"中的账号建/停职责（现行 :20 行区；8000 服务维护保留）；
  - §4 生命周期流程行删"**建 agent-tN 账号** + 签实现 sigt"中的建号步骤（现行 :117 行区）；
  - §7.9 返场指令四要素的**身份要求改 sigt 单轨**："login 谁 / --on-behalf-of 谁 / 私有 HOME 防 client.json 串身份"改为"凭票（sigt）入场、无 login、无 agent 账号"（现行 :145 行区）；
  - references/dispatch-card.md 入场段删 `login` 命令行，身份要求同步 sigt 单轨。
- **agent skill**（skills/aidev-agent/SKILL.md）：
  - §1 动词表 `login` 行改写——令牌不再作为执行者身份来源（现行 :33 行区；动词去留见裁决项 §8-8）；
  - §1.1 登录与凭据节改"凭票零登录"表述（现行 :49 行区）；
  - §1.2 handoff 入场协议改为"claim --handoff 直起"（删除先登录依赖）；
  - §6.2 收尾删"清理编排残留（……编排账号）"中的编排账号项（现行 :115 行区）。
- **机测锚**：tests/test_operator_skill.py 与 tests/test_skill.py 既有断言同步新纪律，旧 login/账号纪律断言不得残留；**不新增测试方法**（T26 计数钉 34/41/75 面不回退；若实现轮认定必须新增 → 裁决项 §8-9，按 #52 口径）。
- 判据承载：AC-06 机测案（case-skill-anchor-sync）对双 skill 与双测试文件静态走查。

### 配套：hints 退役候选清单（AC-07【人工】）

task-draft 随附退役候选（close 摘要逐条处置，不在本案删改 hints.md）：
- client.json 串身份类：`私有 HOME 防串身份（:36）`、`共享 HOME client.json 串身份实害（:123）`、`sigt 委托流 agent 腿必须先 login（:191）`——凭票零登录落地后自然消亡；
- 账号生命周期类：`编排用例自建账号（:34）`、`重 login 校正身份（:54）`、`返场卡身份行逐任务核对（:85）`；
- 铸票教训类：`sigt actor=签发 operator（:186）`——REQ-10 落地后改写为"已固化"注记。

## 3. 接口

contract.interfaces 显式 null——本案无新增端点；claims/sig 端点为既有面（沿 T22 裁决，claims POST 不入 interfaces 声明），形状符合性由机测案守护。操作集 operation_set=null。

## 4. 机测规划（6 案 + task-draft.md）

| case_id | AC | 性质 | 探针与基线红理由 |
|---|---|---|---|
| case-claim-human-only | AC-01 | 目标红 | in-proc TestClient：编排账号（agent-t28a/spec-t28b）会话 claim Ready/Draft → 403 `authz.claim_human_only` + 账本零副作用（事件行数/metadata 双不变）；人本人会话 claim Ready/Draft → 200 且 handoff_token 可解析、payload actor/repo/task 对账；PAT claim → 403 `authz.pat_scope_denied`（矩阵裁决前现状保持）。基线红=编排账号 200 受理 |
| case-sigt-no-lease | AC-02 | 目标红 | sigt 任务绑定（中间件 task_mismatch 先行），"无租约"=出示**自己任务**的 sigt：任务 B 夹具 states Ready 无租约 + 直铸 sigt_B → 出示应 403 `claim.not_claimed` + 零副作用；任务 D 夹具置过期租约（未清收形态）+ 直铸 sigt_D → 出示应 403 + 零副作用；任务 A 活跃租约（真实 claim）出示 → 仍 200 `lease.renewed`（保留面）。基线红=无租约重 claim 200 落 task.claimed |
| case-sigt-reissue-derived | AC-03 | 目标红 | operator claim obo=spec-t28exec → 重发：①无 body.actor → 响应 actor=签发人（派生自 claim 记录）；②body.actor=伪造值 → 响应 actor 不变（自由 --actor 不采纳）；③重发逐字一致且等于 claim 时 handoff_token；④无 claim 记录任务 → 409 提案码；⑤sigt/PAT 重发 → 403 `authz.operator_only`；⑥CLI `sigt-reissue --actor` 子进程 → argparse 拒绝（exit 2）。基线红=响应 actor 随请求体漂移 |
| case-sigt-overreach | AC-04 | 现行即绿 | 错任务 sigt→403 `authz.task_mismatch`、跨项目 sigt→403 `authz.project_denied`、sigt 打 operator 面（/api/sync）→403 `authz.operator_only`，全部探针后双任务账本零变更。基线即绿（守护案） |
| case-handoff-delegation-regression | AC-05 | 混合 | 修正案二委托旅程：operator claim（Draft 预冻结）obo=spec-t28exec → 事件钉死 obo=执行者（基线 obo=签发人 → 红）；执行者仅凭 sigt 零登录接管（无 Bearer、无 body obo）→ obo 派生自 claim 记录 → lease.renewed 非二次 claimed（基线归因回落签发人 → 红）；换执行者携 sigt 声明 obo → task.claimed 转交（不回退）；sigt 直通道 submit 受理。主旅程基线绿、派生探针红 |
| case-skill-anchor-sync | AC-06 | 目标红 | 静态走查：operator SKILL §1 无"agent-tN 账号建/停"、§4 流程无建号步、§7.9 与 dispatch-card 身份要求 sigt 单轨锚在场且"login 谁"消失；agent SKILL §1.1 凭票零登录锚在场、§1.2 无先登录依赖、§6.2 无编排账号清理项；双测试文件无旧纪律锚。基线红=skill 尚未修订 |

拆案评估（§2.2）：六案均 in-proc/静态走查，起草轮冒烟实测 0.0–34.0s（case-skill-anchor-sync 0.0s / case-sigt-reissue-derived 13.1s / case-claim-human-only 17.5s / case-sigt-overreach 20.5s / case-handoff-delegation-regression 24.3s / case-sigt-no-lease 34.0s），均低于 45s 拆案线，不拆案、不声明自定义 timeout。

## 5. 验收字面环境与红态说明

- `SIGNET_BASE_URL`=被测服务自引用；本案六案全部 in-proc（TestClient 起应用实例或静态走查），不占用 8000、不需活体服务（与 T27 in-proc 五案同口径）。
- `SIGNET_STATE_REPO`=可弃置状态仓克隆（字面环境钉名；本案夹具自建绑定仓，不读状态仓内容）。
- `SIGNET_PLATFORM_REPO` 只定位被测代码（in-proc 夹具 sys.path 与 CLI 子进程探针），禁硬编码绝对路径。
- allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
- 终态 verdict 纪律（§2.4 锚）：六案终态 ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
- 分层归类（T26 口径）：本案六案全部集成层；平台既有快速层 34 案**零新增方法**（test_operator_skill/test_skill 仅断言内容修订）；回归口径=快速层全绿 + 集成层影响面关联子集（禁"全量回归"无差别措辞，§2.3）。
- 红态声明：case-claim-human-only / case-sigt-no-lease / case-sigt-reissue-derived / case-skill-anchor-sync 目标红=缺失能力本身；case-sigt-overreach 现行即绿（守护）；case-handoff-delegation-regression 混合（主旅程绿、零登录 obo 派生探针红）。起草轮冒烟逐案实测记录随证据提交。
- 基线 HEAD=5f6202a（T27 已落地）；本案 code_class=false（实现面=aidev/ 服务代码 + signet_client CLI + 双 skill + 两测试文件，均 builtin，过渡纪律 freeze 裁定 false）；不 freeze、不宣布完成。

## 6. 边界

- 不动 claims 响应七键语义与类型（T27 面不回退）；不动 T17 项目绑定校验；不动 T23 reissue 授权面（仅登录用户可重发、审计落痕）。
- 不实现 operator-session-credentials 的 PAT scope 扩展（矩阵归属该需求，本案仅遵循；裁决项 §8-5）。
- 不起草 tester 角色权限语义（独立 tester-role 草案的预留诉求，本案仅列裁决项 §8-1）。
- 不删改 hints.md（仅列退役候选清单，close 摘要处置）；不删除 agent 账号体系本身（退役节奏属 operator 决策，裁决项 §8-8）。
- 不改提案式 workspace claim（`claim()`，claims.py:15）语义——编排账号在提案式路径的面外语义见裁决项 §8-10。
- 不新增 platform unittest 方法（默认；例外走裁决项 §8-9）；冻结机测案是本案回归唯一承载。
- 不做 REQ-9 净室端到端（独立排期）；不做客户端自更新。

## 7. 设计决定（起草方提案，待 operator/owner 裁定）

1. **编排账号判定=标签前缀** `agent-*`/`spec-*`（REQ-10 原文"agent-*/spec-* 等"）；"等"的最终清单与是否引入账号角色元数据 → 裁决项 §8-4。
2. **403 错误码提案** `authz.claim_human_only`（与 `authz.operator_only` 同族）；无 claim 记录重发提案 409 + `claim.not_claimed`。码名 owner 可改 → 改则 refreeze。
3. **AC 强度提案**：AC-01/AC-02 标 **safety-veto**（失败=编排账号夺任务/死票夺任务，安全红线，失败必须当场喊停）；AC-03/04/05/06 标 must；AC-07 人工 must。整体列裁决项 §8-3。
4. **obo 派生优先级**：请求体 obo（合法别名）优先，缺省回落最近一次 claim 记录 obo（替代现行回落 sigt.actor）——保证凭票零登录接管归因正确，同时保留委托转交通道的换执行者能力。
5. **零副作用的账本口径**：events.jsonl 行数 + 任务 metadata + git HEAD 三不变；审计日志不算副作用、默认不落拒绝记录（§8-7）。
6. **CLI 参数面**：`sigt-reissue --actor` 移除（argparse 硬拒）；`claim --handoff` 流程不读 client.json 登录态；agent 其余动词维持 sigt/工作区附带现状（verbs 面修订随 §8-8 裁定）。
7. **interfaces 显式 null**：沿 T22 裁决；operator 若要求补声明 → refreeze。
8. **code_class=false**：实现面全 builtin，五段 submit、无 ship 推送。

## 8. 裁决请求（必列，等 operator/owner 裁定）

1. **tester 角色 claim/sigt 权限语义**（independent-tester-role REQ-4 预留）：tester-tN 标签是否纳入"编排账号 403"前缀清单，或留独立矩阵位——本案仅登记，不自行定死。
2. **Draft 可 claim 边界**（operator 2026-11-27 回执点名）：`claim_authoritative` 的 Draft 受理（T6 编排预冻结领取）与 REQ-10"删除 Draft 抢占路径"的边界措辞——本案提案：抢占=sigt/无租约通道，人本人授权主体的 T6 预冻结领取保留；owner 裁定。
3. **AC 强度指派**：§7-3 的 safety-veto 提案（AC-01/AC-02）是否照准。
4. **编排账号前缀清单**：`agent-*`/`spec-*` 之外是否含 `tester-*`/`bot-*` 等；或改账号角色元数据（users.json 加 role 字段，改动面更大）。
5. **PAT claim scope**：owner/operator 的 PAT 是否获得 claim 能力——本案默认维持 403（矩阵未授）；若授，scope 名称与归属由 operator-session-credentials 矩阵裁定后本案同步。
6. **重发错误码**：无 claim 记录任务重发，提案 409 + `claim.not_claimed`（与②同族）；码名裁定。
7. **拒绝留痕**：越权 claim 尝试是否落 service-audit.jsonl（默认不落；若落，动作名与字段由 owner 定）。
8. **agent 账号体系退役节奏**：agent CLI `login` 动词去留（保留兼容 vs 删除）、agent 账号是否停止新建/逐步停用——hints 退役候选的处置时序（close 摘要 vs 独立任务）。
9. **unittest 新增例外**：若实现轮认定必须新增测试方法（#52 口径），按 T26 计数钉演化处置并标记——默认不新增。
10. **提案式 workspace claim 的编排账号语义**：`claim()` 提案路径（T18 兼容流）是否同禁编排账号（sync 闸）——本案默认不动、不在机测面。
11. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
