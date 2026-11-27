---
{
  "created_at": "2026-11-27T01:57:05.407Z",
  "lease": {
    "claimed_at": "2026-11-27T05:46:34.861Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-28T05:46:34.861Z",
    "proposal_id": "proposal-fa7f225e-82f3-4246-a807-61b72d6413f2"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-fbdfbc03-51c1-4f35-b785-1a65d8ebd0c6",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "10a8cf978896247bcba5fd5c2c3ff6dc7494888bb453754f767941ee6f4181dc",
      "version": "1"
    },
    "contract": {
      "sha256": "2c942abede9de653245f23dd33586aabbbb91fc0fb8f4e7d724d3e23b4b9912c",
      "version": "1"
    },
    "mapping": {
      "sha256": "f60fde195d8015804a49fe0e6255a4439b8e4611b779f447f7dc3f1ac7955bf6",
      "version": "1"
    },
    "spec_id": "spec-fbdfbc03-51c1-4f35-b785-1a65d8ebd0c6"
  },
  "state": "In Progress",
  "task_id": "task-1a0f919e-8be2-488b-8902-ba538c38cbc4",
  "title": "T27 claim 响应补任务包与 attest 门 builtin 豁免（#53+#55）+ T18 逃逸案复活重跑",
  "updated_at": "2026-11-27T05:46:34.861Z"
}
---
# T27 claim 响应补任务包与 attest 门 builtin 豁免（#53+#55）+ T18 逃逸案复活重跑（任务草稿）

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = remote-platform-usage 的 REQ-3（workspace 自包含）与 REQ-6（本地独立机器验收），偿还设计稿 §15 #53、#55 两笔债务；T18 逃逸案复活重跑是 #53 偿还方向的组成部分。

## 1. 背景与债务口径

- **#53**：claim 账号路径响应（`claim_authoritative`，自 T18 时代起只有 task_id/state/lease/handoff_token/authoritative/commit 六键）从未携带任务包；T18 v2 返场案夹具经 `create_task` 从 claims 响应取 `package.metadata.spec_pin`，取不到即静默 bail，以 `{"ok": true, "stage": "fixture"}` 空跑假绿。T24 验收补记：逃逸集静态钉为 **16/22 案**（凡夹具经 create_task 从 claims 响应取 spec_pin 者全数逃逸，claims 响应形状 T24 未动、两轮复跑集合零扩张），复活重跑以此清单为准。
- **#55**：attest 门（`codeflow.check_verify_attestation` 经 `explicit_code_class` 判定）与五段门对 builtin code_class=true 互相矛盾——submit 门 builtin 严格五段、携 code 即 `submit.invalid_report` 且不留 code_submission 钉扎；verify 门对显式 code_class=true 必索 code 段——builtin 无 code_repo 的任务逻辑上永不可验收（T26 验收实证）。偿还方向：check_verify_attestation 的 required 判定与 `code_task_context` 对齐（builtin 无 code_repo 豁免 attest）。
- 过渡期纪律（hints）：#55 修门落地前 builtin 任务 freeze 裁定 code_class 一律 false。本案自身实现面 = aidev/ 服务代码（builtin），**本案 code_class=false**，task-draft 写明；修门落地是本案交付②本身，门修好后后续 builtin code_class=true 任务才可解锁（不在本案范围内做历史翻转）。

## 2. 三交付

### 交付①：claims 账号路径响应补任务包（REQ-3，#53）

`aidev/service/claims.py::claim_authoritative` 响应在既有六键上**恰增 `package` 一键**（恰七键），package 经 `build_task_package(repository, metadata, body)` 构建——与 `claim_with_sigt` 响应携带的任务包**同源同构**（同一构建函数，不另写一份）。`package.metadata.spec_pin` 即任务账本钉扎，T18 夹具免状态轮询直取。Draft 任务领取（T6 编排预冻结领取，spec_pin=null）同样带包，build_task_package 各子函数对未钉扎任务零报错退化（spec_asset_manifest→[]、pinned_acceptance_card→None 等，现状已具备）。**只补 package 键**：不动 claim 鉴权、不动六键语义与类型、不动事件与账本写入。claim 安全模型修正属 REQ-10 独立任务，本案不碰。

