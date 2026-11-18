---
{
  "created_at": "2026-11-17T10:01:34.385Z",
  "lease": {
    "claimed_at": "2026-11-18T02:22:13.441Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-19T02:22:13.441Z",
    "proposal_id": "proposal-30ee8d36-f7a2-43db-95d5-eb767ccb205b"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "multi-project-support",
  "spec_id": "spec-b5510eb1-ec2e-45e8-a63d-321ba93c1806",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "dd7eda5b79a23e148c2cda99a7bc51da2e99a9af171ad1c436bb259e1aacbd18",
      "version": "1"
    },
    "contract": {
      "sha256": "24265a141ac33f138edb7cf7955309fef720decf74091dbfd11e3451cec7cf49",
      "version": "1"
    },
    "mapping": {
      "sha256": "7d156dfafd2be018740a022382afc99a3bf92aa8033790d6b1fa1773266ee1cb",
      "version": "1"
    },
    "spec_id": "spec-b5510eb1-ec2e-45e8-a63d-321ba93c1806"
  },
  "state": "In Progress",
  "task_id": "task-a9bbcba7-eef1-42fe-bea1-f91694d0a5e9",
  "title": "T17-MOCK 多 project 页面原型：注册、详情、切换器与 PAT 设置",
  "updated_at": "2026-11-18T02:22:13.441Z",
  "void_reason": null
}
---
# T17-MOCK 多 project 页面原型：注册、详情、切换器与 PAT 设置（任务说明·起草草案）

> 本文档经 contract.environment.dependency_files 声明为 task-draft.md 资产，freeze 时按 REQ-1
> 吞并机制并入权威 task.md 正文（替换「待补充」占位）。
> 需求：multi-project-support（confirmed，REQ-1～REQ-4；REQ-5～REQ-8 属后续任务）。
> 本任务为 T17 的 mock task 前置（条件式 mock task 前置门）：只验设计放行，不替代 T17
> 真实实现的行为用例与最终人工走查。

## 1. 定位与目标形态

T17（multi-project-support）引入多 project：项目注册（显式绑定状态仓＋代码仓）、项目级
凭据（PAT 挂 project_id＋repo_kind）、顶栏项目切换器与导航增项。按三件套编写规范
「UI/用户旅程任务的条件式 mock task 前置」，真实实现任务起草/签发前先立本 mock task：
以低成本静态 HTML＋假数据固化四页面信息架构、操作顺序、三态与假数据一致性，由 owner
走查签署后关闭，再回填 T17 主任务卡 AC-16（MOCK_TASK_ID / MOCK_TASK_COMMIT）。

本任务 interface_class=false：不声明真实 API interfaces，三件套 interfaces 段显式 null。

**mock 只用于设计放行**：不接服务、不调用真实 API、不使用 JavaScript；不实现真实项目注册、
切换、凭据或状态仓行为；所有交互退化为链接与纯表单提交（无 JS v1 口径，页面呈现规范）。

## 2. 交付物

静态 mock 设计资产（contract/mock/，纯静态 HTML＋JSON，内联 CSS tokens）：

- `mock/projects.html`——/projects：顶栏（含切换器占位）/面包屑/页标题/注册卡
  （name、state_repo、code_repo 三字段＋提交按钮）/项目表格（名称|项目标识|状态|状态仓|
  代码仓|所有者|创建时间|操作位[切换][配置][停用]）。
- `mock/project-detail.html`——/projects/{project_id}：元信息卡/配置表单（同名字段）/
  凭据区（PAT 样例 2 条，含 project_id/repo_kind 列）/停用|启用按钮位/最近事件 5 条。
- `mock/topbar-switcher.html`——顶栏切换器：当前项目标识＋展开切换列表
  （details/summary，无 JS）＋每项目「切换」纯按钮表单（POST /projects/{id}/switch，
  零命名字段）；含全局页面在项目上下文下的变化判据（概况/任务/需求页顶栏显示当前项目
  标识 mono 短码、空态说明）。
- `mock/settings-pat.html`——/settings 增量：PAT 表单与 T17 主契约 FORM-02
  逐字段一致（label text 必选 / scope 三个现有权限 checkbox：requirement:create、
  requirement:update、requirement:submit，非必选 / expires_in select 非必选、档位
  恰为 24h、7d、30d / project select 必选、选项＝注册表项目、字段名 project 不用
  project_id / repo_kind select 必选、选项恰为 state|code——实际控件，不得以说明
  文字代替；不得使用 read/read_write 权限模型与 90d/180d/never 档位）；
  PAT 表格保留「项目」「仓库类型」列，权限列与 fixtures 同步（scope 数组）。
- `mock/fixtures.json`——假数据：恰含 3 项目（signet 内置＋alpha active＋beta disabled）
  与 2 条 PAT 样例（state/code 各一，挂 alpha）；四页面引用的项目/PAT 标识与 fixtures 一致。

机测用例五个（contract/case-mock-*.py，静态资产结构探针）：见 contract.json cases。
三件套：acceptance-card.json / contract.json / mapping.json。

## 3. 四页面 × 假数据 × 走查判据（AC-M6 人工走查口径）

