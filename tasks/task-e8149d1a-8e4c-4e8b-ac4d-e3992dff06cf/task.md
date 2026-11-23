---
{
  "created_at": "2026-11-17T03:12:48.739Z",
  "lease": {
    "claimed_at": "2026-11-23T05:21:40.826Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-24T05:21:40.826Z",
    "proposal_id": null
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "multi-project-support",
  "spec_id": "spec-392656b0-9517-41b6-9b70-ed0059278910",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "786604fc24fd7e8374068505cd5e32be42105bea2951aed9730ec3e3dd2855d4",
      "version": "5"
    },
    "contract": {
      "sha256": "a4082b5a4dbb60a4e2f45b7c670678ae305f8294fa9bdb341e53aeca075a96b3",
      "version": "5"
    },
    "mapping": {
      "sha256": "0867f3e6b1698eae28cabc5af842d0b5b801bb1a41837aaac4a3aa252cad3927",
      "version": "5"
    },
    "spec_id": "spec-392656b0-9517-41b6-9b70-ed0059278910"
  },
  "state": "In Progress",
  "task_id": "task-e8149d1a-8e4c-4e8b-ac4d-e3992dff06cf",
  "title": "T17 multi-project-support：项目注册、状态隔离、项目级凭据与引导骨架",
  "updated_at": "2026-11-23T05:21:40.826Z",
  "void_reason": null
}
---
# T17 multi-project-support 任务说明（起草草案，随 freeze 吞并进账本正文）

> 本文档经 contract.environment.dependency_files 声明为 task-draft.md 资产，freeze 时按 REQ-1 吞并机制
> 并入权威 task.md 正文（替换"待补充"占位）。变更面清单是本文档核心，实现会话以此 + 冻结三件套为准绳。
> 需求：multi-project-support（confirmed，REQ-1～REQ-4，REQ-5～REQ-8 属后续任务，见 §8）。

## 1. 需求与目标形态

T16（api-remote-ready）落地后，平台全链路已远程就绪：CLI 经 HTTP 完成全部动词，服务端只接触自己的
绑定存储。T17 在此基础上引入**多 project**：owner 能注册真实软件项目（显式绑定一个状态仓 + 一个代码仓），
平台为每个项目维护独立服务端状态仓克隆，`project_id` 成为需求、任务、规格、事件与凭据的路由和隔离边界，
PAT/SIGT 能力令牌限定项目范围，新项目自带引导骨架。

目标形态（验收后）：

- 平台自身项目（绑定仓）以**内置项目**身份自动入册；owner 经 `/projects` 页面或 API 注册新项目；
- 注册必须同时给出状态仓与代码仓（远端仓 URL 形态，人事先创建）；缺代码仓明确拒绝，
  任何形态都不得回退到 `SIGNET_PLATFORM_REPO` 或平台自身仓；
- 每项目独立服务端克隆：读前 fetch、写后 commit/push；behind 自动整合、diverged 明确拒绝
  （`sync.diverged_remote`，T16 钉名保持）；客户端不需要状态仓本地副本；
- 凭据模型三族分离（AC-10/AC-19）：平台 API PAT 只挂 `project_id` + 现有操作 scope
  （requirement:create/update/submit 族），不携带 Git 权限、无 `repo_kind`，可吊销、可审计
  （pat.issued / pat.revoked 事件落对应项目状态仓）；服务端 Git 凭据为 state/code 两仓
  独立配置（file:// 免密、HTTPS Git PAT、既有 SSH agent；秘密只写不回显、存服务端数据目录、
  不进 state 仓），不复用 API PAT，本期不做 agent 分发；PAT/SIGT 跨项目读写一律 403 零副作用，
  鉴权先项目边界后操作权限（同项目无操作权限 → 403 authz.pat_scope_denied）；
- 注册成功即初始化引导骨架（目录结构 + 含反哺协议的初始 hints.md + 首个引导需求），
  平台规范经 `/api/norms/*` 引用，不复制其它项目历史。

## 2. 数据模型与存储（实现锚）

