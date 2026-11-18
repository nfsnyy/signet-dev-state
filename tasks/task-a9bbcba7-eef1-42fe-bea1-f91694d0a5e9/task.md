---
{
  "created_at": "2026-11-17T10:01:34.385Z",
  "lease": {
    "claimed_at": "2026-11-18T04:51:54.846Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-19T04:51:54.846Z",
    "proposal_id": null
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "multi-project-support",
  "spec_id": "spec-b5510eb1-ec2e-45e8-a63d-321ba93c1806",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "359aa92f651e9b24eea03d476e03ad82f2fb471d0b1cf48da7ba6d324944428d",
      "version": "2"
    },
    "contract": {
      "sha256": "9ca7af51f3409bd7be1e514adb3ac3262a745539f5259627ba655d8729aba354",
      "version": "2"
    },
    "mapping": {
      "sha256": "7d156dfafd2be018740a022382afc99a3bf92aa8033790d6b1fa1773266ee1cb",
      "version": "2"
    },
    "spec_id": "spec-b5510eb1-ec2e-45e8-a63d-321ba93c1806"
  },
  "state": "In Progress",
  "task_id": "task-a9bbcba7-eef1-42fe-bea1-f91694d0a5e9",
  "title": "T17-MOCK 多 project 页面原型：注册、详情、切换器与 PAT 设置",
  "updated_at": "2026-11-18T04:51:54.848Z",
  "void_reason": null
}
---
# T17-MOCK 多 project 页面原型 v2+：注册、详情、切换器与凭据模型修订（任务说明·起草草案）

> 本文档经 contract.environment.dependency_files 声明为 task-draft.md 资产，freeze 时按 REQ-1
> 吞并机制并入权威 task.md 正文（替换「待补充」占位）。
> 需求：multi-project-support（confirmed，REQ-1～REQ-4；REQ-5～REQ-8 属后续任务）。
> 本任务为 T17 的 mock task 前置（条件式 mock task 前置门）：只验设计放行，不替代 T17
> 真实实现的行为用例与最终人工走查。
> v2：owner 协同返场凭据模型修订。v2+ 小返场：删除虚构项目角色与角色化页面、
> Git 凭据类型统一为 Git 托管平台 PAT。v1 冻结记录保留作审计。

## 1. 定位与目标形态

T17（multi-project-support）引入多 project：项目注册（显式绑定状态仓＋代码仓）、项目级
凭据、顶栏项目切换器与导航增项。按三件套编写规范「UI/用户旅程任务的条件式 mock task
前置」，真实实现任务起草/签发前先立本 mock task：
以低成本静态 HTML＋假数据固化四页面信息架构、操作顺序、三态与假数据一致性，由 owner
走查签署后关闭，再回填 T17 主任务卡 AC-16（MOCK_TASK_ID / MOCK_TASK_COMMIT）。

本任务 interface_class=false：不声明真实 API interfaces，三件套 interfaces 段显式 null。

**mock 只用于设计放行**：不接服务、不调用真实 API、不使用 JavaScript；不实现真实项目注册、
切换、凭据或状态仓行为；所有交互退化为链接与纯表单提交（无 JS v1 口径，页面呈现规范）。

## 2. 交付物

静态 mock 设计资产（contract/mock/，纯静态 HTML＋JSON，内联 CSS tokens）：

- `mock/projects.html`——/projects：顶栏（含切换器占位）/面包屑/页标题/注册卡
  （name、state_repo、code_repo 三字段＋state_credential、code_credential 两个
  只写 Git 凭据控件，私有状态仓首次注册凭据在注册流程内填写＋提交按钮）/项目表格
  （名称|项目标识|状态|状态仓|代码仓|所有者|创建时间|操作位[切换][配置][停用]）。
- `mock/project-detail.html`——/projects/{project_id}：元信息卡（仓库地址只读展示，
  不可改绑）/配置表单（仅 name 控件）/Git 凭据区（是否已配置、凭据类型元数据列
  ——统一为 Git 托管平台 PAT，与单一 password 输入一致；＋两个只写更新表单；明确
  删除平台侧配置不等于吊销 Git 托管平台 PAT；agent 任务分支凭据仅作后续流程说明）/
  平台 PAT 凭据区（样例 2 条，含所属项目列、无仓库类型列）/停用|启用按钮位/最近事件 5 条。
- `mock/topbar-switcher.html`——顶栏切换器：当前项目标识＋展开切换列表
  （details/summary，无 JS）＋每项目「切换」纯按钮表单（POST /projects/{id}/switch，
  零命名字段）；含全局页面在项目上下文下的变化判据。
- `mock/settings-pat.html`——/settings 增量：平台 API PAT 表单四控件——label(text
  必选)、scope 三个现有权限 checkbox（requirement:create、requirement:update、
  requirement:submit，非必选）、expires_in select（非必选，档位恰为 24h、7d、30d）、
  project select（必选，选项＝注册表项目，字段名 project 不用 project_id）＋提交；
  **v2 移除 repo_kind 控件**：平台 PAT 只用于调用项目 API，不授予 Git 仓权限；
  PAT 表格保留「项目」列、无「仓库类型」列，权限列与 fixtures 同步（scope 数组）。
