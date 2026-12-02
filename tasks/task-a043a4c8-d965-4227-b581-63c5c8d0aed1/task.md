---
{
  "code_class": true,
  "created_at": "2026-12-01T09:42:20.095Z",
  "lease": {
    "claimed_at": "2026-12-02T02:46:44.732Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-03T02:46:44.732Z",
    "proposal_id": "proposal-9ec7dc11-3922-4072-8486-acd494d7a28a"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-6004954a-c881-4523-8e2f-30f3343e9b86",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "1b1097c789f1f6d3d5284ebc302aa024b6e7822adde3fcde240d58aecb78d0d2",
      "version": "1"
    },
    "contract": {
      "sha256": "02745bde9c19d90125945c5c43dfabc317e050043a326c16080692904784140a",
      "version": "1"
    },
    "mapping": {
      "sha256": "87bb069adbcb5336b6e3b42636e269b3258fac9119969630a1bc718e7c2c8d0b",
      "version": "1"
    },
    "spec_id": "spec-6004954a-c881-4523-8e2f-30f3343e9b86"
  },
  "state": "In Progress",
  "task_id": "task-a043a4c8-d965-4227-b581-63c5c8d0aed1",
  "title": "T33 platform-tiny-batch：新用户零障碍启动——#80 注册表路由解耦 + #78 sync duplicate 守卫 + #79 .gitattributes（首轮体验修复）",
  "updated_at": "2026-12-02T02:46:44.732Z",
  "void_reason": null
}
---
# T33 platform-tiny-batch（#80 注册表路由解耦 + #78 sync duplicate 守卫 + #79 .gitattributes）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #80/#78/#79 三件（平台小修批，新用户零障碍启动首轮体验修复；派活卡钉名三案头）。
> 本案为**平台行为变更类任务**（context.py 解析语义改写 + sync.py 守卫收窄 + 仓根新文件 + 文档/skill 文本面）——每件均给行为锚（非纯文本锚），语义变更类硬闸失效面盘点见 §7。

## 1. 背景与债务口径（逐条 §15 原文锚）