| 存储 | 内容 | 位置锚 |
|---|---|---|
| 服务端注册表 | 项目记录 `{project_id, name, state_repo, code_repo, status, owner, created_at, builtin}` | 服务端数据目录（与 users.json / pats.json 同族），`builtin=true` 的记录由启动自检从绑定仓 project.json 生成/核对 |
| 项目状态仓克隆 | 每注册项目一份独立 git 克隆 | 服务端数据目录下按 project_id 隔离的子目录；内置项目=绑定存储本身（T16 语义不动） |
| 会话活动项目 | 会话（cookie）携带 `active_project`，页面/API 省略 repo 时落活动项目 | 会话存储扩展字段；未登录/未设置时落内置项目 |
| sigt repo 字段 | `mint_sigt(task, actor, repo)` 的 repo 字段改记**项目 project_id**（逻辑 id） | 任务解析时校验 sigt.project == 任务所属项目，不符即拒 |
| PAT payload | 新增项目绑定：`{v, user, scope, obo, exp}` 扩 `project_id`（无 repo_kind） | 注册表同族存储；跨项目使用即拒（先项目边界后操作权限） |
| 服务端 Git 凭据 | state/code 各一 `{repo, method(file\|https_pat\|ssh_agent), secret_ref, updated_at}`，秘密只写不回显 | 服务端数据目录（与 users.json / pats.json 同族），不进 state 仓、不进任何响应/列表/事件/日志/任务包 |

repo 解析次序（泛化 T16 resolve_repo，向后兼容）：① 省略 → 会话活动项目（无则内置项目）；
② 路径形态 → 400 `repo.invalid_identifier`（T16 钉名保持）；③ 逻辑 id 命中注册表（含内置）→
该项目克隆；④ 未知逻辑 id → 404 `repo.not_found`（T16 钉名保持）。停用项目 → 409 `project.disabled`。

## 3. 变更面清单（端点 × 变更点）

图例：【NEW】=新增端点/页面；【MOD】=变更既有面；【KEEP】=语义保持（回归锚）。

| 端点/面 | 现行形态 | 变更后形态 |
|---|---|---|
| GET /api/projects | 不存在 | 【NEW】项目列表（含 status/builtin），user_token/session_cookie 200，匿名 401，PAT/sig t 403 |
| POST /api/projects | 不存在 | 【NEW】注册：body {name, state_repo, code_repo, credentials?}；校验序：形态 → 回退禁 → 凭据供给（非 file:// 仓未供给凭据 → 400 project.credential_required；user:pass@ 嵌入 URL → 400 project.repo_url_with_credentials）→ 可达性；成功 → 建记录 + 服务端克隆 + 骨架首笔 push + project.registered 事件（绑定仓）；错误码见卡 AC-01/02/14/19 |
| GET /api/projects/{project_id} | 不存在 | 【NEW】详情；未知 → 404 project.not_found |
| POST /api/projects/{project_id}/configure | 不存在 | 【NEW】仅改 name 与凭据（credentials upsert，秘密只写不回显）；首版不支持改绑——携 state_repo/code_repo → 400 project.repo_immutable 零副作用；内置项目 → 409 project.builtin_protected；project.configured 事件（绑定仓，无秘密） |
| POST /api/projects/{project_id}/credentials/remove | 不存在 | 【NEW】删除平台侧凭据记录（body {repo: state\|code}）——删除平台侧记录 ≠ 吊销 Git 托管平台 PAT；git_credential.removed 事件（元数据键 project_id/repo）；错误码见卡 AC-19 |
| POST /api/projects/{project_id}/disable、/enable | 不存在 | 【NEW】停用/启用；停用期该项目全部读写 → 409 project.disabled；内置 → 409 project.builtin_protected；project.disabled / project.enabled 事件（绑定仓）；无删除动词 |
| GET /api/projects/{project_id}/credentials | 不存在 | 【NEW】项目凭据元数据列表（无令牌明文），凭据按项目隔离 |
| POST /api/pats | {label, scope, expires_in} | 【MOD】增 project_id（必填）；scope 为现有操作数组；无 repo_kind、不携带 Git 权限；鉴权先项目边界后操作权限（跨项目 403 authz.project_denied / 同项目无权限 403 authz.pat_scope_denied）；pat.issued 事件（六键）落**该凭据所属项目**状态仓；响应恰七键（无 repo_kind） |
| POST /api/pats/{pat_id}/revoke、GET /api/pats | 本人吊销/列表 | 【KEEP】+ pat.revoked 事件落对应项目状态仓；吊销后跨项目/本项目一律 401 auth.pat_revoked |
| 全部既有动词（tasks/requirements/freeze/verify/…） | repo=单绑定仓 | 【MOD】repo 泛化为任意注册 project_id（解析次序见 §2）；跨项目任务读 → 404 task.not_found；其余行为与 T16 钉名一致 |
| POST /api/tasks/{task_id}/submission 等 sigt 面 | sigt.repo=仓路径 | 【MOD】sigt.repo=project_id；sigt 项目 ≠ 任务项目 → 403 authz.project_denied |
| GET /api/tasks、GET /api/tasks/{task_id}、GET /api/tasks/{task_id}/events | 绑定仓读面 | 【MOD】按解析后的项目读；【KEEP】响应形貌与匿名语义（T6/T12 钉名） |
| 页面 /projects、/projects/{project_id} | 不存在 | 【NEW】列表+注册、详情+配置+凭据+停用（mock 先行，见 §5）；注册表单=FORM-01 五控件，state_credential/code_credential 可选只写 password 映射 API credentials.state/code 秘密 |
| 顶栏项目切换器 | 不存在 | 【NEW】全站顶栏：当前项目标识 + 每项目"切换"按钮（button-only 表单 POST /projects/{project_id}/switch，零命名字段，不污染 FORM-01 控件集）；切换=写会话 active_project，303 回来源页 |
| 页面 /settings | PAT 表单 {label, scope, expires_in} | 【MOD】增 project 必选 select（选项=注册表项目，页面字段 project 映射 API 字段 project_id）；PAT 表格增"项目"列；服务端 Git 凭据配置 v1 走 API（configure/凭据删除），不落页面表单 |
| 页面概况/任务/需求 | 顶栏 4 入口 | 【MOD】导航增"项目"入口（各页集合一致）；顶栏显示当前项目名 |

