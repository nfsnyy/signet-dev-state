---
{
  "created_at": "2026-11-24T09:47:01.428Z",
  "lease": {
    "claimed_at": "2026-11-25T02:05:35.911Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-26T02:05:35.911Z",
    "proposal_id": null
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "core-modularization",
  "spec_id": "spec-ff8f22b6-8526-4597-b090-6fc6779475bb",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "40266261118d814a5c78d232bdf8024f21b95dfaec38a27fdf0e65df9dd80a9b",
      "version": "3"
    },
    "contract": {
      "sha256": "991da9717178cbee4c4813bf2221e399da2114f5125c388859f5ad74a0297576",
      "version": "3"
    },
    "mapping": {
      "sha256": "ad086eb108a139fce2f74124bc276ddcde66215967c2ba94e2ac9442775b25ac",
      "version": "3"
    },
    "spec_id": "spec-ff8f22b6-8526-4597-b090-6fc6779475bb"
  },
  "state": "In Progress",
  "task_id": "task-df206192-f39e-4af8-afb4-634ae403c145",
  "title": "T21 core-modularization：项目与客户端模块化（零行为变化）",
  "updated_at": "2026-11-25T02:05:36.030Z",
  "void_reason": null
}
---
# T21 core-modularization 任务说明（起草草案，随 freeze 吞并进账本正文）

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围仅为 confirmed 需求的 REQ-3，并承接 REQ-4/REQ-5/REQ-6 的零行为变化、独立验收与小步交付要求；REQ-1/REQ-2 已由 T20（task-d46c461a-effc-4f89-bc9b-6310fa349ebb）交付，本任务不重复、不修改 T20 已交付模块；remote-platform-usage 及其它 enhancement 不顺手实现。
> 本任务为 `interface_class=false` 的内部重构：不新增 API、页面或交互，不触发 mock task 前置；平台基线 commit `b521de18a725e62a3a5e93c68de881ee08c0dd05`（T20 ship 后）。

## 1. 目标与最小总体方案

把两个单文件多职责模块按既有职责边界拆开，外部行为零变化：

1. **REQ-3 项目域**：`aidev/projects.py`（基线 898 行、46 个公开函数 + 13 个模块内私有函数）拆为——项目注册表与生命周期模块（注册表/凭据存储读写、内置项目、repo 形态校验与解析定位）、Git 凭据与 askpass 模块（凭据 CRUD/校验、askpass 脚本、credstate、git_auth_env）、服务端克隆同步模块（ensure_clone/fetch 整合/标记/任务仓检索）、项目引导骨架与初始化模块（skeleton_tree/register_project/凭据供给校验与探测）；`aidev.projects` 保留为唯一公开导入面（纯重导出，含 tests 钉名消费的 `_credstate_path`/`_probe_clone`/`run_git`/`subprocess` 属性/`GIT_IDENTITY`）。
2. **REQ-3 客户端**：`signet_client.py`（基线 1072 行、34 个公开名）拆为——HTTP 与配置模块、登录凭据与 SIGT 模块、workspace 投影与任务材料模块、agent/operator 请求构造模块、CLI parser 与命令分发模块、内置项目旧 local ship 兼容面模块；`signet_client` 保留为唯一公开导入面（纯重导出）；三个入口脚本保持薄壳零变更，客户端保持仅标准库运行时约束、不得 import 服务端 aidev 业务模块。
3. **REQ-4 零行为变化**：路由全集（73 对钉名，T20 护栏保持）、请求/响应、鉴权矩阵、错误码、事件负载、状态机、Git 副作用、存储布局、公开导入、CLI 动词面/退出码/JSON 透传形态全部保持兼容；不新增端点/页面/交互；不做无关格式化、改名或依赖升级。
4. **REQ-5 独立验收 + 结构护栏**：机测 = 7 个 T21 原生案（3 个目标形态结构案 + 1 个 CLI 冒烟案 + 2 个改编护栏案 + 1 个契约自验案）+ T20 原生回归 5 案（字节级复用，含基线只增不减计数案）+ T18 冻结案字节复用 22 案（第 23 案 case-contract-interfaces 以 T21 定向版计入原生案）；人工 = 全量基线直跑 + T18 23 案与 T20/T21 原生案直跑日志 + diff 逐提交走查。
5. **REQ-6 小步交付**：7 步拆分（§5），每步一个内聚领域、单独提交、可独立回退。