- `mock/fixtures.json`——假数据：恰含 3 项目（project_id 为真实 project- 前缀形态：
  signet 内置＋alpha active＋beta disabled，名称另列）与 2 条平台 PAT 样例（无
  repo_kind，挂 alpha，scope 为现有权限数组）＋2 条 Git 凭据元数据（state/code
  各一，credential_type 统一为「Git 托管平台 PAT」，只存 configured 与
  credential_type）；四页面引用的项目/PAT 标识与 fixtures 一致。

机测用例五个（contract/case-mock-*.py，静态资产结构探针）：见 contract.json cases。
三件套：acceptance-card.json / contract.json / mapping.json。

## 3. 四页面 × 假数据 × 走查判据（AC-M6 人工走查口径）

1. **/projects**：信息架构＝顶栏/面包屑/页标题/注册卡（含两个只写 Git 凭据控件）
   /项目表格逐区块在场；四步操作顺序（注册 → 切换 → 配置 → 停用）逐步完成去向在场
   ——注册 → 回到 <a href="/projects">项目列表</a> 且表格新增一行；切换 → POST
   /projects/{project_id}/switch 后 303 回本页且顶栏标识变化；配置 → 打开
   <a href="/projects/{project_id}">项目详情</a> 保存后元信息更新；停用 → 回到
   <a href="/projects">项目列表</a> 状态列变为「已停用」（全部读写 409
   project.disabled）；空态变体＝实际空表格＋「尚未注册任何项目」；失败态＝
   注册卡上方红字示例「缺少代码仓：必须提供代码仓远端地址」；无权限态变体（v2+）＝
   未登录 302 跳 /login 实际顶栏渲染＋PAT 缺 scope → 403 authz.pat_scope_denied、
   跨项目 PAT → 403 authz.project_denied 真实拒绝示例；不展示按角色隐藏控件或
   只读列表的页面。
2. **/projects/{project_id}**：元信息卡（仓库地址只读，注册后不可改绑）/配置表单
   （仅 name）/Git 凭据区（元数据列表＋只写更新表单，凭据类型统一 Git 托管平台 PAT；
   删除平台侧配置≠吊销 Git 托管平台 PAT；agent 分支凭据仅后续流程说明）/平台 PAT
   凭据区（2 条，无仓库类型列）/停用|启用/最近事件 5 条逐区块在场；四步操作顺序与
   逐步完成去向同页在场；空态变体＝实际空凭据表＋「该项目暂无凭据」＋Git 凭据未
   配置元数据行；失败态保留 409 project.disabled / project.builtin_protected 示例；
   无权限态变体（v2+）＝实际隐藏配置表单、Git 凭据更新表单与停用/启用按钮、未登录
   302 渲染＋authz.pat_scope_denied / authz.project_denied 示例在场，无 meta-grid
   只读视图。
3. **顶栏切换器**：当前项目标识＋details/summary 展开列表＋每项目「切换」按钮；
   完成去向＝切换后 303 回来源页且顶栏标识变化（走查口述确认）；空态变体＝实际
   空切换列表＋「尚未注册任何项目」；失败态保留停用项目切换 409 project.disabled
   实际列表项；无权限态变体（v2+）＝未登录 302 跳 /login 实际顶栏渲染＋authz 拒绝
   示例在场，顶栏无切换器（仅留全局导航与登录入口）；全局页面变化判据并入本页走查。
4. **/settings 增量**：平台 API PAT 表单四控件（label/scope/expires_in/project
   ＋提交；scope＝三个现有权限 checkbox requirement:create / requirement:update /
   requirement:submit，expires_in 档位恰为 24h / 7d / 30d；project 必选、选项＝
   注册表项目；repo_kind 已移除，页面文案明确平台 PAT 只用于调用项目 API、不授予
   Git 仓权限；先校验项目边界、再校验 scope：跨项目 → 403 authz.project_denied、
   缺 scope → 403 authz.pat_scope_denied）；PAT 表格「项目」列在场、无「仓库类型」列，
   权限列与 fixtures 的 scope 数组同步；局部 PAT 签发旅程额外保留（签发 → 回到设置页
   表格新增一行）；空态变体＝实际空令牌表＋「暂无个人访问令牌」；失败态保留 400 缺
   所属项目 / 409 project.disabled 示例；无权限态变体（v2+）＝实际无签发表单、未登录
   302 渲染＋authz 拒绝示例在场，无角色化只读令牌表。

**走查通过标准**：owner 按四页面判据逐条确认＋空/失败/无权限三态实际变体在场
（不得以说明段落代替）＋无 JS 退化可用（全交互为链接/表单）＋中文排版与
CSS tokens 一致＋fixtures 与页面引用一致＋凭据模型文案与实际控件一致；签署落
mock task --manual-results（manual-review-ac-m6.md + manual-results.json，含
sha256）。

## 4. 机测用例规划（五案，一案一行，锚点互不替代）