## 4. 机测用例规划（24 案，全部目标形态、起草红/实现绿；5 案为现行即绿回归护栏）

| case_id | 覆盖 AC | 探针要点 | 预估 |
|---|---|---|---|
| case-project-register | AC-01 | 成功注册（返回 8 键 project、独立克隆建立）+ 缺 code_repo/state_repo → 400 钉名码 + 路径形态 → 400 project.repo_path_forbidden + 零副作用抽查 | <30s |
| case-platform-repo-guard | AC-02 | SIGNET_PLATFORM_REPO 环境值/路径派生/平台仓 project_id/绑定仓路径 四类回退形态 → 400 project.platform_repo_forbidden 零副作用 | <20s |
| case-project-lifecycle | AC-03 | 列表/详情/改名/configure 改地址 400 project.repo_immutable 零副作用（详情回显旧地址、账本原地保留、远端 HEAD 不前进、不落 project.configured）/停用读写 409 且远端不前进/启用恢复；DELETE 405|404；代码仓远端零写 | <40s |
| case-builtin-project | AC-04 | 内置项目入册（builtin=true、project_id=绑定仓 project.json）；停用/configure（含携仓库地址）→ 409 project.builtin_protected | <15s |
| case-isolation | AC-05 | 双项目各建任务/需求/事件；B 上下文读 A 任务 404、A 需求不进 B 列表、A 凭据不进 B 凭据列表；零副作用 | <35s |
| case-state-fetch | AC-06 | 绕过平台向项目远端 push → 平台读面立即可见（读前 fetch） | <25s |
| case-state-push | AC-07 | 写后远端前进+事件落远端；远端移走写动词整体失败无半态、恢复后可写 | <30s |
| case-state-conflict | AC-08 | behind 整合不丢外部提交；diverged 拒 sync.diverged_remote，零副作用以目标项目远端 HEAD/events 字节/读面任务列表为证 | <35s |
| case-cross-project-denial | AC-09 | A 案：任务/需求全端点族跨项目 403 零副作用、跨项目 sigt 403/404、鉴权顺序正对照（同项目已授权需求端点 200 / 同项目无操作权限 403 authz.pat_scope_denied） | <35s |
| case-cross-project-denial-b | AC-09 | B 案：凭据族（含凭据记录删除）/项目写面/sync 跨项目 403、持 A 为 B 签发 403、停用项目凭据读写本项目 409、B 远端 events 字节基线零副作用总账；案头附人工复跑命令 | <35s |
| case-credentials-issue | AC-10 | project_id 必填（缺/未知/停用拒）、scope 现有操作数组、无 repo_kind、响应恰七键、令牌当次回显、pat.issued 六键落项目仓、存储只存散列（pats.json 直读 token_sha256+project_id 元数据） | <30s |
| case-credentials-revoke | AC-11 | 吊销后一切端点 401 auth.pat_revoked；pat.revoked 两键落项目仓；列表 status=revoked 仍可见；正对照=同项目已授权需求端点 200（不写同项目 PAT 读任务必 200）；B 凭据互不影响 | <25s |
| case-bootstrap | AC-12 | 骨架文件树（requirements/、events/、specs/、tasks/、project.json）；hints.md 含"如何反哺"节锚点；引导需求 getting-started 存在且含首步指引 | <25s |
| case-bootstrap-clean | AC-13 | 空远端注册后远端内容恰=骨架全集；hints.md 只引用 /api/norms 不内嵌规范全文；无平台仓 tasks/specs 内容 | <20s |
| case-unreachable-repo | AC-14 | 不存在/非 git 远端 → 400 project.state_repo_unreachable 零副作用（无注册残留）；形态非法 code_repo → 400 project.code_repo_invalid | <25s |
| case-regression-remote | AC-15 | T16 钉名回归：health 匿名 200、tasks 匿名 401、路径形态 repo → 400 repo.invalid_identifier、未知逻辑 id → 404 repo.not_found（现行即绿） | <20s |
| case-regression-t0t16 | AC-15 | T0–T16 冻结件全集结构可执行探针：三件套互洽、command 资产在场、全部 .py py_compile、spec/用例计数（现行即绿） | <30s |
| case-gates-regression | AC-15 | A 案（现行即绿）：c1 族三码 + c2 族两码 in-proc 锚定 + /api/norms 公开面匿名抽查 | <30s |
| case-gates-regression-b | AC-15 | B 案（现行即绿）：c3 族三码 + c4 + c6 in-proc 锚定（门族探针全集 A/B 保持，单案 <45s） | <30s |
| case-self-target-form | AC-15 | 冻结 .py 资产零硬编码路径结构探针 + 净室 env 注入可运行（自指闭环，现行即绿） | <15s |
| case-pages-target | AC-17 | /projects 与 /settings 表单字段=FORM-01/02 声明（settings 四字段 label/scope/expires_in/project）、导航增"项目"且各页一致、切换器顶栏落地、全站零 <script>、CSS tokens 类名 | <25s |
| case-git-credentials-a | AC-19 | A 案（供给/配置/ssh 形态面）：URL 嵌凭据拒（400 project.repo_url_with_credentials）/ssh 未供给凭据 400 project.credential_required（先于可达性）/configure 凭据 upsert 响应与列表零秘密回显/EP-07 元数据 repo/method/ssh_agent 正向与私钥上传 400 拒 | <30s |
| case-git-credentials-b | AC-19 | B 案（更新/事件/扫描/删除面）：更新秘密双不回显/git_credential.configured 三键事件≥3 落项目仓/秘密不进 state 仓、存服务端数据目录（只写落证）/EP-13 凭据记录删除≠托管平台吊销、删除后零事件副作用 | <30s |
| case-git-credentials-c | AC-19 | C 案（恢复/携凭据注册/任务包日志面）：configure method=file 免密 200/携凭据注册首克隆骨架在场（首克隆+骨架首笔 push 成功）/任务包与 pats.json、service-audit.jsonl、users.json 零秘密 | <30s |