### 交付②：attest 门 required 与 code_task_context 对齐（REQ-6，#55）

`check_verify_attestation` 的 required 判定与 `code_task_context` 闭环判定对齐：**builtin 无 code_repo 豁免 attest**。对齐后语义一句话——能携 code 的（闭环任务）必携、不能携的（builtin 非闭环）禁携，AC-04/AC-05 自洽：

- builtin（无 code_repo）+ 显式 code_class=true：submit 严格五段受理（现状如此、不回退）；verify results 无 code 段**可验收**（现状必红 `verify.code_attestation_required`，本案修）；
- 闭环任务（code_task_context 非空，含非内置已钉扎与 builtin 有 code_repo）+ 显式 code_class=true：必携恰三键 code 段并对账钉扎——**不回退**；
- 非闭环任务 results 携 code 段：`verify.code_attestation_unexpected` 不回退。

实现自由裁量：`verify_task`（aidev/lifecycle.py:317 调用点）已计算 `code_context`（:292），直接传入或以等价方式供 required 判定使用；不要求特定函数签名。

### 交付③：T18 逃逸案复活重跑（#53）

- **复活清单（静态 16 案，起草轮逐案勘察核实）**：case-submit-report、case-submit-shape-a/b/c、case-submit-remote-objects、case-submit-source-pin、case-verify-worktree、case-verify-pin-positive/tamper、case-code-credentials、case-main-advanced-reject/reverify、case-merge-conflict、case-close-ship/retry/recovery。勘察口径=夹具经 `Flow.create_task` 从 claims 响应取 `package.metadata.spec_pin`，取不到 `return checker.emit(stage="fixture")` 空跑。非逃逸 7 案（regression-builtin/t17/project-draft、gates-regression×2、self-target-form、contract-interfaces）bail 条件为 `setup_project()`（项目注册前提），不在复活面。
- **重跑方法学（hints #53 段 runner 方法学程序化）**：T18 v2 冻结夹具**原样**取自状态仓 `specs/spec-d2f55adc-278e-47b7-8af7-6a2528941f4e/2/`（字节不改、不复制改编、不重冻，完整性由状态仓自身钉扎保证）；五部共享 runner 单一资产目录复用 `_t18-shared` 基线（runner 语义=整契约共享资产目录、按契约顺序执行）；每案隔离 USERPROFILE 临时目录；编排账号 t18-orch 由**验收人事先建立**（与 T18 验收同口径，canonical 口令 `t18-orch-pass-123`；runner 只做登录探针，未预置即 stage=fixture 收场，不呈 ok:true）；逐案解析末行 JSON verdict——**ok:true 且带 stage 标记（fixture 等）一律判假绿剔除**，ok:true 无 stage 视为 assert 归一，runner 以 `{"ok": true, "stage": "assert", "cases": [...]}` 或 `{"ok": false, "stage": ..., "failures": [...]}` 呈终态（复活案 fixture 失败不得呈现 ok:true）；16 案恰集核对（不多不少）；五部跑完后由验收人停用 t18-orch。
- **拆案（§2.2 时长纪律，T18 v2 实测分摊）**：A=submit-report+shape-a/b（42.0s）、B=shape-c+remote-objects+source-pin（36.1s）、C=verify-worktree+pin-positive/tamper（35.7s）、D=code-credentials+main-advanced-reject/reverify（33.1s）、E=merge-conflict+close-ship/retry/recovery（42.6s），均 ≤45s 预估线。
- **T18 关闭证据效力复核**：16/16 复活全绿（stage=assert）→ T18 关闭证据效力维持并补强；仍有假绿/红 → 效力削弱，按裁决路径上报。复核结论由验收人写入 manual-results（AC-06【人工】）。

### 配套：三件套编写规范增补（fixture 与终态 verdict 纪律）

`doc/三件套编写规范.md` **新增 §2.4**（已核 §2.3 仅覆盖分层口径，不含 fixture/verdict 条款——未覆盖才补）：

- 机测案 fixture 失败（环境缺失、服务不可达、依赖建立失败、超时、意外异常）不得呈现 ok:true，一律 ok:false（可带 stage:"fixture" 或显式 skipped 语义标记）；
- 终态 verdict 必须区分 stage——验收对账解析末行 JSON 时 ok:true 只允许 stage=assert（或纯断言无 stage 形态），带 stage 标记的终态输出一律按假绿剔除、不得计入通过清单；
- freeze/refreeze 前自验须逐案排查"全绿"清单无 stage=fixture 型 verdict（与 #12g 最小冒烟同责）。