- **#80（头号，owner 被卡第一步的实害）**：`aidev/web/context.py` resolve_repo（51-104 行）注册表克隆路由整段在 `if configured_repo:` 分支内——未绑 --repo 的服务退化为旧单机语义（省略 repo → git.not_repository；显式 repo 当文件系统路径直用），纯多项目宿主被迫指定一个无天然默认资格的仓当"默认项目"才能激活注册表。owner 裁定口径：平台用户根本不关心 signet 自身项目，默认项不该是启动前置。owner 原话锚（验收卡旅程判据）：「新用户从 GitHub 下载平台代码按 README 启动，突然让填根本不知道的 signet-dev-state 地址」「平台给很多 project 用，启动为什么要指定一个状态仓」「为什么展示 signet 自身项目，用户根本不关心」。偿还方向：省略 repo 先查会话活动项目（注册表克隆）→ 无活动项目报引导性错误；注册表路由与绑定解耦；--repo 降级为可选便利项（老部署兼容）。
- **#78（sync duplicate 守卫把历史拒绝事件视为已处理）**：`_synchronize_core` 的 processed 集合=**任何**携带 proposal_id 的既有事件——T32 实现轮 .gitattributes 提案（c025873e）在修门（#74 形态 A'）前的拒绝事件（04:49 proposal.rejected）使其在 A' 生效后永远 duplicate，修门后旧拒绝提案不可补收（实证两次 sync 均 duplicate、零新事件）。偿还方向：duplicate 判定收窄为「已受理事件」（enhancement.recorded/submit 类）或拒绝事件不占用 processed；过渡期纪律=修门前被拒的提案照旧人工转登。
- **#79（平台仓补 .gitattributes 根治 EOL 漂移）**：平台仓依赖 core.autocrlf=true 而无 .gitattributes，以 LF 整文件写回的工具（apply_reference_edits.py 等）会把工作树整体转 LF、git diff 噪声满面（T32 会话 8 文件 CRLF 警告实证）。偿还=一行 .gitattributes（* text=auto eol=lf）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 7 条 AC（AC-01~AC-06 机测 + AC-07【人工】）；三件债务逐条入 AC 文本与行为锚。
- 7 机测案（case_t33_common.py 公共夹具 + 6 个案文件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t33_common.py`：平台仓定位（SIGNET_PLATFORM_REPO，禁硬编码）、私有 HOME（注册表 projects.json 与 clones/ 随案即弃）、绑定仓/裸仓/老部署仓夹具、项目注册与活动项目切换（页面路由 cookie 会话）、任务推进、CLI 动词集、§2.4 stage 纪律。
- 6 个案文件：见 §4 表。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线态（平台仓工作副本原样 HEAD 8bbb587）：目标红案红（P1/P3/P4 git.not_repository、D1/D3 duplicate、E1/E2 .gitattributes 缺席、失效面 15 锚缺席/在场）、守护案绿（case-guard-counts / case-quick-layer-green）——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree 应用 §6 参考修订形态（apply_reference_edits.py，16 对 old→new 唯一匹配断言 + 1 新建文件）录得，七案全绿，平台仓工作副本全程零改动（git status 仅既有未跟踪 zip，证据随附）。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载：#80 为既有端点的 repo 解析语义改写（错误信封不变，新增错误码 `repo.no_active_project` 走既有 `{"ok":false,"error":{"code",...}}` 面，非 schema 变更）；#78 为 sync 内部守卫收窄（enhancement.recorded/proposal.rejected 事件负载字段集零变化）；#79 为仓根新文件；文档/skill 为文本面。若裁决项-2 裁定新错误码须入 interfaces 声明面，按裁定 refreeze 补声明。

## 4. 机测规划（7 案 + task-draft.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（run1 基线 / run2 修后） |
|---|---|---|---|---|
| case-registry-routing-decoupled | AC-01 | 目标红/修后绿（含三守护） | P1 未绑定+无活动项目+省略 repo → 引导性错误 repo.no_active_project（消息含 /projects，不得再是 git.not_repository）〔基线红〕；P2 未绑定注册项目 200（旅程步，基线即绿）；P3 页面路由切换活动项目（cookie 会话）→ 省略 repo GET /api/tasks 200 走注册表克隆〔基线红〕；P4 省略 repo 建任务落 clones/<pid>/tasks/〔基线红〕；P5 显式 repo=<project_id> 未绑定宿主走注册表（加强：看板含 P4 任务）〔基线红由 P1/P3/P4 承载〕；P6 未绑定+显式路径形态老部署直用（守护）；P7 绑定宿主零回退（省略落绑定存储 200 / 路径形态 400 repo.invalid_identifier） | 红（P1/P3/P4，stage=assert）10.8s / 绿 46.1s，声明 timeout 120 |
| case-sync-rejected-resync | AC-02 | 目标红/修后绿（含两守护） | D1 债务全链：claim→登记 enhancement P（base=In Progress）→block→sync#1 拒收（invalid_state，拒绝事件携 proposal_id 落账）→窗口恢复→sync#2 同一 P 必须受理+enhancement.recorded 落账〔基线红=duplicate〕；D2 已受理提案重 sync→duplicate+零新事件（幂等守护）；D3 仍无效提案重 sync→仍拒收（非 duplicate 非受理，防过度受理守护）〔基线红=duplicate〕 | 红（D1/D3）36.8s（首跑 76.6s 抖动）/ 绿 40.4s，声明 timeout 180 |
| case-gitattributes-eol | AC-03 | 目标红/修后绿 | E1 平台仓根 .gitattributes 在场且含 `* text=auto eol=lf`〔基线红=缺席〕；E2 renormalize 干净断言——临时克隆（--no-hardlinks，源仓只读）→覆盖工作副本 .gitattributes 提交→`git add --renormalize .`→`git status --porcelain` 为空〔基线红=缺席无法执行，按断言失败呈报非 fixture〕 | 红（E1/E2）0.0s / 绿 18.2s，缺省 60s 口径内 |
| case-startup-docs-anchors | AC-04 | 目标红/修后绿 | 失效面文本锚：①README.md 服务启动节（/projects、活动项目、可选在场；**显式绑定**权威状态仓缺席）+CLI 入口节（活动项目在场；省略落服务端绑定仓缺席）；②README.en.md 对应两节（/projects、active project、optional；binds the authoritative state repo explicitly / omission falls to the server-bound repo 缺席）；③operator SKILL.md（未绑定、活动项目在场；SIGNET_STATE_REPO=<状态仓> 绑定启动命令保留守护）；④agent SKILL.md（活动项目在场）；⑤/guide 首跑指引（首次部署、注册项目并切换活动项目、repo.no_active_project 在场，匿名 200） | 红（15 锚）1.4s / 绿 1.2s，缺省 60s 口径内 |
| case-guard-counts | AC-05 | 现行即绿（must-not 守护） | ①双 CLI --help 动词集 operator 23/agent 12 逐名一致；②sigt-reissue 双 CLI 硬拒 --actor（exit 2）；③tests/test_skill.py=10、test_operator_skill.py=13 方法计数钉；④快速层 collect-only=34 | 绿 3.6s / 绿 4.1s，缺省 60s 口径内 |
| case-quick-layer-green | AC-06 | 现行即绿（回归守护） | 子进程 python -m tests.run quick（cwd=平台仓）整层绿，末行 ok:true+count=34——#80 未绑定语义改写后 tests/helpers.py start_service（未绑定服务+显式路径形态 repo 老部署单机语义依赖面）零回退 | 绿 42.6s / 绿 44.3s，整层执行类声明 timeout 600 |

时长口径（§2.2）：AC-03/04/05 缺省 60s 口径内；AC-01 声明 timeout_seconds=120（run2 实测 46.1s——注册表克隆×2+绑定宿主+老部署仓编排）；AC-02 声明 timeout_seconds=180（run1 首跑 76.6s/复跑 36.8s/run2 40.4s——多 sync 编排+绑定仓 git 操作，抖动面按上限声明）；AC-06 整层执行类（T24/T26 先例，单探针不可按案拆）声明 timeout_seconds=600。最终声明值以 freeze 前复测为准（裁决项-11）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；本案七案全部 in-proc/子进程——TestClient 起应用实例，不占用 8000、不需常驻活体服务，与 T27/T28/T30/T32 in-proc 口径同）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；本案七案均不读状态仓内容——sync 案夹具自建绑定仓 origin 挂 bare sink、编排真实写案级绑定仓）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path + 快速层/CLI 子进程 cwd + 静态锚读取面 + E2 克隆源），禁硬编码绝对路径；run2 指向临时 git worktree（应用 §6 参考修订），平台仓工作副本全程零改动（git status 证据随附）。
4. allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-01/02/03/04 目标红=现行行为/文本即债务本体（stage=assert 真红非 fixture 假绿；起草轮 run1 逐案留证 evidence/case-smoke-run1-*.log）；AC-05/AC-06 现行即绿守护案；run2 绿态同口径留证 evidence/case-smoke-run2-*.log。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
7. 分层归类（T26 口径）：AC-01~AC-05 为静态/轻集成/in-proc 面、AC-06 为快速层整层执行；回归口径=快速层全绿（AC-06 承载）+ 集成层影响面关联子集——影响面=aidev/web/{context,pages,server}.py + aidev/service/sync.py + README×2 + skills/ 两件 + tests/ 两件 + .gitattributes（新建），关联集成案=T17 族（repo 解析面，AC-01 P7 守护承载）/T32 族（sync 时序门面，AC-02 D2/D3 守护承载，实现轮按影响面复跑 T32 冻结案 case-enhancement-sync-window，本案不重复承载）；禁无差别"全量回归"。
8. **ship 形态（平台仓改动面 + main 禁直推新规）**：交付面=aidev/web/{context,pages,server}.py + aidev/service/sync.py + README.md + README.en.md + skills/aidev-operator/SKILL.md + skills/aidev-agent/SKILL.md + tests/{test_skill.py,test_operator_skill.py} + .gitattributes（新建），全部平台仓跟踪文件。**2026-12-01 owner 裁定（hints :202）：main 禁直推（ruleset active），平台仓一切改动走 feature/<名> 分支 → push → PR → 合并（含 builtin 任务带外落地）**——本案为新规后首个平台任务，verify 指纹口径与 close --ship 衔接按裁决项-8 裁定；实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）。平台仓代码变更后 8000 常驻实例须重启才生效（pages.py/server.py 为服务端渲染/入口面；context.py/sync.py 为服务逻辑面——AC-07 人工走查前置）。
9. 编排副作用声明：AC-01 夹具真实注册项目（案级私有 HOME 注册表+clones 随案即弃）、建 bare 仓×4 与老部署仓×1；AC-02 夹具真实建绑定仓/任务/事件（origin 挂 bare sink）；AC-03 临时克隆平台仓（--no-hardlinks，源仓只读）随案即弃；AC-06 子进程跑快速层（tests 自含夹具）；无跨案残留、不碰开发主状态仓与真实 HOME。
10. code_class：本案含平台仓代码面改动（context.py 解析语义 + sync.py 守卫 + pages.py 文案 + server.py help + tests 断言锚）——code_class=true，attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段，携则 verify.code_attestation_unexpected），freeze 后由 operator 簿记补旗标（裁决项-9）。
11. 基线 HEAD=8bbb587（T32 已落地）；8000 常驻实例若运行须为 8bbb587 后启动（本案 pages.py 改动后须重启方可在页面走查见到首跑指引——AC-07 人工走查前置）。
12. **c6 追溯闸前置（freeze 硬阻塞，裁决项-1）**：本案任务挂 iteration-3-platform（status=accepted、无判据条目节）——c6.traceability_mismatch 闸要求需求 confirmed 且每条 AC 的 reqs 锚点命中判据条目；现状 freeze 必被拒。freeze 前须 owner 完成需求修正案（确认 + 补判据条目）或改挂需求，见裁决项-1。
13. 计数钉（AC-05）：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数、快速层 34 案、双 CLI 动词集 operator 23/agent 12——沿用 T32 钉值（本案零增删动词/测试方法），起草轮实测，freeze 前复测钉入（裁决项-10）。
14. 裁决项（等 operator/owner，§8）：c6 需求修正案前置；#80 引导性错误码形态；显式 repo 解析语义与单机兼容矩阵；会话活动项目判定来源；#78 补收通道形态；#79 renormalize 影响面评估确认；README PR 叠加处置；ship 形态（main 禁直推新规）；code_class/attest；计数钉；timeout 声明值；人审账号面。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉行为锚，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含 16 对 old→new 唯一匹配断言 + 1 新建文件，run2 绿态即由其应用于临时 git worktree 录得（平台仓工作副本零改动）。

### 参考修订形态（逐文件）

**① aidev/web/context.py（#80 主修）**：resolve_repo 重写——省略 repo 先查会话活动项目（注册表克隆），无活动项目且未绑定 → 引导性错误 `repo.no_active_project`（400，消息含 /projects 注册或切换活动项目指引）；注册表路由（逻辑 id → builtin 判定 → get_project → disabled 409 → ensure_clone+fetch_integrate）提出 `if configured_repo:` 分支与绑定解耦；绑定宿主路径形态 400 repo.invalid_identifier 不动（T17）；未绑定宿主路径形态直用（老部署兼容）；未绑定宿主未知逻辑 id 404 repo.not_found。docstring 同步 #80 注记。

**② aidev/service/sync.py（#78 主修）**：processed 集合收窄——`proposal.rejected` 拒绝事件不占用 processed（duplicate 判定=已受理事件），被拒提案重 sync 按现态重估；已受理提案幂等不回退。

**③ .gitattributes（#79，新建）**：`* text=auto eol=lf` 一行。

**④ README.md（失效面①）**：启动代码块改零绑仓推荐形态 + 绑定可选形态；服务启动节 bullet 改写（启动不以绑仓为前置 + /projects 注册切换引导 + --repo 可选便利项老部署兼容）；CLI 入口节 --repo 口径补活动项目优先与未绑定宿主语义。

**⑤ README.en.md（失效面②）**：④的英文对应三面（code block / Service Startup bullet / CLI Entry Points 句）。

**⑥ skills/aidev-operator/SKILL.md（失效面③）**：§3 远程就绪 bullet 的「省略一律落服务端绑定存储」限定为绑定宿主口径；新增「未绑定宿主（#80/T33 起）」bullet（零绑仓启动 + 活动项目优先 + repo.no_active_project + 路径形态老部署直用）；8000 绑定启动命令保留（老部署守护）。

**⑦ skills/aidev-agent/SKILL.md（失效面⑤）**：§1.1 log/status --repo 口径补「省略=会话活动项目→服务端绑定存储；未绑定宿主无活动项目时报 repo.no_active_project」。

**⑧ aidev/web/pages.py（失效面④）**：/guide 第零步后插「首次部署：注册并切换活动项目」卡（/projects 链接 + repo.no_active_project 说明 + 老部署跳过）。

**⑨ aidev/web/server.py**：--repo help 文案与 #80 语义对齐（可选 + 活动项目优先 + 引导性错误）。

**⑩ tests/test_operator_skill.py + tests/test_skill.py（drift 锚，T26 先例并入既有方法）**：operator 侧增「未绑定/活动项目/SIGNET_STATE_REPO=<状态仓>」锚；agent 侧增「活动项目/repo.no_active_project」锚；两文件 test 方法计数不变（13/10，AC-05 钉）。

### 偏差节（旧断言/旧文本处置）

1. **未绑定宿主未知逻辑 id 错误码变化**：基线=逻辑 id 当路径直用后下游 ensure_repository 炸 git.not_repository；修后=注册表路由 404 repo.not_found——行为变更点，属 #80 偿还语义外延（注册表路由与绑定解耦的必然面），披露；绑定宿主 404 语义不动。
2. **P5 探针基线弱绿形态**：逻辑 id 被当文件系统路径读出不存在目录的空看板也回 200——仅断言 200 不足证路由，已加强为「看板含 P4 任务」；基线红由 P1/P3/P4 承载（P5 在基线因 P4 未建任务而保持 200 弱断言，不掩红）。
3. **guide 页 nav 含 /projects 链接**：「/projects」「首次」两 token 在基线已在场（导航面），判别力不足——锚改「首次部署/注册项目并切换活动项目/repo.no_active_project」三枚基线全缺席 token。
4. **run1 sync 案时长抖动**：首跑 76.6s vs 复跑 36.8s（绑定仓 git 操作负载面）——timeout 声明按 180 上限覆盖，不拆案（D1/D2/D3 共享夹具编排，拆案只分摊探针不裁全集）。
5. **错误消息措辞不钉**：AC-01 只钉错误码 + 消息含 /projects 指引，不钉消息全文（实现轮措辞自由）；裁决项-2 若改码名，锚随 refreeze 调整。
6. **README PR 叠加面**：参考修订按 main HEAD（8bbb587）录制；docs/readme-multi-project 合并后 ④⑤ 的 old 串失配——按裁决项-7 处置（实现轮在合并后 main 上重录对应编辑，行为锚不破）。

## 7. 失效面盘点（硬闸：语义变更类必附）

- **① 平台仓 README 中英启动节 + CLI 入口节**：现写 --repo 绑定语义（「显式绑定权威状态仓」「省略落服务端绑定仓」/en 对应句）——#80 落地后成假话；AC-04 锚承载改写，与未合并 PR docs/readme-multi-project 协调叠加（裁决项-7）。
- **② operator skill §3 环境约定 8000 启动命令**：`SIGNET_STATE_REPO=<状态仓> ... python -m aidev.web.server --port 8000`——绑定启动命令本身保留（老部署守护，AC-04 锚），但「省略一律落服务端绑定存储」口径须限定绑定宿主 + 补未绑定宿主注记（AC-04 锚承载）。
- **③ hints.md「本机部署坐标」8000 启动行**（状态仓根 hints.md :23）：同②口径——状态仓文本不入机测面，close 时 operator 按 hints 退役仪式报 owner 确认改写/退役（AC-07 人工处置）。
- **④ /guide 页面启动指引**：现无首跑项目注册指引（新用户照指南开工仍会在第一个省略 repo 请求撞引导性错误而不知所以）——AC-04 锚承载 + AC-07 页面实走查（8000 重启前置）。
- **⑤ agent skill §1.1 log/status --repo 口径**（起草轮补获，派活卡盘点外新增）：「省略=服务端绑定存储」未绑定宿主下成假话——AC-04 锚承载改写。
- **⑥ server.py --repo help 文案**（起草轮补获）：「请求未提供可用 repo 时的落点」不精确——参考修订⑨同步，无独立锚（help 文本面，随 AC-05 动词集钉间接守护）。
- **⑦ 设计稿 §15 #78/#79/#80 退役注记**：随 close 由 owner 确认（偿还完成 + 锚形态）；#80 退役注记须含 owner 三连质问的旅程判据落点。
- **⑧ T32 v1 冻结案（case-enhancement-sync-window）**：#78 与 #74 修门同文件同函数族——本案 D2/D3 守护探针证明其 M1（窗口受理）/M3/M4（防绕过）/M5/M6 语义不回退；实现轮按 §2.3 影响面复跑该案（本案不重复承载）。
- **⑨ tests/helpers.py start_service 未绑定+路径形态依赖面**：快速层 34 案全量建立在该老部署语义上——AC-06 整层绿承载零回退。

## 8. 裁决请求（必列，等 operator/owner）

1. **c6 追溯闸前置（freeze 硬阻塞，最优先）**：本案任务挂 iteration-3-platform（status=accepted、无判据条目节）——c6.traceability_mismatch 要求需求 confirmed 且 AC reqs 锚点命中判据条目，现状 freeze 必被拒。**推荐**：owner 做需求修正案——iteration-3-platform 补判据条目（建议三条：REQ-1=#80 新用户零障碍启动〔未绑定可启动+注册/切换活动项目+省略 repo 走注册表+引导性错误+--repo 可选便利项老部署兼容〕、REQ-2=#78 sync duplicate 守卫收窄〔拒绝事件不占 processed+可补收+幂等不回退〕、REQ-3=#79 .gitattributes 根治 EOL 漂移）并页面确认（status→confirmed）；本案 AC 锚已按 REQ-1/2/3 预挂（AC-01/04/05/06/07→REQ-1，AC-02→REQ-2，AC-03→REQ-3）。**备选**：任务改挂其它 confirmed 需求（无现成承载者，不推荐）；或 owner 裁定 c6 闸对本案豁免（破闸例，不推荐）。
2. **#80 引导性错误形态**：推荐新码 `repo.no_active_project`（400，消息=「未配置默认项目：请先在 /projects 注册或切换活动项目，或服务端以 --repo/SIGNET_STATE_REPO 绑定默认项目」）——新码语义自明、不与 git.not_repository（git 层）/project.required（PAT 签发面）混淆；备选=复用 project.required 改消息 / 保留 git.not_repository 仅改消息（均不推荐：码面语义漂移）。
3. **显式 repo 解析语义与单机兼容矩阵**：推荐——绑定宿主：路径形态 400 repo.invalid_identifier（T17 不动）、逻辑 id 注册表路由（builtin→绑定存储）；未绑定宿主：路径形态老部署本地仓直用（快速层 34 案依赖，must-not 面）、逻辑 id 注册表路由（未知 id 404 repo.not_found，基线 git.not_repository 行为变更披露 §6-1）、省略 repo 活动项目→无则引导性错误。请示确认矩阵全表。
4. **会话活动项目判定来源**：推荐=服务端会话记录 active_project 字段（authn.set_session_active_project 写入，cookie 与 Bearer 用户会话经 authnz 同构附带——现状已如此，本案只是把未绑定分支接上同一来源）；PAT 无活动项目概念（走项目绑定边界）、sigt 走任务绑定（task_repository 全局检索面不动）——确认。
5. **#78 补收通道形态**：推荐=拒绝事件（proposal.rejected）不占用 processed、重 sync 按现态重估（参考修订②最小面；D1 补收/D3 仍拒双锚）；备选=duplicate 判定收窄为已受理事件类型白名单枚举（enhancement.recorded/task.claimed/task.submitted 等）——两形态对 D1/D2/D3 等价，白名单面须枚举全事件类型防漏（新事件类型引入时重复隐患），不推荐。请示确认。
6. **#79 renormalize 提交面规模与冻结件钉值/zip 工件字节影响评估**：起草轮实测——run2 E2 绿即 tracked blob 零 CRLF 漂移、renormalize 提交面=**零改动**（.gitattributes 为唯一新增文件）；zip 工件（signet-client-v1.0.0.zip）当前未跟踪不受 .gitattributes 影响（text=auto 对二进制按内容启发式，且不入库）；状态仓 specs 冻结件钉值不受影响（平台仓属性不改变既有 blob 字节）。请确认评估结论。
7. **README PR 叠加处置**：docs/readme-multi-project（已推待 owner 点）与本案启动节改写同面——**推荐** owner 先点 PR 合并，实现轮在 main+PR 上叠加（参考修订④⑤按 main HEAD 录制，PR 合并后 old 串失配由实现轮按合并后文本重录，行为锚不破）；备选=PR 作废、内容并入本案实现轮（README 改动面变大，不推荐）。
8. **ship 形态（main 禁直推新规首个任务）**：hints :202（2026-12-01 owner 裁定）——平台仓改动走 feature/<名> 分支 → push → PR → 合并；本案 verify 指纹（workspace_fingerprint=git ls-files）与 close --ship（服务端推送已验收 merge_commit）在新流程下的衔接无先例——请示 owner 裁定口径（实现轮在 feature 分支干活、verify 对分支工作副本、PR 合并后 close --ship 形态如何落）。
9. **code_class 旗标与 attest 口径**：code_class=true；builtin 豁免 attest、verify results 不携 code 段（#55）——确认。
10. **计数钉口径**：13/10/34 + operator 23/agent 12 沿用 T32 钉值（本案零增删动词/测试方法；drift 新锚并入既有方法）——确认；若实现轮新增快速层测试方法，freeze 前复测改钉并披露。
11. **timeout_seconds 声明值**：AC-01=120 / AC-02=180 / AC-06=600（§4 实测依据）；其余缺省 60s 口径内——确认。
12. **人审账号面规划（#73）**：本任务执行者=agent-t33；verify 时 verifier ≠ confirmed_by ≠ agent-t33，confirmed_by 由 owner 本人（nfsnyy）担任（T30 修门后同身份点确认不撞门）——按派活卡执行，确认。
13. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
