---
{
  "created_at": "2026-11-23T06:25:51.251Z",
  "lease": {
    "claimed_at": "2026-11-24T00:55:27.486Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-25T00:55:27.486Z",
    "proposal_id": null
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "multi-project-support",
  "spec_id": "spec-d2f55adc-278e-47b7-8af7-6a2528941f4e",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "fa523b738b099e7b44f72782eb9b2171ba03cd5ceeec5f6ae80d666876118bcb",
      "version": "2"
    },
    "contract": {
      "sha256": "46b024feea4e6df6c395fbb45b7bdd28f6af7fffa6ff7118ddcca6b5df6ea3ec",
      "version": "2"
    },
    "mapping": {
      "sha256": "6ae8e3236f97c0fcedf48ba8160bede881ad5771502bc6ebae540529fb07113c",
      "version": "2"
    },
    "spec_id": "spec-d2f55adc-278e-47b7-8af7-6a2528941f4e"
  },
  "state": "In Progress",
  "task_id": "task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4",
  "title": "T18 multi-project-support：任务分支提交、精确 commit 验收与项目代码入库",
  "updated_at": "2026-11-24T00:55:27.486Z",
  "void_reason": null
}
---
# T18 multi-project-support 任务说明（起草草案，随 freeze 吞并进账本正文）

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围仅为 confirmed 需求的 REQ-5～REQ-8；T17（REQ-1～REQ-4）已 shipped commit `d97523fa9fc61225f7971e53b1a5afb7ce851bd3`。
> 本任务为 `interface_class=true`，仅改 API/CLI 与内部验收流程，不新增页面，不改变既有页面核心旅程，故不触发 mock task 前置。

## 1. 目标与最小总体方案

在 T17 的项目注册表、项目状态仓克隆和服务端 Git 凭据之上，新增 `aidev.codeflow` 作为项目代码闭环模块，串起：

1. agent 在自己执行环境的项目代码克隆上，以 `task/<task_id>` 分支和独立 worktree 实现并推送；
2. submit 报告新增 `code` 对象，平台用该项目的服务端 code 凭据 fetch 并校验精确 commit；
3. verify 在服务端数据目录创建源 commit 的独立 detached worktree，并预演合入当前 `main`；
4. close --ship 只推送 verify 已验收的预合并 commit，不再收集任何工作副本杂项；
5. 状态账本记录 project、code repo、源 commit、主分支基点和最终入库 commit；
6. owner 最终用真实新项目完成 REQ-8 人工全链路走查。

不新建代码仓注册表。T17 已限定一个 project 只有一个 code_repo，因此 **`code_repo_id` 就是该任务所属的 `project_id`**。它是逻辑 id，不是 URL、路径、仓名或另行生成的随机 id；项目注册响应和项目记录不必新增重复字段。submit 时必须显式报告，平台不得从 URL 推断，也不得缺省回退到 `SIGNET_PLATFORM_REPO`。

## 2. agent 侧工作方式与凭据边界

推荐且规格要求的 agent 操作序列：

```bash
git clone <用户自行供给访问能力的 code_repo> agent-clone
git -C agent-clone worktree add -b task/<task_id> ../<task_id> main
# 只在 ../<task_id> 修改、测试、commit
git -C ../<task_id> push -u origin task/<task_id>
git -C ../<task_id> rev-parse HEAD
```

- 分支名恰为 `task/<task_id>`；同一任务重复 submit 只允许重试同一源 commit。实现被 reject 后新回合可推送该任务分支的新 tip，并以新 submit 建立新源 pin；不得写 `main`。
- 平台不提供 worktree 自动化，也不向 agent 分发 Git 凭据。用户自行使 agent 执行环境具备 clone/push 能力。
- agent 不访问项目状态仓；服务端 code 凭据不得出现在 CLI 参数、报告、证据、任务包、事件、日志或响应中。
- 平台服务端只复用 T17 `projects.get_git_credential(project_id, "code")`、`git_auth_env(project_id, repo_kind="code")` 与 `remote_auth_args()`。state/code 凭据不得互换。

## 3. submit 报告、存储与拒绝语义

### 3.1 报告结构

保留现有五段，新增第六个顶层键 `code`：

```json
{
  "implemented": "完成……",
  "executed": [{"command": ["pytest"], "output": "……"}],
  "not_executed": [],
  "deviations": [],
  "collaboration_requests": [],
  "code": {
    "code_repo_id": "project-<uuid>",
    "branch": "task/task-<uuid>",
    "commit_hash": "40 位小写 hex"
  }
}
```