## 3. 接口

contract.interfaces 显式 null——本案非接口类任务：claims 响应增键沿 T22 裁决（claims POST 不入 interfaces 声明），新键符合性由机测案守护；无新增端点/表单/事件。操作集 operation_set=null。

## 4. 机测规划（10 案 + task-draft.md）

| case_id | AC | 性质 | 探针与基线红理由 |
|---|---|---|---|
| case-claims-package | AC-01 | 目标红 | in-proc TestClient：Ready 钉扎任务 POST claims（Bearer）→ 恰七键含 package、spec_pin 与账本一致、assets/materials/workspace_files 在场、与 sigt 路径 package（剔除 lease）全等；Draft 任务 claims → 带包且 spec_pin 空不报错。基线红=响应恰六键缺 package（缺失能力本身，起草轮冒烟实测 23.8s） |
| case-attest-builtin-exemption | AC-02 | 目标红 | in-proc 直调服务层：builtin+code_class=true submit 五段受理；verify 无 attest → 基线 400 code_attestation_required（#55 矛盾本体，起草轮冒烟实测 7.9s），修复后全链路 Verified |
| case-attest-reject-guards | AC-02 | 混合 | 探针 B：builtin 携 code → 目标形态 code_attestation_unexpected（基线 source_commit_mismatch，目标红）；探针 C：闭环+code_class=true 无 attest → code_attestation_required（基线即绿，不回退）+ code_task_context 非空对齐见证（起草轮冒烟实测 13.9s） |
| case-revival-submit / -submit-remote / -verify / -advanced / -close | AC-03 | 目标红 | 活体服务复跑 T18 v2 冻结 16 案（3+3+3+3+4），逐案 verdict 解析，假绿剔除；基线红=claims 无 package 致 fixture bail，runner 呈 ok:false+stage=fixture |
| case-fixture-verdict-norms | AC-04 | 目标红 | 静态 walk：规范 §2.4 三锚齐（fixture 失败不得 ok:true / 终态 verdict 区分 stage / 冻结前排查 stage=fixture）；基线红=§2.4 不存在（起草轮冒烟实测四锚全缺） |
| case-claims-auth-unchanged | AC-05 | 现行即绿 | in-proc TestClient：匿名 claims 401；编排账号 Bearer claim Ready/Draft 受理且六键语义类型不变；错项目 sigt 接管 403 authz.project_denied（起草轮冒烟实测基线绿 25.0s） |

## 5. 验收字面环境与红态说明

- `SIGNET_BASE_URL`=被测服务自引用（复活五案经其打活体服务，由服务端执行取服务端进程环境）；**被测服务须以 SIGNET_STATE_REPO 绑定启动**（T18 夹具项目流前置：repo=pid 经服务端项目克隆解析+读前 fetch 整合）；默认 8000 须空闲（本案不占用）。in-proc 五案（claims-package/attest-builtin-exemption/attest-reject-guards/norms/auth-unchanged）经 TestClient 起应用实例或直调服务层、私有 HOME 落账号表，与被测服务进程隔离。
- `SIGNET_STATE_REPO`=可弃置状态仓克隆（复活 runner 自其 `specs/spec-d2f55adc-.../2/` 原样读取冻结夹具；编排真实写服务侧项目注册表与 file:// 远端，状态仓本体不被 T18 夹具写入）。
- `SIGNET_PLATFORM_REPO` 只定位被测代码（in-proc 夹具 sys.path 与 aidev-admin 子进程），禁硬编码绝对路径。
- allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
- 编排副作用声明：编排账号 t18-orch 由验收人事先建立（与 T18 验收同口径，验收后 disable；runner 只做登录探针，未预置即 stage=fixture 收场）；复活案经 /api/projects 注册 t18-* 项目（服务端数据目录，与状态仓隔离）、各案自建 file:// 状态/代码远端与 agent worktree（共享基线目录内）。
- 红态声明：case-claims-package / case-attest-builtin-exemption / case-revival-* / case-fixture-verdict-norms 目标红=缺失能力本身，逐案红理由与起草轮冒烟实测见 §4 表；case-attest-reject-guards 探针 B 目标红（基线 source_commit_mismatch 属拒否家族）、探针 C 与 case-claims-auth-unchanged 现行即绿。**起草轮 e2e 冒烟（绑定服务+预置 t18-orch）**：复活 A 部三案呈历史假绿形态 `{"ok": true, "stage": "fixture"}`（rc=0，约 11s/案），runner 逐案判 fake_green、终态呈 ok:false+stage=fixture——#53 假绿形态与 §2.4 剔除纪律均实测命中；B/C/D/E 部同机制推理成立（同 claims 前置）。
- 终态 verdict 纪律（本案 §2.4 锚）：五案 runner 终态 ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
- 分层归类（T26 口径）：本案十案全部集成层（起被测服务实例或打活体服务）；平台既有快速层 34 案零改动面，回归口径=快速层全绿 + 集成层影响面关联子集（实现轮按 delta 对账钉名，禁"全量回归"无差别措辞，§2.3）。

