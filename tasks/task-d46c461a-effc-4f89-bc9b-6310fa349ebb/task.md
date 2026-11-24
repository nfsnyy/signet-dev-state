---
{
  "created_at": "2026-11-24T04:30:54.337Z",
  "lease": {
    "claimed_at": "2026-11-24T05:25:12.431Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-25T05:25:12.431Z",
    "proposal_id": "proposal-6afea826-2c46-4527-b6de-3e75cd9840a4"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "core-modularization",
  "spec_id": "spec-e63f984a-da00-4751-8331-c288955c277e",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "6963d5512edbcbcea106fb133430d3ca75db3935236effa83b849009ef222296",
      "version": "1"
    },
    "contract": {
      "sha256": "25859bd09d62176c04bc5dab1ae3a3f9ab59cac00164a0e05e9b306eb0156ba2",
      "version": "1"
    },
    "mapping": {
      "sha256": "e96a56176b36f069bd006aa772281938fb1f97f7e37679c585848f2898fe03de",
      "version": "1"
    },
    "spec_id": "spec-e63f984a-da00-4751-8331-c288955c277e"
  },
  "state": "In Progress",
  "task_id": "task-d46c461a-effc-4f89-bc9b-6310fa349ebb",
  "title": "T20 core-modularization：Web 与领域服务模块化（零行为变化）",
  "updated_at": "2026-11-24T05:25:12.431Z",
  "void_reason": null
}
---
# T20 core-modularization 任务说明（起草草案，随 freeze 吞并进账本正文）

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围仅为 confirmed 需求的 REQ-1、REQ-2、REQ-4、REQ-5、REQ-6；REQ-3（projects.py、signet_client.py 模块化）明确不纳入，remote-platform-usage 及其它 enhancement 不顺手实现。
> 本任务为 `interface_class=false` 的内部重构：不新增 API、页面或交互，不触发 mock task 前置；platform 基线 commit `7360df10bd75ad08efc02ca0b63a6964985fcca8`（T18 ship 后）。

## 1. 目标与最小总体方案

把两个单文件多职责模块按既有职责边界拆开，外部行为零变化：

1. **REQ-1 Web 层**：`aidev/web/app.py`（基线 2070 行；create_app 内约 70 个端点闭包）拆为——请求模型模块（22 个 Body 模型）、鉴权/会话/公开路径助手模块、上传与资产处理模块、按域路由模块（需求/任务/项目/生命周期编排/PAT 与页面）、以及只留组合的 `app.py`（create_app = FastAPI 实例 + /static 挂载 + 3 个异常处理器 + 鉴权中间件 + 路由注册）。
2. **REQ-2 领域服务**：`aidev/service.py`（基线 1590 行、61 个顶层函数）按既有函数群拆为多个兄弟模块（建议：requirements / claims（领取与租约）/ submissions（submit·block·enhancement）/ sync（提案同步）/ evidence / packages（任务包·材料·规格资产）/ ledger（init·status·log·trace·pin 传播·PAT 事件）），`aidev.service` 保留为唯一公开导入面（纯重导出）。
3. **REQ-4 零行为变化**：路由全集（73 对钉名）、请求/响应、鉴权矩阵、错误码、事件负载、状态机、Git 副作用、存储布局、公开导入全部保持兼容；不新增端点/页面/交互；不做无关格式化、改名或依赖升级。
4. **REQ-5 独立验收 + 结构护栏**：机测 = 7 个 T20 原生结构/冒烟案 + T18 最终 23 冻结案（字节级复用）+ 基线只增不减计数案；人工 = 全量基线直跑 + T18 23 案直跑日志 + diff 逐提交走查。
5. **REQ-6 小步交付**：8 步拆分（§5），每步一个内聚领域、单独提交、可独立回退。

目标结构是**建议方案**：实现可在不违反验收卡的前提下调整模块命名与粒度（如把 claims 并入 submissions、packages 并入 ledger），机测只钉行为与结构红线，不钉具体文件名（aidev/web/app.py 与 aidev/service 公开面两个落点除外）。

## 2. 被重构对象现状（基线 7360df10 实机快照）

| 对象 | 规模 | 内部结构 |
|---|---|---|
| aidev/web/app.py | 2070 行 | 模块级 17 个助手函数 + 22 个请求模型类；create_app 内 repo 解析/中间件/异常处理 + 70 个端点闭包（API 46 + 页面 14 + 文档 4 对中的默认项） |
| aidev/service.py | 1590 行 | 61 个顶层函数：trace/pin 传播 4、init 4、claim/租约 9、evidence 9、submit/block/enhancement 5、sync 4、status/log 4、spec/包材料 9、sigt 领取 3、需求域 15、PAT 事件 1 |