- **非内置项目且已钉扎（spec_pin 非空）的实现任务** submit 必须恰含上述六键，`code` 三字段均为非空字符串；`spec_pin=null` 的起草任务继续使用既有五段报告，保证新项目需求起草/签署旅程可行。内置项目继续接受既有五段报告，平台自身既有起草/实现流程不被迫报告代码仓。
- CLI 不增加秘密参数，也不从本地 git 自动猜值：`aidev-agent.py submit --report` 上传同一报告；HTTP multipart 端点、字段和证据规则不变。
- 服务端在任务 frontmatter 增加 `code_submission={code_repo_id,branch,commit_hash}`，并在 `task.submitted.payload.report.code` 保留同值。任务元数据是后续 verify/close 的 pin，事件用于审计；二者不一致即 fail-closed。
- 同一 In Progress 回合失败 submit 可修正后重试；只有全部校验通过才翻 Implemented、清租约、落事件和提交状态仓。

### 3.2 校验顺序与错误码

先按现有规则做任务/租约/报告五段校验，再做代码校验；下列失败均不得翻状态、清租约、落 `task.submitted`、写主分支或创建验收结论：

| 条件 | HTTP / code |
|---|---|
| 非内置项目缺 `code`、code 非对象或缺任一字段 | 400 `submit.code_required` |
| `code_repo_id` 不等于任务所属 project_id（含 URL、他项目、未知 id） | 400 `submit.code_repo_mismatch` |
| commit 非 40 位小写 hex | 400 `submit.commit_invalid` |
| branch 不是合法 Git ref 短名 | 400 `submit.branch_invalid` |
| branch 合法但不等于 `task/<task_id>` | 400 `submit.branch_task_mismatch` |
| 所报分支在远端不存在 | 400 `submit.branch_not_found` |
| fetch/认证失败 | 400 `submit.code_fetch_failed`，details 不含秘密 |
| 对象不存在或不是 commit | 400 `submit.commit_not_found` |
| commit 不是所报远端分支的祖先 | 400 `submit.commit_not_on_branch` |

服务端以明确 refspec 只 fetch 所报分支到项目代码镜像的命名空间，再执行 `cat-file -e <hash>^{commit}`、全角 hash 对账和 `merge-base --is-ancestor <hash> <fetched-branch-tip>`。不得直接 fetch 任意未校验 ref，不得接受缩短 hash，不得用分支 tip 替代报告 commit。

## 4. 服务端代码副本与 verify

### 4.1 存储布局

在 T17 服务端数据目录新增与 `clones/` 分离的代码区：

- `code-mirrors/<project_id>.git`：每项目一个 bare mirror，只保存对象与远端命名空间，不作共享工作副本；
- `code-verifications/<task_id>/source`：每任务源 commit detached worktree；
- `code-verifications/<task_id>/merge`：预合并 worktree，仅服务端使用。

路径按 task_id/project_id 隔离。每次 verify 先移除本任务陈旧 worktree 元数据并重建，禁止复用 agent 工作区、内置平台仓工作副本或另一任务/项目的目录。源 worktree 必须满足 `HEAD == code_submission.commit_hash`、`git status --porcelain` 为空。

### 4.2 verify 钉扎与执行

非内置项目 verify（`--execute` 和显式 results 两种模式）在任何验收结论落账前：

1. 比对任务元数据、最近一次 `task.submitted.report.code` 与实际 fetch 对象；不一致 → 409 `verify.source_commit_mismatch`，已有 Verified 不被覆盖。
2. 创建上述干净源 worktree；机器验收、异源评审和人工走查均读取同一个不可变源 commit。runner 新增净室变量 `SIGNET_CODE_WORKTREE=<source 绝对路径>`；冻结资产仍在自己的临时目录执行，项目代码只经该变量访问。
3. fetch `origin/main`，记为 `target_base`。在 merge worktree 从 `target_base` 执行 `git merge --no-ff <source_commit>`；冲突 → 409 `verify.merge_conflict`，任务保持 Implemented，零验收事件、零远端写。
4. 合并成功所得 commit 记为 `merge_commit`，保留于服务端 mirror。`verification.initial.payload.code_verification` 记录 `{project_id,code_repo_id,branch,source_commit,target_base,merge_commit,worktree,clean:true}`；`worktree` 供验收人对账，`clean` 必须来自实际 status 检查。
5. 既有 spec integrity、机测、角色分离、conformance、ai_review、人工结果门全部保持，且都在源 pin 对账之后执行。verify 成功才进入 Verified。

