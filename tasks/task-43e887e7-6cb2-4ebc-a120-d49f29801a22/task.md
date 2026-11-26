---
{
  "created_at": "2026-11-25T08:02:32.114Z",
  "lease": {
    "claimed_at": "2026-11-26T00:37:46.116Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-27T00:37:46.116Z",
    "proposal_id": "proposal-b98ada54-bac4-45ed-948e-c548de50a51e"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-9b276a23-1160-4af6-90a3-16c7eec7aa41",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "828d27719b836fbe536347104fa45e8d7f95870af423a3e285c9fae878d5b3ac",
      "version": "1"
    },
    "contract": {
      "sha256": "6d2db7c8d7de946bc87948c6c956fb14cc9c2b9059147736d5038b6a063f78dc",
      "version": "1"
    },
    "mapping": {
      "sha256": "7e7a05b76802e607a0163a14a3038ff161b36a32cc760797ec01261fc90d817b",
      "version": "1"
    },
    "spec_id": "spec-9b276a23-1160-4af6-90a3-16c7eec7aa41"
  },
  "state": "In Progress",
  "task_id": "task-43e887e7-6cb2-4ebc-a120-d49f29801a22",
  "title": "remote-verify-and-ship：本地独立机器验收与服务端 close/ship（REQ-6/REQ-7）",
  "updated_at": "2026-11-26T00:37:46.116Z",
  "void_reason": null
}
---
# T24 remote-verify-and-ship：本地独立机器验收与服务端 close/ship（任务草稿）

## 范围

remote-platform-usage 的 REQ-6/REQ-7，一个总需求、多实现任务中的第三个实现任务
（T22=REQ-1/2/3、T23=REQ-4/5 之后）。REQ-8（最小安全与可移植性）、REQ-9（端到端
净室）、客户端自更新、远程 runner、信箱不在本案。本案把 T18 为非内置项目建成的
代码闭环（codeflow：submit code 钉扎 → verify 对账预合并 → close --ship 服务端
推送）推广为全项目统一机制（含平台自身），并把机器验收的执行位置从服务端净室
迁到 operator 本机。

## 接口（contract.interfaces，interface_class=true）

- EP-01 `POST /api/tasks/{task_id}/verify`：语义重载——execute=true 退役
  （400 verify.execute_retired）；results 上传模式新增证据字节通道（multipart
  evidence 字段）与 code attest 对账。授权矩阵：anonymous 401 / sigt 403 /
  user_token 与 session_cookie 400（conformance 探测不合成有效体，400=
  request.invalid 表授权可达；授权语义由 401/403 位表达）。
- EP-02 `POST /api/tasks/{task_id}/close`：代码任务 ship 全项目走服务端推送；
  ship_commit/ship_fingerprint 输入全项目 400 close.ship_input_forbidden。
  授权矩阵同 EP-01。
- EP-03 `POST /api/tasks/{task_id}/ship`：全项目（含内置）409 ship.use_close；
  无项目仓的遗留编排路径保留。授权矩阵同 EP-01。
- events 声明为空：task.shipped 新形貌（恰七键 via=server-push）由 AC-06 机测案
  钉——conformance 对仓内全部历史事件逐项校验，旧形貌事件会使新声明自红。

## REQ-6：本地独立机器验收

- **执行位置迁移**：CLI `verify --execute` 由「透传 execute=true 服务端净室执行」
  迁移为「operator 本机执行 + 上传」。CLI 流程：任务包取冻结用例（contract 资产
  按 spec_pin 逐件 sha256 核验）→ 项目远程仓 fetch code_submission 钉扎的精确
  commit 建本机 detached 验收 worktree（HEAD==commit、status 干净）→ 按冻结契约
  environment.allowed_env 白名单净室逐案执行（SIGNET_CODE_WORKTREE 经白名单注入）
  → 装配 results 文档（verifier/spec_pin/results + code attest 段）连同证据字节
  multipart 上传。客户端包新增本机执行器模块（zip 成员 +1，T22 钉名成员清单实现期
  同步）。
- **服务端退役**：execute=true → 400 verify.execute_retired 零副作用；服务端任何
  模式不执行契约用例；verify 全路径不依赖预置 SIGNET_PLATFORM_REPO。平台不提供
  远程 runner；普通项目验收不获取平台源码。
- **证据字节通道**：results 模式 multipart evidence 字段按 filename 与 results
  引用匹配，逐件 sha256 核验后落 tasks/<id>/verification/ 入账；未上传 400
  verify.evidence_missing、不符 400 verify.evidence_hash_mismatch，拒绝零副作用。
- **conformance 迁移**：verify --execute 的 conformance 阶段随用例一并迁至本机
  （本地执行器对被测 worktree 起的实例逐项 diff）；服务端不再承担探测。首版实现
  细节（探测凭据合成、实例编排）属实现任务设计自由度，本案只钉「服务端零执行、
  结果上传」契约面。

## REQ-7：服务端 close/ship

- **code_class 任务标记**：task.md frontmatter 新增 code_class（布尔，缺省
  false），init-task 可标注（镜像 T12 interface_class 机制）。code_class=true
  的钉扎任务走代码闭环：submit 第六段 code 必填（T18 钉名码族复用）、verify
  绑定远程精确 commit、close --ship 服务端入库。code_class=false/缺省任务维持
  严格五段与无 ship close（纯文档/规格任务，如本案自身）。迁移口径：非内置项目
  已钉扎任务在旗标缺席时按 T18 现行语义视同 true，内置任务缺席视同 false——
  在飞任务行为不变。