公开导入消费方（兼容面必须继续满足的钉名集合）：

- `aidev.web.app.create_app`：aidev/web/server.py、tests/helpers.py、test_evidence_project_routing、test_global_task_location_boundary。
- `aidev.service` 55 个公开函数：web/app.py 直导 33 个；aidev/lifecycle.py 5 个（create_trace_review_task、propagate_pin_invalidation、stamp_events、task_log、verify_frozen_integrity）；aidev/specs.py 3 个（propagate_pin_invalidation、requirement_entries、stamp_events）；aidev/vetoes.py 1 个（stamp_events）；tests/test_freeze_submit_gates.py 2 个（claim_authoritative、submit_authoritative）。
- 导入图现状：web → service/specs/lifecycle/vetoes；specs → service/vetoes；lifecycle → service/specs；vetoes → service。无环、无 service→web 边——拆分后必须保持。

## 3. 机测设计（31 案：7 个 T20 原生案 + T18 23 冻结案 + 计数案，全部 <=60s 单案上限）

### 3.1 T20 原生案（起草期已实跑，时长为实测值）

| case_id | AC | 探针全集 | 起草期状态 | 实测 |
|---|---|---|---|---|
| case-structure-routes | AC-03/05 | 路由全集恰 73 对且无重复注册；/static 挂载、HTTP 中间件、3 个异常处理器在位 | 现行即绿 | 1.5s |
| case-structure-imports | AC-02/05 | create_app 可导入；55 个公开函数可导入且签名逐钉名一致；兼容面落盘文件零顶层 def/class；各函数实现模块 != aidev.service；实现模块数 >=3；lifecycle/specs/vetoes/web.server 导入链完好 | **目标形态案（红）** | 1.5s |
| case-structure-createapp | AC-01/05 | 73 个处理器 __qualname__ 无 "<locals>"（不在 create_app 闭包内）；处理器 __module__ != aidev.web.app；处理器实现模块数 >=3；static/middleware/exception handlers 在位；两次 create_app 路由表一致 | **目标形态案（红）** | 1.6s |
| case-structure-boundary | AC-04/05 | 静态 import 图：service*→web* 反向边为零；web 子图无环；service 子图无环；领域公开函数不得由 web 模块实现 | 现行即绿 | 0.1s |
| case-diff-scope | AC-07 | git diff（含未跟踪）相对基线的全部变更 ⊆ aidev/web/**、aidev/service.py、aidev/service/**；projects.py 与 signet_client.py 零变更；app.py 不得被删除 | 现行即绿（基线空 diff） | 1.2s |
| case-step-commits | AC-08 | 基线之上实现提交数 >=4；每个提交变更文件独立落在目标领域内；任何提交不得触碰 REQ-3 文件 | **目标形态案（红）** | 0.6s |
| case-baseline-count | AC-06 | unittest discover 收集成功（导入完整性）；收集数 >=75；17 个钉名历史套件存在且非空 | 现行即绿 | 1.8s |
| case-behavior-smoke | AC-03 | 16 个活面探针（公开面 5/匿名拒绝 3/错误码 1/用户令牌 repo 解析 4/PAT 1/sigT 2），全部钉名状态码 + 错误码，进程内 TestClient + 私有 HOME 隔离 | 现行即绿 | 14.0s |

目标形态案的红理由（起草期实跑记录，非静态 skip）：

- case-structure-imports：57 条失败——55 个公开函数当前全部由 aidev.service 自身实现（须重导出自子模块）+ 兼容面落盘文件含 61 个顶层函数定义 + 实现模块数 1 < 3。
- case-structure-createapp：73 个处理器仍定义于 create_app 闭包（__qualname__ 含 "<locals>"）；69 个处理器 __module__ == aidev.web.app；处理器实现模块数 1 < 3。
- case-step-commits：基线之上实现提交数 0 < 4。
- 以上红态在模块化按规格完成后必须全部转绿，逐条红由对应 AC-01/02/08 的具体钉名条款。

### 3.2 T18 最终 23 冻结案（字节级复用，逐件核对 SHA-256）

复用来源：task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4，spec-d2f55adc-278e-47b7-8af7-6a2528941f4e v2。起草期经 `GET /api/tasks/<T18-task-id>/assets/<name>` 远程取得并与状态仓冻结件 sha256 逐件核对一致后入库。22 案（case-submit-report 至 case-gates-regression-b 及 case-self-target-form、case_t18_common.py 夹具）字节不变，行为探针全集与 v2 实测基线（1.0~21.0s/案）完全保持；**case-contract-interfaces 为 T20 自体版**——原案经 SIGNET_STATE_REPO 哈希定位冻结 spec 目录，在 T20 账本中同名字节复用会命中路径排序在前的 T18 v2 contract，退化为对旧规格的重复自验（假验证）；自体版保留原探针全集（interfaces/环境/dependency_files/一案一行/资产 hash），仅改定向逻辑为优先匹配 contract_id=t20-core-modularization-contract 的本任务 contract，并新增 T18 23 案 id 全集核对探针。此改编是实现"23 案全量在验"的必要措施，列入 deviations 请 operator 裁决知悉。

## 4. 行为兼容的证明矩阵（REQ-4）

| 面 | 机测证据 |
|---|---|
| 路由与请求响应 | case-structure-routes（73 对钉名全集 + 唯一注册）+ case-behavior-smoke（16 探针） |
| 鉴权矩阵 | smoke 的匿名/用户/PAT/sigT/cookie 面探针 + T18 case-regression-t17（守卫与项目边界） |
| 错误码 | smoke 钉名 9 个错误码 + T18 各案拒绝码探针（submit/verify/close/veto 全族） |
| 事件负载与状态机 | T18 23 案全链（claim/freeze/refreeze/verify/reject/close/ship/void/adjudication/veto） |
| Git 副作用与存储布局 | T18 case-close-*/case-verify-*/case-merge-conflict + case-regression-builtin |
| 公开导入 | case-structure-imports（55 函数签名钉名）+ case-baseline-count（测试套件可收集） |
| 全量回归 | case-baseline-count（只增不减机测红线）+ AC-09 人工直跑 |