内置项目继续记录和使用 `workspace_fingerprint`；项目代码任务以 `code_verification` 取代该指纹作为代码验收依据，不再以平台仓工作副本指纹代替代码 pin。

### 4.3 verify 后主分支前进与 reverify

- close 时重新 fetch main；若仍等于 `target_base`，只允许推送对应的 `merge_commit`。
- 若 main 已前进，close → 409 `ship.reverification_required`，任务保持 Verified，不推送、不 Done、不落 closed/shipped。
- operator 必须显式 `verify --reverify`（API 字段 `reverify=true`），重新执行全部机器、异源和人工确认，生成新 `target_base` 与 `merge_commit`；源 `source_commit` 不变。Verified 未携该字段仍 409 `verify.invalid_state`。
- 新基点产生冲突则按 `verify.merge_conflict` 拒绝；不得自动选择一侧、自动重验一个未给人看过的结果或在 close 内静默换 commit。

## 5. 项目 close --ship、恢复与幂等

### 5.1 路由与兼容

- 非内置项目：`aidev-operator.py close --repo <project_id> --ship` 不再调用 `signet_client.local_git_ship`，服务端 `close_task` 执行上述代码推送与账本事务。项目 API 调用天然走服务端，不依赖 operator 本机代码工作副本。
- 项目上下文执行 `close --ship` 必须显式传 `--repo <project_id>`，避免 CLI 省略 repo 时无法区分内置旧流程；省略 repo 的内置项目保持原行为。
- 内置项目：现有 CLI `local_git_ship`（含 `git add -A`）及 `workspace_fingerprint` 仅作为平台自身兼容路径保留，严禁用于非内置项目。
- 非内置项目调用既有 `POST /ship` → 409 `ship.use_close`，不另开一条可绕过 verify 的入库通道。

### 5.2 原子性边界与失败恢复

代码仓和状态仓无法组成一个 Git 原子事务，因此采用**单 ref 非强制推送 + 可重试对账**，而不是声称跨仓绝对原子：

1. close 先复核 Verified、源 pin、target_base 和 merge_commit；执行 `git push origin <merge_commit>:refs/heads/main`，禁止 force。
2. 代码 push 失败 → 409 `ship.push_failed`，任务保持 Verified，零 `task.closed/task.shipped`；main 由单 ref 非强制 push 保证不前进。恢复后重试同一 close。
3. 代码 push 成功后才以同一状态仓提交写入 Done、`task.closed` 和 `task.shipped`。若账本 commit/push 失败，任务保持 Verified、账本无半事件；重试时若远端 main 已等于 `merge_commit`，将其视为已完成的代码副作用，只补同一笔账本，不重新合并、不换 commit。
4. 成功后重复相同项目 close --ship → 200 `idempotent=true`，不新增事件、不推进 main。Done 后不得再以另一 commit ship；本设计 close 不接受外部 `ship_commit`，从输入面消除异 commit 重入。
5. `task.shipped.payload` 至少记录 `{project_id,code_repo_id,branch,source_commit,final_commit,commit_hash,via}`，其中 `final_commit == commit_hash == merge_commit`，`source_commit == verification.initial.code_verification.source_commit`。保留 `commit_hash` 兼容既有读者。

## 6. API / CLI / 事件变更面

| 面 | 变更 |
|---|---|
| `POST /api/tasks/{task_id}/submission` | 【MOD】multipart 不变；report 对非内置项目新增必填 `code` 对象；增加 §3 拒绝码与零副作用 |
| `POST /api/tasks/{task_id}/verify` | 【MOD】multipart/JSON 增可选 `reverify`；项目任务建立精确源副本、预合并并写 `code_verification` |
| `POST /api/tasks/{task_id}/close` | 【MOD】项目 `ship=true` 由服务端推送验收 merge_commit；增加重验、push 失败和幂等语义 |
| `POST /api/tasks/{task_id}/ship` | 【MOD】非内置项目 409 `ship.use_close`；内置旧通路不变 |
| `aidev-agent.py submit` | 【MOD】上传含 `code` 的报告；不新增 Git 凭据参数，不自动读 agent Git 凭据 |
| `aidev-operator.py verify` | 【MOD】新增 `--reverify`，允许对已 Verified 项目任务在新 main 基点或源 pin 对账需要时显式重验；仍重跑全部门 |
| `aidev-operator.py close --ship` | 【MOD】显式 `--repo` 的非内置项目跳过 `local_git_ship`，调用服务端项目入库；内置保持 |
| `task.submitted` | 【MOD】report 可含 `code`；非内置项目机测强制三字段 |
| `verification.initial` | 【MOD】项目任务新增 `code_verification`，旧事件与内置事件兼容 |
| `task.shipped` | 【MOD】项目任务新增 project/code repo/branch/source/final 字段，保留 `commit_hash` |