## 6. 边界

- 不动 claim 安全模型（REQ-10 独立任务）：claim 鉴权、sigt 校验、编排账号语义一律不碰，AC-05 机测守护。
- 不改 T18 v2 冻结资产字节、不重冻 T18 规格；复活案 verdict 归一化在 T27 runner 内完成。
- 不偿还 #56（替身桩负载抖动）与其他测试基建债；不吞并 #52 归档/索引面。
- 不做 REQ-10、不做 builtin code_repo 配置通道、不翻转任何历史任务 code_class 裁定。
- 不新增 platform unittest（裁决项见 §7-8）；冻结机测案是本案回归唯一承载。

## 7. 设计决定（起草方裁定，待 operator 确认）

1. **补包形态**：claim_authoritative 恰增 package 一键、与 claim_with_sigt 同源同构；六键原样保留；Draft 带包。operator 若要求更多键/少键 → refreeze。
2. **对齐口径**：required ≡ code_task_context 闭环判定（builtin 无 code_repo 豁免）；实现可改函数签名（调用点已持 code_context）。operator 若裁"builtin 一律豁免（不看 code_repo）" → 需 refreeze 并改 AC-02 文本。
3. **复活清单钉名 16 案**：以本文 §2 静态清单为准（起草轮逐案勘察）；operator 复核勘察结论。
4. **冻结夹具原样重跑**：T18 v2 资产字节不改、不经 T27 资产复制；runner 从状态仓克隆直读。operator 若要求复制进 T27 资产 → refreeze 并增资产清单。
5. **五部拆案**：按 T18 v2 实测时长 §2.2 拆为 3/3/3/3/4 案，共享基线目录按契约顺序；拆部不可再压缩探针全集。
6. **规范增补位置**：新 §2.4（§2.3 已核不含 fixture/verdict 条款）；三锚措辞以 case-fixture-verdict-norms 为准。
7. **interfaces 显式 null**：沿 T22 裁决（claims POST 不入 interfaces）；若 operator 要求补声明 → refreeze。
8. **code_class=false**：本案实现面=aidev/ 服务代码（builtin），按过渡纪律 freeze 裁定 false，五段 submit、无 ship 推送。

## 8. 裁决请求（必列，等 operator 裁定）

1. **T26 计数钉演化处置**：本案默认不新增 platform unittest，T26 冻结案 34/41/75 计数钉不受影响、自然存活。若实现轮认定必须新增 unittest 方法（如 attest 对齐的廉价单测），T26 计数钉（case-layer-classification 34/41/75、case-layer-entrypoints、case-full-run-unchanged、case-quick-layer-green）将随新增失效——按 #52 口径处理：T26 计数钉案不进本案回归面、显式标记演化（计数钉值按实现轮实跑更新或随 #52 归档机制退役），**或其他处置报 operator 裁定**。新增 unittest 类必须显式 layer 类属性（T26 drift 护栏强制）。
2. **T18 关闭证据效力**：AC-06【人工】复核结论（维持/补强/削弱）由验收人登记 manual-results；若 16 案不能全绿，除裁决项 1 外 T18 效力处置一并上报。
3. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