- **内置项目同机制**：内置项目记录 code_repo 取状态仓 project.json 的 code_repo
  字段（URL 形态远端），SIGNET_PLATFORM_REPO 本机路径不再充当推送目标；submit
  code、verify 对账预合并、close --ship 服务端推送（非强制单 ref push
  merge_commit → main）、失败 409 保持 Verified、重复 close 幂等——全部复用
  T18 codeflow 语义，无内置专属分支。
- **凭据选用**：服务端推送用项目 code 凭据（git-credentials.json repo_kind=
  "code"，GIT_ASKPASS + credential.helper 清空 + GIT_TERMINAL_PROMPT=0）；
  缺失/失效 fail-closed 409 ship.push_failed，不回落 operator 本机凭据。内置
  项目凭据经 configure 端点 credentials-only 放行（name/repo 改绑/停用仍
  409 project.builtin_protected）。
- **客户端退役**：CLI ship 动词移除；close --ship 全项目零本机 git 副作用；
  客户端 zip 移除 legacy_ship.py；POST /ship 全项目 409 ship.use_close。
  workspace_fingerprint 比对语义随 POST /ship 旧路径退役（verify 落账
  fingerprint 键保留，读面/审计兼容）。

## 被测 commit 与冻结用例的来源组合

被测 commit = agent submit 推送并钉入 code_submission 的远程分支精确 commit
（branch 必须 task/<task_id> 前缀，T18 钉名不动）；冻结用例 = spec_pin 钉扎的
contract 资产（任务包分发，逐件 sha256 核验）。verify 上传的 results 文档同时
携带两者：spec_pin（既有 validate_verification_results 对账不动）+ code attest
段（新增 fail-closed 对账）。二者缺一即拒，拒绝零副作用。

## 验收环境与红态说明

- SIGNET_BASE_URL=被测服务自引用：case-local-verify-execution、
  case-client-ship-retired 自建 8124+ 随机端口真实实例；其余八案 in-proc
  （TestClient/create_app 或直调 aidev 模块）。默认 8000 必须空闲。
- SIGNET_STATE_REPO=可弃置克隆（origin 挂 bare sink）：用例自建临时绑定仓 +
  私有临时 HOME，编排真实建号/建任务/冻结/claim/submit/verify/close，结束即清理。
- SIGNET_PLATFORM_REPO=平台仓工作副本（定位被测代码与客户端 zip 构建源；
  用例禁止硬编码绝对路径）。
- 基线自验（HEAD 9d8e2e0 + T23 在飞改动，verify/close/ship 面正交）：护栏 2 案
  绿（case-verify-upload-guardrail、case-verify-attestation-ok）；目标 12 案红，
  失败理由全部=缺失能力（逐案红理由见 submit 报告 executed 段）。
- interface_class=true，verify --execute conformance 对 EP-01~EP-03 逐项 diff
  （写端点探测体缺省，user_token/session_cookie 档声明 400=request.invalid）；
  轻案单案预算均低于 45s 拆案线，代码任务案按 T18 同粒度拆案后仍超线者已声明
  cases[].timeout_seconds=120（见验收卡 verify_notes 第 7 条与 submit 报告裁决项）；
  全量回归与人工端到端走查归 AC-11【人工】。

## 设计决定（起草方裁定，待 operator 确认）

1. **code_class 任务标记**：新增 frontmatter 旗标区分代码任务与文档任务（规格
   起草类任务无实现 commit 可推，本案自身即属此类）；迁移期非内置已钉扎任务
   缺席视同 true、内置缺席视同 false，在飞任务行为不变。
2. **execute 退役形态**：服务端 execute=true 一律 400 verify.execute_retired
   （不保留双模）；CLI 动词面不变（verify --execute 改义为本机执行+上传），
   operator 操作习惯零迁移成本。
3. **内置 code_repo 来源**：状态仓 project.json 增 code_repo 字段（带外运维
   写入，符合「首个 owner/ bootstrap 属带外」边界），builtin_record 优先读它；
   SIGNET_PLATFORM_REPO env 回落仅服务 distribution/runner 定位，不作推送目标。
4. **内置凭据供给**：configure 端点对内置项目放行 credentials-only（凭据供给
   属日常运维不是改绑）；name/state_repo/code_repo 改绑与停用维持
   project.builtin_protected。
5. **CLI ship 动词移除**（非保留报错）：argparse 不识动词非零退出；T18 冻结案
   case-regression-builtin 钉 local_git_ship 本机语义，随本案退役不再复跑
   （任务已 Done），平台仓 tests/ 钉名测试随实现同步退役。
6. **results code attest 段**：恰三键（code_repo_id/branch/commit_hash）镜像
   report.code；非代码任务携 code 段 fail-closed 400
   verify.code_attestation_unexpected（防误钉）。
7. **events 声明留空**：task.shipped 新形貌由机测案钉，不进 interfaces.events
   （conformance 全量历史事件校验会误伤旧形貌）。
8. **conformance 探测体不扩展**：verify/close/ship 写端点不合成有效探测体
   （避免在验任务被探测动作真实推进），user_token/session_cookie 档声明 400
   =request.invalid；授权矩阵语义由 anonymous 401/sigt 403 位表达。
9. **代码任务案时长**：verify 必经 build_code_verification/submit 校验的 git 远端
   操作（单案 55~80 子进程调用），按 T18 同粒度拆案后单案实测仍 57~130s（本机
   git spawn 约 1s 高负载轮）——已逐案声明 cases[].timeout_seconds=120 保运行期
   不撞缺省 60s 上限；45s 拆案纪律与代码任务固有净室成本的张力（接受声明超时/
   再精简探针/验收机实测复核）待 operator 裁定。