`contract.json.interfaces` 完整声明以上四端点、三事件；`forms=[]`，不新增页面或表单。事件 schema 对新增字段保持旧事件可读，机测对非内置项目的新事件强制完整字段，避免历史内置事件导致 conformance 误红。

## 7. 机测规划（23 案；默认 60 秒单案上限，v2 治理后 runner 实证全案 1.0~21.0s）

| case_id | AC | 探针全集 | 实测（v2 共享基线顺序） |
|---|---|---|---|
| case-submit-report | AC-01 | 独立 clone/worktree、任务分支、六键报告、提交事件与状态 | 18.9s（首案建基线） |
| case-submit-shape-a | AC-02 | 缺 code、code 非对象、缺 branch，共 3 探针 + 零副作用（A/B/C 拆分保持 11 探针全集） | 11.5s |
| case-submit-shape-b | AC-02 | 缺 commit_hash/code_repo_id、URL 形态 id，共 3 探针 + 零副作用 | 11.6s |
| case-submit-shape-c | AC-02 | 未知/跨项目 id、非法 hash/ref、非本任务分支，共 5 探针 + 零副作用 | 12.2s |
| case-submit-remote-objects | AC-02 | 不存在/他仓 commit、非分支祖先、缺分支（对象/源 pin 拆分） | 11.7s |
| case-submit-remote-pin | AC-02 | 后续 tip 前进不改源 pin | 12.2s |
| case-verify-worktree | AC-03 | 精确 HEAD、干净 status、独立路径、后续 agent 改动隔离、target/merge pin | 13.2s |
| case-verify-pin-positive | AC-04 | verify 事件钉扎实际源 commit 正对照（正/篡改拆分） | 11.9s |
| case-verify-pin-tamper | AC-04 | 元数据与事件源对账、账本篡改 fail-closed、既有 Verified 不覆盖 | 10.6s |
| case-code-credentials | AC-04 | code 凭据只写、报告/事件/任务包零秘密、显式 repo_kind=code、无 local ship | 10.8s |
| case-main-advanced-reject | AC-05 | main 前进 409、保持 Verified、未携 reverify 拒绝（独立成案） | 11.0s |
| case-main-advanced-reverify | AC-05 | 显式 reverify、新基点、同源重验后入库（独立成案，探针全集保持） | 11.3s |
| case-merge-conflict | AC-05 | 文本冲突 verify 409、Implemented、零验收事件、零远端写 | 10.6s |
| case-close-ship | AC-06 | 预合并 commit 双亲、远端 main、完整账本、未跟踪杂项不入库 | 10.6s |
| case-close-retry | AC-07 | 代码 push 失败零半态、恢复重试、重复 close 幂等 | 10.5s |
| case-close-recovery | AC-07 | 代码成功/账本失败后的同 final 对账、无 Done/shipped 半态、只补一笔 | 10.9s |
| case-regression-builtin | AC-08 | 内置五段报告与 local_git_ship add/commit/push 兼容（现行即绿） | 7.2s |
| case-regression-t17 | AC-08 | health、注册/详情、不可改绑、凭据只写、匿名任务守卫（现行即绿） | 15.0s |
| case-regression-project-draft | AC-08 | 非内置项目 spec_pin=null 起草任务五段 submit 兼容（现行即绿） | 21.0s |
| case-gates-regression | AC-08 | c1 三码 + c2 两码 + norms 公开面（现行即绿） | 12.4s |
| case-gates-regression-b | AC-08 | c3 三码 + c4 + c6（现行即绿） | 12.1s |
| case-self-target-form | AC-08 | 零硬编码平台路径与净室 import 自指（现行即绿） | 1.0s |
| case-contract-interfaces | AC-08 | 四端点/三事件/零表单、标准九项、一案一行、资产 hash（现行即绿） | 1.1s |

v2 治理（不改平台实现、不提高单案上限、探针全集保持）：