1. **/projects**：信息架构＝顶栏/面包屑/页标题/注册卡/项目表格逐区块在场；四步
   操作顺序（注册 → 切换 → 配置 → 停用）逐步完成去向在场——注册 → 回到
   <a href="/projects">项目列表</a> 且表格新增一行；切换 → POST
   /projects/{project_id}/switch 后 303 回本页且顶栏标识变化；配置 → 打开
   <a href="/projects/alpha">项目详情</a> 保存后元信息更新；停用 → 回到
   <a href="/projects">项目列表</a> 状态列变为「已停用」（全部读写 409
   project.disabled）；空态变体＝实际空表格＋「尚未注册任何项目」；失败态＝
   注册卡上方红字示例「缺少代码仓：必须提供代码仓远端地址」；无权限态变体＝
   实际无注册卡、表格无「操作」列的只读视图。
2. **/projects/{project_id}**：元信息卡/配置表单/凭据区（2 条 PAT，所属项目与
   仓库类型列）/停用|启用/最近事件 5 条逐区块在场；四步操作顺序与逐步完成去向
   同页在场（注册→/projects 新增行；切换→303 回本详情页顶栏标识变化；
   配置→回到本页元信息已更新；停用→返回 /projects 状态列变「已停用」）；
   空态变体＝实际空凭据表＋「该项目暂无凭据」；失败态保留 409
   project.disabled / project.builtin_protected 示例；无权限态变体＝实际隐藏
   配置表单与停用按钮、仅留元信息与凭据列表。
3. **顶栏切换器**：当前项目标识＋details/summary 展开列表＋每项目「切换」按钮；
   完成去向＝切换后 303 回来源页且顶栏标识变化（走查口述确认）；空态变体＝
   实际空切换列表＋「尚未注册任何项目」；失败态保留停用项目切换 409
   project.disabled 实际列表项；无权限态变体＝实际无切换器（仅留全局导航与
   用户菜单）；全局页面变化判据并入本页走查。
4. **/settings 增量**：PAT 表单五控件与 FORM-02 逐字段一致（label/scope/
   expires_in/project/repo_kind＋提交，控件类型与必选性按 FORM-02；scope＝三个
   现有权限 checkbox requirement:create / requirement:update /
   requirement:submit，expires_in 档位恰为 24h / 7d / 30d；repo_kind
   选项恰为 state|code；禁用 read/read_write 与 90d/180d/never）；PAT 表格
   「项目」「仓库类型」列在场，权限列与 fixtures 的 scope 数组同步；局部 PAT 签发
   旅程额外保留（签发 → 回到设置页表格新增一行）；空态变体＝实际空令牌表＋
   「暂无个人访问令牌」；失败态保留 400 缺所属项目 / 409 project.disabled 示例；
   无权限态变体＝实际隐藏签发表单、仅留令牌表。

**走查通过标准**：owner 按四页面判据逐条确认＋空/失败/无权限三态实际变体在场
（不得以说明段落代替）＋无 JS 退化可用（全交互为链接/表单）＋中文排版与
CSS tokens 一致＋fixtures 与页面引用一致；签署落 mock task --manual-results
（manual-review-ac-m6.md + manual-results.json，含 sha256）。

## 4. 机测用例规划（五案，一案一行，锚点互不替代）

| case_id | 覆盖 AC | 探针要点 | 预估 |
|---|---|---|---|
| case-mock-nav | AC-M1 | 四 HTML 顶栏 nav 链接集合一致且恰含 /projects（项目入口）、面包屑在场、CSS tokens 落地、全站零 <script> | <10s |
| case-mock-ia | AC-M2 | 注册卡控件名集合={name,state_repo,code_repo}、项目表格七列＋操作列、详情四区块＋停启用按钮位、切换器 details/summary、PAT 表单与 FORM-02 逐字段一致（label text 必选/scope 三个现有权限 checkbox 精确断言 requirement:create、requirement:update、requirement:submit 且非必选/expires_in select 非必选且档位恰为 24h、7d、30d/project select 必选且选项=注册表项目/repo_kind select 必选且选项恰为 state\|code，禁 read/read_write 与 90d/180d/never）＋PAT 表格项目、仓库类型列 | <10s |
| case-mock-flow | AC-M3 | 四页操作提示文案顺序 注册→切换→配置→停用；完成去向逐步断言各步文案及对应链接或 form action（注册→/projects 新增行、切换→switch 动作＋来源页链接、配置→/projects/{project_id} 元信息、停用→/projects「已停用」＋409；settings 额外签发→/settings 新增行），不得以「存在任意链接」判绿 | <10s |
| case-mock-states | AC-M4 | 三态实际变体结构断言：/projects 空 tbody＋「尚未注册任何项目」、无权限变体无注册卡无操作列、失败示例位于注册表单上方；详情无权限变体无 configure/disable action；settings 无权限变体无 /api/pats、空态空令牌表；切换器空列表、停用切换 409 列表项、无权限变体无 details/summary；四页不得残留 data-state 说明段落 | <10s |
| case-mock-data | AC-M5 | fixtures.json 恰 3 项目 2 PAT、builtin/active/disabled 标注齐全、repo_kind state/code 各一、scope 为非空数组且元素恰属于 requirement:create/update/submit（禁 read/read_write）、页面权限列与 fixtures 同步、四页引用标识与 fixtures 一致、防回归（read/read_write、90d、180d、never 不得入 mock） | <10s |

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
- 不修改 T17 主任务卡的 MOCK_TASK_ID/MOCK_TASK_COMMIT 占位（operator 后续回填）。
- 不做真实项目注册/切换/凭据/状态仓行为；不做删除动词、不做远端仓自动创建。
- mock 不替代 T17 真实实现的行为用例；T17 真实任务须待本 mock task 关闭（Done）后
  起草、签发，且其卡必须引用本 mock task ID 与验收通过版本/commit。