45s 纪律：全部单案预估 <35s（净室 SIGNET_CASE_TIMEOUT 缺省 60s 内），探针全集如上表不裁剪。

时长说明（v4）：AC-19 原单案（13 探针）因合同强制的远端操作链（读前 fetch 整合/写后 push/事件 commit）在验收机实测 120s 未结算（正式 verify 默认 60s 单案门），故按 case-gates-regression 拆 A/B 先例拆为 A/B/C 三案——探针与断言全集保持、各自独立夹具可单案执行，三案在本机可弃置环境实测均 <30s 结算（逐案日志与时长随候选件附出）。

## 5. mock task 前置规格（operator 先建、走查关闭，再 freeze 本任务）

按三件套编写规范 UI 前置门：本节给出可直接 freeze 的 mock task 三件套草案。operator 据此 init-task
（requirement=multi-project-support，interface_class=false）→ freeze → 由人完成 mock 页面与走查 →
close 后把 mock task 实际 ID 与验收 commit 回填进本任务卡 AC-16 占位（MOCK_TASK_ID / MOCK_TASK_COMMIT），
再 freeze 本任务。

**mock 交付物**：静态 HTML 四页面（`mock/projects.html`、`mock/project-detail.html`、
`mock/topbar-switcher.html`、`mock/settings-pat.html`）+ 假数据文件 `mock/fixtures.json`，
人走查用，不接服务。

**四页面 × 假数据 × 走查判据**：