目标结构是**建议方案**：实现可在不违反验收卡的前提下调整模块命名与粒度（如把 local ship 兼容面并入请求构造域、把 credstate 并入克隆域），机测只钉行为与结构红线，不钉具体文件名（`aidev.projects` 与 `signet_client` 两个公开导入面落点除外）。

## 2. 被重构对象现状（基线 b521de1 实机快照）

| 对象 | 规模 | 内部结构 |
|---|---|---|
| aidev/projects.py | 898 行 | 46 个公开函数 + 13 个私有函数：注册表与生命周期 16、凭据与 askpass 17、克隆与同步 10、骨架与注册初始化 10、共享常量与锁 |
| signet_client.py | 1072 行 | 34 个公开名（32 函数 + 2 异常类）：HTTP/配置 13、凭据/SIGT 8、投影/任务材料 8、请求构造 2、parser/分发 5、local ship 兼容面 3（含共享私有助手） |
| aidev-agent.py / aidev-operator.py | 各 15 行 | 薄壳：`from signet_client import run` + `run("<role>")` |
| aidev-admin.py | 63 行 | 本地账号管理：`from aidev import authn`（不经 signet_client，本任务零变更） |

公开导入消费方（兼容面必须继续满足的钉名集合）：

- `aidev.projects`：`aidev/web/app.py`、`web/context.py`、`web/routes_pages.py`、`web/routes_projects.py`、`web/routes_requirements.py`、`aidev/service/claims.py`、`aidev/codeflow.py`、`aidev/lifecycle.py`（延迟导入）、`aidev/gitrepo.py`（延迟导入避免模块环）；tests 消费 `register_project/ensure_clone/fetch_integrate/get_project/clone_dir/upsert_git_credential/apply_credential_to_clone/askpass_path/write_askpass_script/write_project_marker/git_auth_env/remote_auth_args/remove_git_credential/run_git/_credstate_path/_probe_clone` 与 `mock.patch("aidev.projects.subprocess.run")`。
- `signet_client`：`aidev-agent.py`、`aidev-operator.py`（`from signet_client import run`）；T18 冻结案 case-regression-builtin（`from signet_client import local_git_ship`）。
- 导入图现状：web → service/projects；service → projects（claims）；projects → authn/domain/errors/gitrepo/jsonio；gitrepo → projects（函数级延迟）；signet_client → 仅标准库；无任何 aidev.* → signet_client 边。拆分后必须保持。

## 3. 机测设计（34 案：7 个 T21 原生案 + T20 原生 5 案 + T18 冻结案字节复用 22 案，全部 <=60s 单案上限）

### 3.1 T21 原生案（起草期已实跑，时长为实测值）