- **默认 60s 可执行性**：瓶颈实测为夹具每案全量克隆与逐探针状态轮询（本机 git
  单次 spawn 约 0.3~1s）。治理 = 基线级持久缓存（seed-ledger/agent-clone 随
  baseline 生成创建、逐案 pull/reset 复用、新基线整目录失效）、Flow 读面缓存
  （status/events 仅被 2xx 写动词失效，拒绝码探针零副作用断言语义不变）、
  一次性克隆提交走 ephemeral `-c user.name/email`、claims 响应任务包直取
  spec_pin 免状态轮询、main 前进/冲突推进复用持久 agent 克隆。重型案主体耗时
  为平台服务端固定链路，夹具侧已压至约 8-10s。
- **共享顺序隔离**：make_branch 默认内容内嵌 task_id，共享远端上按 contract
  顺序连跑（含同案重放）任何任务提交都与 main 当前内容相异；`_t18-shared`
  基线可跨案共享而无需逐案清场，任务/分支/克隆/验收副本仍逐案独立。
- **AC-05A 拆案**：case-main-advanced-reject 与 case-main-advanced-reverify
  独立成案（v1 共享脚本 argv 拆为独立资产），探针全集保持、一案一行不变。

所有目标形态案起草期红是规格目标；每个目标案先执行真实 fixture，记录具体红因，不用静态“未实现”跳过整套探针。所有 Python 资产必须 `py_compile` 通过。同一 contract runner 只共享 T17 注册基线与 bare 远端，seed-ledger/agent-clone 按基线缓存复用；每案独立任务、spec、分支、agent worktree 和验收副本；拆分只分摊探针，探针全集不得为压缩时长而删减。

## 8. REQ-8 人工端到端走查（必须由 owner 执行）

机器用例使用临时仓，不能替代真实项目走查。owner 须在一个**真实、新创建、非平台自身**的项目上完成并留存含时间、project_id、task_id、源/最终 commit 和证据 SHA-256 的记录：

1. 人事先创建真实状态仓与代码仓，经平台创建项目并配置服务端 state/code 凭据；
2. 在该项目创建需求、确认判据、派生任务，完成起草、双签与 freeze；
3. agent 使用自己的真实代码克隆和任务 worktree/branch 实现，平台不提供 agent Git 凭据；
4. agent push 任务分支并 submit 三字段；operator 在独立源 commit 副本执行机器验收、异源评审和人工走查；
5. close --ship 后核对真实代码仓 main 的最终 commit、账本源/最终 commit 一致及变更内容；
6. 经任务包、规格资产和证据下载端点取回材料并核对 SHA-256；
7. 全程核查未误用 `SIGNET_PLATFORM_REPO`、平台自身仓、其他项目任务/需求/事件/状态仓/code 仓或凭据；响应、日志、任务包无服务端 code 秘密。

该条为 `manual=true, case_ids=[]`。本起草任务不得代做、不得宣称 REQ-8 已通过；实现任务验收时由 owner 签署 `manual-review-ac09.md` 和 `manual-results.json`。

## 9. 范围外与裁决请求

- 不做远端仓自动创建、多代码仓、仓库改绑、成员角色系统；不实现 `requirement-incremental-confirm`，不处理其他 enhancement。
- 不新增页面，不改变页面核心旅程，因此无 mock task；若实现中发现必须加页面，先停止并提出 mock task 裁决，不直接实现。
- 不支持 SHA-256 Git object format、非 main 主分支、force push、自动 rebase、自动冲突解决、跨仓事务或 agent 凭据分发；这些均不静默扩入本期。
- 裁决请求：无。`code_repo_id=project_id`、预合并 + 显式 reverify、跨仓失败重试对账均为在既有单 code repo/main/T17 凭据模型上的最小可机测选择。

## 10. 验收字面环境

- `SIGNET_BASE_URL` 指向 8124 段被测服务自引用，机器用例由服务端执行并取服务端进程环境；默认 8000 必须空闲。
- `SIGNET_STATE_REPO` 为可弃置平台状态仓克隆，origin 挂 bare 汇仓；`SIGNET_PLATFORM_REPO` 仅定位平台被测代码，绝不被项目代码闭环使用。
- 编排账号 `t18-orch` 由验收人事先建立、close 后 disable；各案自建临时 file:// 状态/代码远端，验收后删除；seed-ledger/agent-clone 按基线缓存复用，每案独立任务、spec、分支、agent worktree 和验收副本。
- `allowed_env` 含标准九项及 SIGNET 三件套、`SIGNET_CODE_WORKTREE`、`PYTHONUTF8`；任何用例不得硬编码平台仓绝对路径。
- AC-08 回归案应当场绿；目标案实现完成后 `verify --execute` 全绿，接口类任务另过既有 conformance。AC-09 未获 owner 人工证据不得 close。