## 5. 小步拆分顺序（REQ-6，每步：搬一个内聚领域 → 针对性回归 + 结构护栏绿 → 单独提交 → 可独立回退）

逐步回归口径（与 AC-08 一致，取代"每步全量基线"）：REQ-5/REQ-6 要求的是任务最终独立全量验收与每步小步可回退，逐步全量会重复消耗约 8×18 分钟，属过度验收。因此：

- **每步完成后**：运行该步触及领域的针对性回归（§5.1 钉名清单，须全绿）+ 全部结构护栏案直跑（case-structure-routes/imports/createapp/boundary/diff-scope/step-commits/baseline-count/behavior-smoke，秒级）+ `py_compile`；任一项红即回退该步提交排查，不得带红进下一步。
- **全部拆分完成后**：`python -m unittest discover -s tests` 全量基线至少完整执行一次并绿（后台起跑给足超时），证据入 submit 报告；operator 的最终全量直跑继续由 AC-09 人工门保留。
- **提交与推送**：实现回合建议按平台仓工作副本上 4～8 个小步本地 commit 组织（对应下方 8 步，允许合并相邻小步）——**此为组织建议而非额外硬上限**，机测门只钉下限；全部本地 commit 在实现回合**不 push**；最终由 operator `close --ship` 把整条提交链推入远端——验收不得假设只有单个 ship commit。机测底线（基线之上提交数 >=4、逐提交范围护栏）由 case-step-commits 钉住，本案探针本回合不变。

8 步顺序（钉名不变）：

1. **S1 service 证据/提交域**：evidence 9 函数 + submit/block/enhancement 5 函数 + read_report/validate_active_lease 移入 service/evidence.py、service/submissions.py；aidev.service 同步重导出。
2. **S2 service 需求域**：requirement CRUD/确认/收口/归并 15 函数 → service/requirements.py。
3. **S3 service 领取/租约域**：claim/claim_with_sigt/claim_authoritative/validate_workspace_pin/collect_expired_leases/last_claim_delegate → service/claims.py。
4. **S4 service 同步域**：validate_uploaded_proposals/synchronize/synchronize_uploaded/_synchronize_core → service/sync.py。
5. **S5 service 任务包/状态/台账域**：build_task_package/spec 资产/status/task_log/init/init_task/trace/pin 传播/PAT 事件等其余函数 → service/packages.py、service/ledger.py；此时 aidev/service.py 只剩重导出。
6. **S6 web 模型与助手**：22 个请求模型 → web/models.py；上传/资产摘要校验 4 函数 → web/uploads.py；公开路径/鉴权助手（_is_public_path、path_authorization、authenticate_header、pat_path_allowed 等）→ web/authnz.py。
7. **S7 web API 路由按域**：需求/任务/项目/PAT/生命周期编排端点从 create_app 闭包搬出 → web/routes_*.py 模块（端点函数签名与装饰器路径逐字不动）。
8. **S8 web 页面路由与 create_app 收口**：14 个页面端点 → web/routes_pages.py；create_app 只留组合/中间件/注册。