1. `/projects`（mock/projects.html）：信息架构=顶栏（含切换器占位）/面包屑/页标题/注册卡
   （name、state_repo、code_repo 三必填字段 + state_credential、code_credential 两可选只写密码
   控件[映射 API credentials.state/code 秘密] + 提交按钮）/项目表格（name|project_id|状态|状态仓|代码仓|owner|创建时间|
   操作位[切换][配置][停用]）。假数据=内置 signet + alpha(active) + beta(disabled) 三项目；
   空态=表格区「尚未注册任何项目」（零项目变体同页呈现说明）；失败态=注册卡上方红字示例
   （「缺少代码仓：必须提供代码仓远端地址」）；无权限态=未登录跳转登录页（不虚构项目只读用户）。
2. `/projects/{project_id}`（mock/project-detail.html）：元信息卡/配置表单（name 字段）/凭据区
   （PAT 样例 2 条，含 project_id 与 scope 列；服务端 Git 凭据区仅 method 元数据列、无秘密）/
   停用|启用按钮/最近事件 5 条。
   无权限态=未登录跳转登录页（不呈现只读用户视图，首版无成员/角色系统）。
3. 顶栏切换器（mock/topbar-switcher.html）：当前项目标识 + 展开的切换列表（details/summary，无 JS）+
   每项目「切换」按钮；完成去向=切换后回来源页且顶栏标识变化（走查口述确认）；全局页面在项目
   上下文下的变化判据（概况/任务/需求页顶栏显示当前项目标识 mono 短码、空态说明）并入本页走查。
4. `/settings` 增量（mock/settings-pat.html）：PAT 表单增「所属项目」必选 select；PAT 表格增「项目」列。

**假数据一致性**：`mock/fixtures.json` 恰含 3 项目（1 builtin + 1 active + 1 disabled）与 2 条 PAT 样例
（scope 各一，无 repo_kind），四页面引用的项目/PAT 标识与 fixtures 一致。

**mock 三件套草案（随 operator freeze 钉扎；一案一行，各案独立锚点不复用）**：

- card（t17-mock-pages-card）：
  AC-M1 入口与导航（must）：/projects 可达、顶栏「项目」入口、四页面导航链接集合一致；
  AC-M2 信息架构（must）：四页面区块与上表逐区块对应（注册卡字段、项目表格列、详情区块、切换器结构、
  PAT 表单控件）；
  AC-M3 操作顺序与完成去向（must）：注册→列表新增→切换→顶栏变化→配置→停用→状态变化，
  每步落点正确且可回退；
  AC-M4 空/失败/无权限三态逐页在场（must）；
  AC-M5 fixtures 假数据一致性（must）：3 项目 + 2 PAT 样例、disabled 标注、四页面引用一致；
  AC-M6【人工】owner 走查签署（must）：按上表四页面判据逐条确认，留 manual-results。
- contract（t17-mock-pages-contract）——五案，一案一行映射，锚点互不替代：
  case-mock-nav：导航结构探针（四 HTML 顶栏 nav 链接集合一致且含 projects 入口、面包屑在场）；
  case-mock-ia：信息架构探针（注册卡控件名集合={name,state_repo,code_repo,state_credential,code_credential}、项目表格七列、
  详情四区块、切换器 details/summary 结构、PAT 表单五控件=label/scope/expires_in/所属项目/提交）；
  case-mock-flow：操作顺序锚点（页面内操作提示文案顺序：注册→切换→配置→停用；完成去向链接在场）；
  case-mock-states：三态锚点（「尚未注册任何项目」空态、「缺少代码仓」失败态、未登录跳转无权限态标注）；
  case-mock-data：fixtures.json 结构探针（恰 3 项目 2 PAT、builtin/active/disabled 标注齐全）。
  五案 fixtures 各含被探针 mock 文件 + fixtures.json；environment.allowed_env 同主契约。
- mapping（一案一行）：AC-M1→case-mock-nav；AC-M2→case-mock-ia；AC-M3→case-mock-flow；
  AC-M4→case-mock-states；AC-M5→case-mock-data；AC-M6→manual（case_ids 空）。

**mock 走查通过标准（operator 回填 AC-16 时核对）**：owner 按四页面判据逐条确认 + 三态在场 +
无 JS 退化可用（全交互为链接/表单）+ 中文排版与 CSS tokens 一致 + fixtures 与页面引用一致；
签署落 mock task --manual-results。

