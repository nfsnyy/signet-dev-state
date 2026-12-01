---
{
  "code_class": true,
  "created_at": "2026-11-30T07:46:17.566Z",
  "lease": {
    "claimed_at": "2026-12-01T00:39:01.760Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-02T00:51:04.696Z",
    "proposal_id": "proposal-afe0e11b-3074-451e-88a2-92269bac4a4f"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-88881847-9f8a-4563-85bb-7a3d7fa85d88",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "acd5e57e3b51d3457e7bbf79ac468c1c7f4ff1369d793325d80f2464e9128667",
      "version": "1"
    },
    "contract": {
      "sha256": "4456e97ada7681d599c1c08bd417504b5d2bd98fde06ceeea5cad6f4350cf184",
      "version": "1"
    },
    "mapping": {
      "sha256": "b03fc79690801edc4cef6b6220fa0481f230b74d93854f7d69101f58a0c2bf31",
      "version": "1"
    },
    "spec_id": "spec-88881847-9f8a-4563-85bb-7a3d7fa85d88"
  },
  "state": "In Progress",
  "task_id": "task-d22a29c5-9b16-47b5-8702-c596d9d9f1e9",
  "title": "T30 self-review-gate-fix：verify.self_review/implementer 判定与凭票单轨流对齐（#72，含过渡纪律验收）",
  "updated_at": "2026-12-01T00:51:04.788Z"
}
---
# T30 self-review-gate-fix（verify.self_review/implementer 判定与凭票单轨流对齐，#72）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #72 债务本体的修门任务：verify 门 implementer 判定来源与 REQ-10 凭票单轨流账本身份语义对齐（主选偿还方向），含过渡纪律验收与鸡生蛋验收路径。
> 本案为**语义变更类（门语义变更）任务**：修复后现存文本/旧断言形貌被证伪者 enumerated 于 §6 偏差节与 §7 失效面盘点（硬闸三项已枚举）。

## 1. 背景与债务口径