### 5.1 每步针对性回归清单（触及领域测试，非穷举；清单外同域测试由最终全量兜底）

| 步骤 | 针对性测试文件 | 说明 |
|---|---|---|
| S1 证据/提交域 | test_freeze_submit_gates、test_execution、test_evidence_project_routing、test_collaboration | submit/block 报告门、证据路由与材料化、协作校验 |
| S2 需求域 | test_refreeze、test_execution、test_operator_skill | 需求条目/判据文本与 freeze/refreeze 门、需求文档面 |
| S3 领取/租约域 | test_core_workflow、test_sync_conflicts、test_freeze_submit_gates、test_project | claim 原子性/租约/过期/权威通道 |
| S4 同步域 | test_sync_conflicts、test_core_workflow、test_collaboration | 提案应用、分歧拒绝、协作同步 |
| S5 任务包/台账域 | test_lifecycle、test_veto、test_clone_maintenance、test_init_repository、test_verify_async_wiring | 生命周期事件、veto、克隆维护、仓库初始化 |
| S6 web 模型/助手 | test_evidence_project_routing、test_global_task_location_boundary | 上传/资产与鉴权助手活面 |
| S7 web API 路由 | test_freeze_submit_gates、test_execution、test_global_task_location_boundary、test_evidence_project_routing | API 端点活面 |
| S8 页面/收口 | test_global_task_location_boundary、test_evidence_project_routing、test_verify_async_wiring + 全部结构护栏案 | 页面会话与异步接线、组合收口结构 |

每步红线：不得改动任何被搬函数的函数体（只允许整函数移动 + import 调整）；任一步红即回退该步提交排查。S1~S5 与 S6~S8 两大段之间允许独立回退（service 拆完 web 未动时平台仍完整可用，反之亦然）。

## 6. 验收字面环境

- `SIGNET_BASE_URL` 指向 8124 段被测服务自引用；机器用例由服务端执行并取服务端进程环境；默认 8000 必须空闲。
- `SIGNET_STATE_REPO` 为可弃置平台状态仓克隆，origin 挂 bare 汇仓；`SIGNET_PLATFORM_REPO` 为平台仓工作副本（含基线 commit 与实现提交），仅定位被测代码。
- 编排账号 `t18-orch` 由验收人事先建立（T18 冻结案夹具钉名），close 后 disable；T18 原案自建临时 file:// 远端与 worktree，验收后清理。
- `allowed_env` 含标准九项 + SIGNET 三件套 + PYTHONUTF8；全部资产零硬编码平台路径（从 SIGNET_PLATFORM_REPO 派生）。
- 目标形态案（imports/createapp/step-commits）实现完成后转绿；现行即绿案全程不得变红；AC-09 未获人工证据不得 close。

## 7. 范围外与裁决请求

- 不纳入 REQ-3：projects.py（注册表/凭据/askpass/克隆同步）与 signet_client.py（CLI 薄壳）保持单文件原状；pages.py、specs.py、lifecycle.py 不在首批强制范围，只在被搬动代码需要时做最小 import 调整。
- 不改任何端点的方法/路径/请求响应/错误码/事件；不改存储目录布局（clones/、code-mirrors/、code-verifications/、tasks/、specs/ 等）。
- 不新增测试文件以外的任何文件类别；如实现中发现必须改 tests/ 才能过基线，说明破坏了公开导入兼容，应停止并 block，而不是改测试。
- 裁决请求：①case-contract-interfaces 的 T20 自体版改编（§3.2）是否认可；②AC-08 机测底线 >=4 提交（task-draft 建议 8 步，实现可合并相邻小步，但不得一笔全仓重写）；③编排账号复用 t18-orch（冻结案夹具钉名）而非新建 t20- 前缀账号。