| case_id | AC | 探针全集 | 起草期状态 | 实测 |
|---|---|---|---|---|
| case-structure-projects | AC-01/05 | 46 公开函数 + 2 测试消费私有名（48 钉名）签名钉名；subprocess/run_git/GIT_IDENTITY 附属属性；兼容面落盘零顶层 def/class；实现模块数 >=3；6 个下游消费模块导入链 | **目标形态案（红）** | 0.9s |
| case-structure-client | AC-02/05 | 34 公开名签名钉名；兼容面零顶层 def/class；实现模块数 >=3；全部客户端模块仅标准库 import（零 aidev 依赖）；入口脚本 `from signet_client import run` 钉名 | **目标形态案（红）** | 0.3s |
| case-cli-smoke | AC-03 | 9 个 CLI 探针：三入口 --help 动词面（11/16/4 钉名）、health 活/死端口（0/3）、handoff-inspect 垃圾令牌纯本地 sigt.invalid、status 空工作区 task.not_found、login 错误口令 401→退出 4、未知动词退出 2 | 现行即绿 | 7.1s |
| case-structure-boundary | AC-04/05 | T20 探针全集保持（service↛web、web/service 子图无环、领域函数不落 web 层）+ T21 新增：projects↛web/service、client↛aidev、aidev↛client、projects/client 子图无环 | 现行即绿 | 1.6s |
| case-diff-scope | AC-07 | git diff（含未跟踪）相对基线 b521de1 的全部变更 ⊆ aidev/projects.py、aidev/projects/**、signet_client.py、signet_client/**；入口脚本零触碰；兼容面落点删除须已包化 | 现行即绿（基线空 diff） | 1.0s |
| case-step-commits | AC-08 | 基线之上实现提交数 >=4；每个提交变更文件独立落在目标领域内；任何提交不得触碰入口脚本与 T20 已交付模块 | **目标形态案（红）** | 0.4s |
| case-contract-interfaces | AC-06/07 | 契约结构自验：interfaces 显式 null、环境白名单、dependency_files、一案一行、card/mapping 覆盖、资产 hash、T18 23 案 + T20 5 案 + T21 6 案 id 全集核对 | 现行即绿 | 0.5s |

目标形态案的红理由（起草期实跑记录，逐条对应 AC-01/02/08 钉名条款）：

- case-structure-projects：50 条失败——48 个钉名函数（46 公开 + `_credstate_path`/`_probe_clone`）当前全部由 aidev.projects 自身实现（须重导出自子模块）+ 实现模块数 0 < 3 + 兼容面落盘文件含 59 个顶层函数定义。
- case-structure-client：36 条失败——34 个钉名公开名当前全部由 signet_client 自身实现 + 实现模块数 0 < 3 + 兼容面落盘文件含 34 个顶层函数/类定义。
- case-step-commits：基线之上实现提交数 0 < 4。
- 以上红态在模块化按规格完成后必须全部转绿。

### 3.2 T20 原生回归案（字节级复用，逐件核对 SHA-256）

复用来源：task-d46c461a-effc-4f89-bc9b-6310fa349ebb，spec-e63f984a-da00-4751-8331-c288955c277e v1（状态仓冻结件）。起草期与冻结件 sha256 逐件核对一致后入库（核对记录见提交证据 t20-byte-reuse-hash-check.json）：case-structure-routes（1.8s）、case-structure-imports（2.0s）、case-structure-createapp（2.1s）、case-baseline-count（1.7s，收集 75）、case-behavior-smoke（18.2s）与夹具 case_t20_common.py 字节不变——T21 不触碰 web/service，该五案全程必须保持绿。T20 的 case-diff-scope/case-step-commits/case-structure-boundary/case-contract-interfaces 四案因目标领域与基线 commit 不同，以 T21 定向版替代（探针全集保持 + 领域/基线扩展），列入裁决请求①。

### 3.3 T18 最终 23 冻结案（字节级复用，逐件核对 SHA-256）

复用来源同 T20（task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4，spec-d2f55adc-278e-47b7-8af7-6a2528941f4e v2，经 T20 冻结件中转核对）：case-submit-report、case-submit-shape-a/b/c、case-submit-remote-objects、case-submit-source-pin、case-verify-worktree、case-verify-pin-positive/tamper、case-code-credentials、case-main-advanced-reject/reverify、case-merge-conflict、case-close-ship/retry/recovery、case-regression-builtin、case-regression-t17、case-regression-project-draft、case-gates-regression、case-gates-regression-b、case-self-target-form 与夹具 case_t18_common.py 字节不变。其中 case-regression-t17（项目注册/不可改绑/凭据只写）、case-regression-builtin（`local_git_ship` 旧 ship 兼容面）、case-regression-project-draft（非内置项目起草提交）即 REQ-3 触及领域的直接历史回归；其余 20 案经项目克隆/fetch/凭据链路间接覆盖 projects 域。case-contract-interfaces 为 T21 定向版（§3.1），替代 T18 同名案。

### 3.4 用例时长纪律（T13 规范对账）

- 全部 34 案起草期实跑：T21 原生案 0.3~7.1s；T20 复用案 1.6~13.0s；T18 复用案 0.9~21.2s——可弃置字面环境（8124 段被测服务 + 可弃置状态仓克隆 + 私有 HOME）全量扫场 31 绿 + 3 目标形态红、零意外（证据 draft-case-sweep.json）。
- 单案上限 60s（SIGNET_CASE_TIMEOUT 缺省）下无超 45s 案件，无需拆案；全量 unittest（>10 分钟）超单案上限，归【人工】AC-09，机测以 case-baseline-count 钉住只增不减与套件可收集。

## 4. 行为兼容的证明矩阵（REQ-4）

| 面 | 机测证据 |
|---|---|
| 路由与请求响应 | case-structure-routes（73 对钉名全集 + 唯一注册，T20 保持）+ case-behavior-smoke（16 探针） |
| 鉴权矩阵 | smoke 的匿名/用户/PAT/sigT/cookie 面探针 + T18 case-regression-t17（守卫与项目边界） |
| 错误码 | smoke 钉名 9 个错误码 + case-cli-smoke 退出码面（0/2/3/4）+ T18 各案拒绝码探针 |
| 事件负载与状态机 | T18 23 案全链（claim/freeze/refreeze/verify/reject/close/ship/void/adjudication/veto） |
| Git 副作用与存储布局 | T18 case-close-*/case-verify-*/case-merge-conflict + case-regression-builtin（local_git_ship add/commit/push 语义） |
| 公开导入 | case-structure-projects（48 钉名）+ case-structure-client（34 钉名）+ case-structure-imports（service 55 钉名，T20 保持）+ case-baseline-count（套件可收集） |
| CLI 行为 | case-cli-smoke（动词面/退出码/JSON 形态 9 探针）+ tests test_skill/test_operator_skill（动词-文档一致性，含于全量基线） |
| 全量回归 | case-baseline-count（只增不减机测红线）+ AC-09 人工直跑 |