- **债务本体（设计稿 §15 #72，2026-11-30 T29 verify 实证）**：T28 后正常派活流 = operator 权威 claim（task.claimed **带 proposal_id**，actor=签发人/obo=执行者）+ agent 凭 sigt 续期（只落 lease.renewed 不落 task.claimed）。现行 `aidev.lifecycle.latest_claim_implementer` 取最近一次 task.claimed 归因：带 proposal_id → actor=签发人。于是 verify 门的 `verify.self_review`（implementer 不得任 verifier/confirmed_by）**恒以签发人为实现者**——owner 以同身份点确认必撞门，单机日常流被自家四眼门结构性挡死（T29 首撞实证 verify 175aaaaa 靠过渡纪律落地；T25 AC-14 同理）。
- **T30 自身在撞**：本任务 task.claimed（2026-11-30T09:13:35Z，proposal-67ea3837）actor=nfsnyy/obo=agent-t30 带 proposal_id——修复不落地则本案自身 verify 亦须走 nfsnyy-c 过渡纪律；#72 明确"修门任务自身 verify 亦撞此门（鸡生蛋）"。
- **主选偿还方向（owner #72 裁定候选之主选，本案照此起草）**：implementer 判定优先取 **最近一次 task.submitted 事件归因 on_behalf_of**（真值）；无 submit 记录或该事件 obo 非真值时**回落现行 claim 归因**（委托接管 claim 取 obo、否则取 actor，语义原样）。对齐"claim 归因的属主在签发侧、执行属主在 obo"的 REQ-10 账本身份语义。
- **备选方向（#72 候选之二，不采但列裁决）**：门语义随部署形态声明放宽（#46 同原则）。草案 §8 裁决项-2 供 owner freeze 时裁。
- **过渡纪律（nfsnyy-c）定位**：修复落地前的历史参照（T25 close 执行记录：verify 941c33fa confirmed_by=nfsnyy-c 首次实战），**不作本案验收依赖**；本案验收断言形态=修复后 T30 自身 verify 以同身份（owner）点确认不再撞门（AC-02 鸡生蛋路径）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 5 条 AC（AC-01~AC-04 机测 + AC-05【人工】失效面处置签署）；门语义条款固化进 AC-01/AC-02 与 verify_notes。
- 机测 5 案（case_t30_common.py 公共净室夹具 + 5 个案文件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t30_common.py`：私有 HOME 隔离、绑定可弃置仓（origin 挂 bare sink）、最小可冻结三件套工厂、真实冻结任务工厂、HTTP verify 探针、§2.4 stage 纪律。
- 5 个案文件：见 §4 表。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线红态（平台仓工作副本原样 HEAD 9e488e4）：AC-01 八探针按 §4 红绿矩阵呈红/绿、AC-02 P1/P2 红 P3 绿、AC-03/AC-04 全绿——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修复后绿态：临时 git worktree 应用 §6 参考修订形态录得（平台仓工作副本全程零改动，git status 证据随附），AC-01/AC-02 转全绿、AC-03/AC-04 保持绿。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载（verify/claims 为既有端点，行为形貌由 AC-01/AC-02 探针守护；任务.claimed/task.submitted 事件负载不变，仅消费方判定规则变更）。

## 4. 机测规划（5 案 + task-draft.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（基线 run1） |
|---|---|---|---|---|
| case-implementer-submit-obo | AC-01 | 目标红/修复绿 | in-proc verify_task 八探针全排列：P1 sigt 形 owner 确认通过（基线红=self_review）；P2 执行者任 verifier 拒、P3 执行者 confirmed_by 拒（基线红=现行门不拒执行者）；P4 无 submit 回落 claim 归因（绿）；P5 submit obo 缺失回落（绿）；P6 委托转交后 owner 确认通过（基线红）；P7 转交后现任执行者 confirmed_by 拒（基线红）；P7b 转交后旧执行者 confirmed_by 放行（绿） | run1=177.9s 红绿矩阵与预测逐条吻合（evidence/case-smoke-run1-red.log）；run2=177.6s 全绿（evidence/case-smoke-run2-green.log） |
| case-owner-confirm-gate | AC-02 | 目标红/修复绿（safety-veto 提案） | T30 形态世界（权威 claim 带 proposal_id + sigt 续期 lease.renewed 非二次 claimed + sigt 归因 submit）经 HTTP /verify multipart：P1 owner 同身份点确认 200 Verified 且 verification.confirm/task.verified 以 owner 落账（基线红=self_review）；P2 执行者 confirmed_by 仍拒 400 self_review 且零副作用（基线红=200 放行）；P3 verifier==confirmed_by 仍 400 invalid_roles（绿） | run1=65.4s P1/P2 红、P3 绿（evidence/case-smoke-run1-gate.log）；run2=106.5s 全绿（evidence/case-smoke-run2-gate.log） |
| case-regression-anchor-static | AC-03 | 现行即绿（守护案） | 三锚（T25 v2/T28 v1/T29 v1）冻结 contract 在场+案数钉值+assets sha256 自洽对账；三锚冻结件全量 grep `self_review\|latest_claim_implementer\|implementer` 零命中（机器证明"锚不涉 implementer 判定"）；快速层唯一 self_review 断言形貌 in-proc 复核（提案流 actor=agent/obo=owner：现行=verifier 臂触发、新规则=confirmed_by 臂触发，同码仍拒；该案 CLI 驱动单机 >200s 不入冻结案，全量实跑为实现轮 §2.3 职责） | run1=11.6s 绿、run2=57.0s 绿（evidence/case-smoke-run1/2-anchor-static.log） |
| case-t28-t29-frozen-rerun | AC-04 | 现行即绿（守护案） | T28 六案+T29 两案冻结件 sha256 对账后子进程原样复跑，逐案末行 verdict ok:true+stage=assert、退出码 0 | run1=221.3s 绿、run2=235.6s 绿（evidence/case-smoke-run1/2-t28-t29.log） |
| case-t25-fast-rerun | AC-04 | 现行即绿（守护案·抽样面） | T25 v2 三快案（bootstrap-downloads/portability-hygiene/accounts-maintenance）同口径复跑全绿；其余 10 案为编排世界/整链类（75-200s/案，timeout 声明 240-360）且零 implementer 断言已由 AC-03 静态锚机器证明 | run1=44.1s 绿、run2=82.6s 绿（evidence/case-smoke-run1/2-t25-fast.log） |

时长口径（§2.2/T24 先例）：AC-01/AC-02 单案净室 >45s 拆案线，但探针全集=单一语义门的完整红绿矩阵（拆案只许分摊探针、不许裁剪探针全集；AC-01 各世界零共享 fixture 理论上可拆，拆后每案仍 >45s 且无对账收益），按 T24/T25 先例声明 `timeout_seconds=300`（对账条款见 verify_notes-9）；AC-04a 八案串跑声明 `timeout_seconds=600`；AC-03/AC-04b 缺省 60s 口径内。最终声明值以 freeze 前复测为准（裁决项 §8-5）。

## 5. 验收字面环境与红态说明

- 三件套 env：SIGNET_BASE_URL=被测服务自引用（本案五案全部 in-proc：TestClient 起应用实例或直调 verify_task/子进程复跑，不占用 8000、不需常驻活体服务，与 T27/T28 in-proc 口径同）；SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；AC-03/AC-04 只读定位 T25/T28/T29 冻结件，AC-01/AC-02 夹具自建绑定仓 origin 挂 bare sink、不读状态仓内容、编排真实写绑定仓）；SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path 与快速层子进程探针定位被测代码，禁硬编码绝对路径）。
- allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
- 红态声明（§2.4 纪律）：AC-01/AC-02 目标红=现行门语义本身（红理由逐条=§4 矩阵，stage=assert 真红非 fixture 假绿）；AC-03/AC-04 现行即绿守护。起草轮 run1 逐案留证（evidence/case-smoke-run1-*.log）；run2 绿态在临时 git worktree（应用 §6 参考修订）录得，平台仓工作副本零改动。
- stage 纪律：终态 ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
- 分层归类（§2.3/T26 口径）：本案五案全部集成层；既有快速层 34 案零新增/改动、tests/ 零改动（test_lifecycle 探针经解析论证+实跑复核保持绿，见 AC-03 探针 3）；回归口径=快速层全绿 + 集成层影响面关联子集（禁无差别"全量回归"）。
- 编排副作用声明：AC-01/AC-02 各世界真实 init/freeze/claim/submit/verify 写案级绑定仓（git 提交落案级临时目录，用完即弃）；AC-03/AC-04 子进程复跑各锚案自建世界，全部落临时目录即弃；无建平台账号（夹具账号 owner-t30o 等在案级私有 HOME 服务端数据目录，随案即弃）、无跨案残留。
- code_class：本案为平台代码改动任务（aidev/lifecycle.py latest_claim_implementer 单一函数语义修订，~10 行量级）——freeze 后由 operator 簿记补 code_class 旗标（T24 机制），起草轮不碰 frontmatter；实现轮 verify results 须携 code attest 段（内置项目豁免 attest 判定，#55 口径：code_task_context 非空才必索，builtin 无 code_repo 豁免——T30 为内置平台仓任务，attest required 判定以冻结时 frontmatter code_class 旗标与闭环状态为准，裁决项 §8-6）。

## 6. 参考修订形态与偏差节（涉 implementer 判定的旧断言清单）

### 参考修订形态（实现轮参照，非冻结钉名——AC 只钉行为不钉实现措辞）

`aidev/lifecycle.py::latest_claim_implementer` 改为：优先扫描最近一次（时间序末条）`task.submitted`，其 `on_behalf_of` 为真值即取之；否则（无 submit 记录或 obo 非真值）回落现行 claim 归因逻辑（原样保留：委托接管 claim〔proposal_id 缺省〕取 obo，否则取 actor）。判定消费点（verify_task 的 verify.self_review 门，lifecycle.py:312-314）位置、错误码、fail-closed 形态零变更。

### 偏差节：涉 implementer 判定的旧断言盘点（逐族处置）

1. **T12/T13/T14 族 `case-verify-flow-unchanged.py`（spec-fb64d0cb v1/v2、spec-9c7da8a3 v1/v2/v3、spec-fcdddcd3 v1）self_review 双探针**：提案流夹具（claim/submit 均 actor=实现者 alias/obo=owner），新规则下 implementer=obo=owner → 双探针期望的 verify.self_review 不再触发。**处置**：该族案随 T24（verify.execute_retired）已不可复跑（execute=true 必 400），锚定任务均 Done、冻结件不回改；若将来复跑须按新语义 refreeze。本案回归面不含该族（AC-03 静态锚钉死三锚零 implementer 断言）。
2. **T6 族 `verify_executor_attribution.py`（spec-e01c19b1 v4、spec-6dd87e48 v1）⑤⑥**：委托流夹具 submit obo=执行者 → 新规则 implementer=执行者 → ⑤签发人验收不撞门、⑥执行者 confirmed_by 撞门——**行为不变仍绿，无需处置**（本案 AC-01 P1/P3 同族语义在 in-proc 面重新钉死）。
3. **T24 族 `case-verify-upload-guardrail.py` 探针 5（spec-9b276a23 v1）**：夹具 submit obo=actor=agent-t24 → 新规则 implementer=agent-t24 → 探针仍绿，无需处置。
4. **平台快速层 `tests/test_lifecycle.py::test_block_verify_close_and_reject_paths`**：提案流夹具（actor=agent-a/obo=owner）self_review 探针——新规则 implementer=owner，verifier=agent-a 臂不再触发、**confirmed_by=owner 臂触发同码 verify.self_review** → 断言仍绿（起草轮解析论证；AC-03 探针 3 实跑复核）。本案 tests/ 零改动口径据此成立（裁决项 §8-4）。
5. **实时账本已 Verified 任务（含 T25/T29）**：门语义只在 verify 时点判定，新规则不溯及既往；过渡纪律 nfsnyy-c 落账记录保留作审计。

## 7. 失效面盘点（硬闸：语义变更类必附）

- **① operator skill `references/command-templates.md:42`**：`--verifier operator --confirmed-by nfsnyy` 模板——修复前对委托任务必撞 self_review（模板处于失效态）、修复后恢复可用；模板字节零改动即随修复转正，提请 operator 对账时确认口径（是否加注过渡纪律退役说明，随 AC-05 人工项处置）。
- **② 设计稿 §15 #72 条目本身**：修门后本条须 owner 确认退役注记（operator 于 T30 close 摘要执行，AC-05 留痕）；#72 引用的 #67（组卡纪律缺口）随之转为"修复后是否仍需人审账号面规划提示"的独立 backlog 项（T25 转登 enhancement 之一，operator 分拣）。
- **③ hints.md 队列行（remote-platform-usage 链）**：T30 行刷新为已修门；nfsnyy-c 过渡纪律描述降级为历史参照（队列行文本随 T30 close 由 operator 改写，AC-05 留痕）。
- **④ hints.md :200 走查夹具两闸条目**："verify.self_review（implementer≠verifier/confirmed_by）"表述仍真但 implementer 判定来源已变，条目需按新语义刷新（随 ③ 同批处置）。
- **⑤ spec-e01c19b1 v4 / spec-6dd87e48 v1 卡面 AC-16 文本**（"self-review 以执行者判定——confirmer 等于执行者才拒"）：历史冻结件，其语义结论在新规则下于委托流形不变（见 §6-2），**不处置**（Done 任务冻结件不回改原则）。
- **⑥ 双 skill 正文**：grep 核验（AC-03 同口径）skill 无 self_review/implementer 文本，零文本失效。

## 8. 裁决请求（必列，等 operator/owner 裁定）

1. **AC-02 强度指派**：提案 safety-veto（门语义红线：owner 确认面放行与执行者拦截面必须同时成立，失败当场喊停）；verify 随附 manual_rerun（operator 亲跑命令+日志证据）。是否照准。
2. **备选方向关闭确认**：#72 候选之二"门语义随部署形态声明放宽"本案默认不采（主选已结构性解决单机流冲突）；确认关闭或要求并列草案。
3. **tests/ 零改动口径**：本案实现轮默认不动 tests/（§6-4 论证 + AC-03 探针 3 实跑复核）；若实现轮发现必须修订，按 #52 口径列偏差 refreeze。
4. **【人工】AC-05 签署人**：owner 亲自处置 §7 失效面盘点（① 模板口径确认、② #72 退役注记、③④ hints 两行刷新）并写入 close 摘要（逐项路由表随摘要，#59 硬闸）。默认 owner。
5. **timeout_seconds 声明值**：AC-01/AC-02=300、AC-04a=600（freeze 前复测若余量过紧按实测上调）。
6. **code_class 旗标**：本案实现面=aidev/lifecycle.py 单函数（builtin）——freeze 后 operator 簿记按 T24 机制补旗标时裁定 attest 口径（内置豁免面），实现轮 verify results 是否须携 code 段按裁定执行。
7. **run2 绿态录得方式**：起草轮绿态在临时 git worktree（应用 §6 参考修订）录得、平台仓工作副本零改动（沿 T29 先例）；实现轮正式修订后 verify 复跑自然覆盖——确认两态记录口径满足卡面"冒烟须两态都记录"。
8. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