| case_id | 覆盖 AC | 探针要点 | 预估 |
|---|---|---|---|
| case-mock-nav | AC-M1 | 四 HTML 顶栏 nav 链接集合一致且恰含 /projects（项目入口）、面包屑在场、CSS tokens 落地、全站零 <script> | <10s |
| case-mock-ia | AC-M2 | 注册卡控件名集合={name,state_repo,code_repo,state_credential,code_credential}（凭据为 password 只写控件）、项目表格七列＋操作列、详情区块（元信息只读/配置仅 name/Git 凭据区凭据类型统一 Git 托管平台 PAT/平台 PAT 区无仓库类型列/最近事件）、切换器 details/summary、PAT 表单四控件（label 必选/scope 三现有权限 checkbox 精确断言/expires_in 24h、7d、30d/project 必选且选项=注册表项目，禁 repo_kind 与 read/read_write、90d/180d/never）＋PAT 表格项目列 | <10s |
| case-mock-flow | AC-M3 | 四页操作提示文案顺序 注册→切换→配置→停用；完成去向逐步断言各步文案及对应链接或 form action（注册→/projects 新增行、切换→switch 动作＋来源页链接、配置→/projects/{project_id} 元信息（project- 真实形态）、停用→/projects「已停用」＋409；settings 额外签发→/settings 新增行），不得以「存在任意链接」判绿 | <10s |
| case-mock-states | AC-M4 | 三态实际变体结构断言：/projects 空 tbody＋「尚未注册任何项目」、失败红字位于注册表单上方、无权限变体未登录 302//login 顶栏渲染＋authz.pat_scope_denied/authz.project_denied 示例且无注册卡无操作列无 <table>；详情空态空凭据表、失败 409/内置保护、无权限变体无 configure/disable/credentials action＋无 meta-grid＋302/authz 示例；settings 无权限变体无 /api/pats、空态空令牌表、无权限变体无 <table>＋302/authz 示例；切换器空列表、停用切换 409 列表项、无权限变体无 details/summary＋302/authz 示例；四页不得残留 data-state 说明段落；防回归：不得含「无项目写权限/无凭据管理权限/无项目读权限」角色表述或 permission.denied | <10s |
| case-mock-data | AC-M5 | fixtures.json 恰 3 项目 2 PAT＋2 Git 凭据元数据、project_id 为 project- 真实形态、builtin/active/disabled 标注齐全、PAT 无 repo_kind 键且 scope 为非空数组且元素恰属于 requirement:create/update/submit（禁 read/read_write）、Git 凭据 credential_type 统一钉名「Git 托管平台 PAT」（禁用户名密码模型）、Git 凭据只存元数据、页面权限列与 fixtures 同步、四页引用标识与 fixtures 一致、防回归（read/read_write、90d、180d、never、「代码仓只读」「状态仓读写」「用户名」不得入 mock，无 repo_kind 控件，PAT 区无「仓库类型」列） | <10s |

45s 纪律：单案预估均 <10s（净室 SIGNET_CASE_TIMEOUT 缺省 60s 内）。

## 5. 验收字面环境

- 本任务机器用例为**静态资产结构探针**：由服务端净室在临时目录执行（CWD＝冻结资产落地
  临时目录，mock/ 与用例 .py 经 copy_frozen_assets 按相对路径就位），用例子进程仅见
  allowed_env 白名单内 OS 变量；**无需被测服务在线、无需状态仓写入、零编排副作用**。
- contract_type=baseline：freeze 时执行全部用例并落 baseline-evidence，任一红即 c5.case_failed
  拒冻——冻结的即是完成定义。
- 资产随 freeze 上传钉扎（asset_manifest 对象清单逐项 sha256 核对），mock HTML/fixtures
  作为设计判定依据列入 contract.assets，不引用不存在的文件。
- AC-M6 为人工条款：owner 走查四页面判据并签署，验证人 --manual-results 落证据。

## 6. 范围纪律与边界

- 不修改平台代码、不修改 T17 工作区、不 freeze、不 commit、不 push；本任务冻结件全部
  为静态 mock 设计资产。
- 不修改 specs/ 中已冻结的 v1 记录（保留作审计）；不修改 T17 主任务卡的
  MOCK_TASK_ID/MOCK_TASK_COMMIT 占位（operator 后续回填）。
- 不做真实项目注册/切换/凭据/状态仓行为；不做删除动词、不做远端仓自动创建、不做
  仓库改绑；不做项目成员/角色管理入口；不展示按角色隐藏控件或只读列表的页面。
- 未授权行为的唯一口径：未登录 302 跳 /login；持平台 PAT 但缺 scope → 403
  authz.pat_scope_denied；跨项目 PAT → 403 authz.project_denied；不得出现
  permission.denied。
- Git 凭据统一使用 Git 托管平台 PAT（单一 password/PAT 输入），不引入用户名密码模型。
- agent 任务分支凭据（REQ-5～REQ-8 代码闭环）只作后续流程说明，不在本 mock 表现为
  已交付功能或交互。
- mock 不替代 T17 真实实现的行为用例；T17 真实任务须待本 mock task 关闭（Done）后
  起草、签发，且其卡必须引用本 mock task ID 与验收通过版本/commit。