## 5. 小步拆分顺序（REQ-6，每步：搬一个内聚领域 → 针对性回归 + 当前应绿护栏绿 → 单独提交 → 可独立回退）

逐步回归口径（与 AC-08 一致）：REQ-5/REQ-6 要求任务最终独立全量验收与每步小步可回退，逐步全量会重复消耗约 7×18 分钟，属过度验收。因此区分**逐步门禁**与**最终全绿门禁**：

- **逐步门禁（每步完成后）**：运行该步触及领域的针对性回归（§5.1 钉名清单，须全绿）+ 当前应绿的非目标形态结构护栏案直跑（case-structure-routes/imports/createapp/boundary/diff-scope/baseline-count/behavior-smoke/cli-smoke/contract-interfaces，秒级）+ `py_compile`；三个目标形态案在对应目标尚未完成时允许保留规格红、不算该步失败——case-structure-projects 至 S4 完成时必须转绿，case-structure-client 至 S7 完成时必须转绿，case-step-commits 在基线之上实现提交数达到 4 笔后必须转绿；任一当前应绿项失败即回退该步提交排查，不得带红进下一步。
- **最终全绿门禁（全部拆分完成后）**：34 个冻结案必须最终全绿（含三个目标形态案全部转绿），且 `python -m unittest discover -s tests` 全量基线至少完整执行一次并绿（后台起跑给足超时），证据入 submit 报告；operator 的最终全量直跑继续由 AC-09 人工门保留。
- **提交与推送**：实现回合建议按平台仓工作副本上 4～7 个小步本地 commit 组织（对应下方 7 步，允许合并相邻小步）——**此为组织建议而非额外硬上限**，机测门只钉下限；全部本地 commit 在实现回合**不 push**；最终由 operator `close --ship` 把整条提交链推入远端——验收不得假设只有单个 ship commit。机测底线（基线之上提交数 >=4、逐提交范围护栏）由 case-step-commits 钉住。

7 步顺序（钉名不变）：

1. **S1 projects 注册表与生命周期域**：注册表/凭据存储读写、内置项目、repo 形态校验与解析定位（load/save_registry、load/save_credentials、get/put/update_project、builtin_record、ensure_builtin、validate_repo_url 族、project_id_for_repository、search_task_repo 等）→ projects/registry.py；aidev.projects 同步重导出。
2. **S2 projects 凭据与 askpass 域**：凭据 CRUD/校验、askpass 脚本、credstate、git_auth_env/remote_auth_args、apply_credential_to_clone → projects/credentials.py。
3. **S3 projects 克隆与同步域**：ensure_clone、fetch_integrate、clone 标记、_local_and_upstream、模板目录 → projects/clones.py。
4. **S4 projects 骨架与注册初始化域**：skeleton_tree 及骨架常量、register_project、凭据供给校验/_probe_clone、project_credentials_view → projects/bootstrap.py；此时 aidev/projects.py（或 projects/__init__.py）只剩重导出与 subprocess 属性。
5. **S5 client HTTP/配置与凭据/SIGT 域**：常量与超时、ClientInputError/ServiceUnavailable、base_url/token/user 解析、server-secret、store_client_config、multipart/perform、verify_sigt_local/inspect_handoff/workspace_handoff_token → signet_client/http.py、credentials.py（或同域单模块）。
6. **S6 client 投影/任务材料与 local ship 兼容面域**：resolve_task_id、contract_assets、pull_package/_land_package_files/land_projection/land_handoff_workspace/handoff_claim、_git_local/local_git_ship/run_local_ship → signet_client/projection.py、legacy_ship.py。
7. **S7 client 请求构造与 parser/分发收口域**：build_request/present、parser_for、run/dispatch_request/land_after_success/emit_* → signet_client/requests.py、cli.py；此时 signet_client.py（或 signet_client/__init__.py）只剩重导出。