## 6. 验收字面环境（verify_notes 摘要，以卡面为准）

- 被测服务在线（SIGNET_BASE_URL=8124 段自引用，机器用例由服务端执行、取服务端进程环境）；
- SIGNET_STATE_REPO=可弃置状态仓克隆（origin 挂 bare 汇仓；编排真实写入：注册项目/建任务/事件/凭据）；
- 服务进程环境自带 SIGNET_PLATFORM_REPO（平台仓工作副本根，C:/ 形态；冻结用例经 allowed_env 注入定位被测代码）；
- 默认端口 8000 必须空闲；编排账号 t17-orch（t17* 前缀，口令随用例夹具，验收人事先用 aidev-admin.py 建立、close 后 disable）；
- **基线事实：T16（api-remote-ready）已 ship（平台仓 0b84db74），其冻结用例在其收官验收全绿**——T17 构建于 T16 最终远程就绪接口之上，回归案锚 T16 钉名错误码；全量 T0–T16 冻结用例回归执行安排见卡面 AC-15 第③层（含 evidence/frozen-regression-t0t16.json 落证要求）；
- 用例自建 file:// bare 汇仓作项目状态仓/代码仓远端（临时目录，用完即弃）；全程不碰开发主状态仓、不碰平台仓代码。

## 7. T16 基线（已 ship 复核结论）

T16（api-remote-ready）已完成 ship：平台仓提交 `0b84db74141ceaca50a8e7187515eef2573a5170`，
工作副本干净，T17 以该最终远程就绪接口为基线（不再是并行在飞任务）。

按 ship 版本逐项复核本任务相关面（结论：§3 KEEP 条款全部成立，无需改钉）：

- repo 解析：resolve_repo 已按 T16 钉名落地——路径形态 → 400 repo.invalid_identifier、未知逻辑 id →
  404 repo.not_found、省略 → 绑定存储。T17 的泛化（省略→会话活动项目优先；逻辑 id 扩为注册表
  任意项目）在 §2 解析次序中向后兼容。
- 冻结链路：freeze/refreeze/veto-propose 内容上传 + card/contract/mapping 随件摘要 +
  asset_manifest 对象清单（c3.content_hash_mismatch/c3.invalid_fixture）已落地；
  in-proc freeze_task 签名保持（门族回归案直调兼容，已复验）。
- 投影拉取：GET /api/tasks/{id}/package 内容读面 + CLI 拉取落地已落地（KEEP 条款成立）。
- sync：内容上传形态（proposals 必填、证据随件）已落地；T17 为其补 repo 项目路由与跨项目 403。
- agent 链路：sigt 任务包/直回流 submit/资产下载/本地验签全部保持（EP/用例锚点不变）。
- 读写面 repo 参数面（复核后需 T17 显式接管的端点，已列入 §3【MOD】行）：GET /api/tasks、
  GET /api/tasks/{task_id} 现无 repo 查询参数（T17 增 repo 路由）；GET /api/requirements 列表/详情
  现无 repo 参数（T17 增）；POST /api/requirements 系列 body 无 repo 字段（T17 增 body.repo，
  与 InitTaskBody.repo 同形态）；POST /api/pats 现无 project_id（T17 增，EP-08 已钉；scope 保持
  现有操作数组，无 repo_kind——Git 凭据走 AC-19 服务端凭据面，不进 API PAT）。
- 门族与守卫：c1–c7、c7.spec_tampered、公开面（/api/norms、health）按 T16 冻结件保持
  （case-gates-regression / case-regression-remote 锚点已按 ship 代码复验）。

T17 实现会话注意：平台仓基线 commit 之后如再有提交，以本任务 ship 时的平台仓 HEAD 为准
（常规 verify 指纹纪律，非本任务特设）。

## 8. 范围外与已知边界（本期不做）

- 不做 agent 代码分支、commit 提交、精确 commit 验收、项目级 ship（REQ-5～REQ-7，后续独立任务）；
  code 仓服务端凭据本期仅配置并供平台服务端使用，不做 agent 分发（agent 凭据分发随代码闭环任务落地）。
- 不支持一个项目绑定多个代码仓；不做物理删除、自动排期、复杂工作流编排、远端仓自动创建。
- 不改 T16 冻结范围与其实现文件；不改既有页面 7 页以外旅程（除顶栏切换器与导航增项）。
- 存量冻结件（T0–T16）路径形态改造不在本任务（本任务自身冻结件全部按目标形态编写，见 AC-15 自指案）。