### 5.1 每步针对性回归清单（触及领域测试，非穷举；清单外同域测试由最终全量兜底）

| 步骤 | 针对性测试 | 说明 |
|---|---|---|
| S1 注册表域 | test_project、test_evidence_project_routing、test_global_task_location_boundary、test_core_workflow | 注册表读写、repo 解析次序、任务定位边界 |
| S2 凭据/askpass 域 | test_git_credential_hygiene、test_clone_maintenance、test_evidence_project_routing | 凭据只写不回显、askpass 供给、credstate 失效 |
| S3 克隆/同步域 | test_clone_maintenance、test_global_task_location_boundary、test_evidence_project_routing | ensure_clone/fetch 整合、标记与检索 |
| S4 骨架/注册域 | test_project、test_git_credential_hygiene + case-regression-t17 直跑 | 骨架落盘、注册校验、凭据探测 |
| S5 client HTTP/凭据域 | test_skill、test_operator_skill + case-cli-smoke 直跑 | 配置解析、错误面、动词-文档一致 |
| S6 投影/ship 域 | case-regression-builtin 直跑、case-cli-smoke | local_git_ship 兼容面、任务包落地 |
| S7 请求/分发域 | test_skill、test_operator_skill + case-cli-smoke、case-submit-shape-a 直跑 | parser/分发/退出码、请求构造形态 |

每步红线：不得改动任何被搬函数的函数体（只允许整函数移动 + import 调整）；任一步当前应绿项红即回退该步提交排查（目标形态案仅允许 §5 逐步门禁钉名的阶段性规格红）。S1~S4 与 S5~S7 两大段之间允许独立回退（projects 拆完 client 未动时平台仍完整可用，反之亦然）。

## 6. 验收字面环境

- `SIGNET_BASE_URL` 指向 8124 段被测服务自引用；机器用例由服务端执行并取服务端进程环境；默认 8000 必须空闲。
- `SIGNET_STATE_REPO` 为可弃置平台状态仓克隆，origin 挂 bare 汇仓；`SIGNET_PLATFORM_REPO` 为平台仓工作副本（含基线 commit b521de1 与实现提交），仅定位被测代码。
- 编排账号 `t18-orch` 由验收人事先建立（T18 冻结案夹具钉名），close 后 disable；T18 原案自建临时 file:// 远端与 worktree，验收后清理。
- `allowed_env` 含标准九项 + SIGNET 三件套 + PYTHONUTF8；全部资产零硬编码平台路径（从 SIGNET_PLATFORM_REPO 派生）。
- 目标形态案（structure-projects/structure-client/step-commits）实现完成后转绿；现行即绿案全程不得变红；AC-09 未获人工证据不得 close。

## 7. 范围外与裁决请求

- 不纳入 REQ-1/REQ-2 返工：aidev/web/** 与 aidev/service*（T20 已交付）保持原状零变更；pages.py、specs.py、lifecycle.py 不在本批范围，只在被搬动代码需要时做最小 import 调整（机测钉名为零变更——如发现必须调整即停止并 block）。
- 不改任何端点的方法/路径/请求响应/错误码/事件；不改存储目录布局（clones/、code-mirrors/、code-verifications/、tasks/、specs/ 等）；不改 CLI 动词面/退出码/JSON 透传形态。
- 不实现 remote-platform-usage；不做 REQ-3 之外的模块整理；不做任何功能变化或行为"改进"；不新增测试文件以外的任何文件类别——如实现中发现必须改 tests/ 才能过基线，说明破坏了公开导入兼容，应停止并 block，而不是改测试。
- 裁决请求：①T20 四案（case-structure-boundary/diff-scope/step-commits/contract-interfaces）的 T21 定向版改编（探针全集保持 + 目标领域/基线 commit/钉名集合扩展，§3.1/§3.2）是否认可——T20 对 T18 case-contract-interfaces 的自体版改编有同型先例；②AC-08 机测底线 >=4 提交（task-draft 建议 7 步，实现可合并相邻小步，但不得一笔全仓重写）；③编排账号复用 t18-orch（T18 冻结案夹具钉名）而非新建 t21- 前缀账号；④入口脚本零变更钉名——aidev-admin.py 直接 import aidev.authn 不经 signet_client，三入口脚本均不随拆分调整（其调用关系经兼容面重导出自然保持），是否认可；⑤REQ-3"内置项目旧 local ship"兼容面按 signet_client 第六域保留 `local_git_ship`/`run_local_ship` 钉名（T18 case-regression-builtin 直接消费），是否认可。
