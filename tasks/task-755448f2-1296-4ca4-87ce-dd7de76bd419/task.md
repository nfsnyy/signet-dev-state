---
{
  "code_class": true,
  "created_at": "2026-11-30T07:46:42.229Z",
  "lease": {
    "claimed_at": "2026-12-01T02:06:58.526Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-02T02:06:58.526Z",
    "proposal_id": "proposal-f93206b9-d064-4d6f-bbba-f75fa844a898"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-f1724c38-3e47-485f-8304-d727a3436e0d",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "b1a14bf3e9762eb92c7740fb22faec27f0c47ca0f356cb45d9df0ebf45ab7b29",
      "version": "1"
    },
    "contract": {
      "sha256": "075ea16926c0e130e2efcf74cff0bec01422069e493f02734463f547a28240de",
      "version": "1"
    },
    "mapping": {
      "sha256": "76e039d48fcde94a8b41142fa7e917d24cc2704b6b940551c0870aabbf3d7914",
      "version": "1"
    },
    "spec_id": "spec-f1724c38-3e47-485f-8304-d727a3436e0d"
  },
  "state": "In Progress",
  "task_id": "task-755448f2-1296-4ca4-87ce-dd7de76bd419",
  "title": "T31 skill-doc-batch：CLI 解析器去重+签发模板/首派引导+组卡纪律+§1.1 措辞+log 提示+guide CLI 步骤（#64/#65/#67/#68/#70/#71 六合一）",
  "updated_at": "2026-12-01T02:06:58.526Z"
}
---
# T31 skill-doc-batch（#64/#65/#67/#68/#70/#71 六合一 skill/文档触改批 + T30 追加面）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #65/#67/#68/#70/#71 五件 + #73（#67 独立化残余面）+ T30 追加面两件（command-templates.md:42 注记、派活卡模板 $(cat) 统一）；**#64 归口裁决项-1（建议拆出，预起草 AC 见附件 A）**。
> 本案为**语义变更类（skill/模板措辞与归因语义）任务**：修后现存文本被证伪者 enumerated 于 §7 失效面盘点（硬闸三项已枚举）。

## 1. 背景与债务口径（逐条 §15 原文锚）

- **#65（command-templates 三节漂移 + 首派引导缺口）**：①「签发 sigt」节 body 仍写 `{"actor":"nfsnyy"}`（command-templates.md:11）——REQ-10 后权威 claim 请求体身份键应为 `on_behalf_of`（钉执行者），actor 由凭据身份决定、请求体不采纳；②同节未覆盖「全新 Draft 任务零 claim 记录」引导——sigt-reissue 无记录 409，首派须走权威 claim 即铸票路径（claim 响应 handoff_token 即派活 sigt，2026-11-30 T25 首派实测成案，hints 同日登记）；③「sigt 重铸」节（:14-21）仍传状态仓路径（`str(ensure_repository('<状态仓>'))`），签发口径已漂移为逻辑 project_id（hints :120/:173 已记）。
- **#67/#73（组卡「人审账号面规划」提示）**：#67 预言死结已随 #72 修门（T30，平台仓 b339721）结构性消失——implementer 判定=优先取最近一次 submit 归因 obo；剩余有效面=operator skill 组卡节（SKILL.md §6）+ 派活卡模板（dispatch-card.md）增「人审账号面规划」条目：组卡按执行 agent 规划 verifier/confirmed_by 账号面（verifier ≠ confirmed_by ≠ 执行者；confirmed_by 可=owner 本人，修门后同身份点确认不撞门，nfsnyy-c 过渡纪律退役）。文档/skill 级，无平台行为改动。
- **#68（需求动词 repo 提示 + §1.1「覆盖」措辞）**：①requirement create/update/submit/confirm 不带 repo 时落会话活动项目（未设置=内置绑定仓）——净室/多项目旅程静默写错项目、req 对账断链，operator skill 应提示显式钉 repo=project_id；②agent skill §1.1（SKILL.md:52）「服务端按凭据身份覆盖请求体中的 actor / on_behalf_of」与 T28 实际归因语义不符——actor 由凭据决定；obo 记录请求体声明（CLI 显式 --on-behalf-of 优先、缺省回落本机登录缓存身份、皆无省略，hints :183 固化注记），非凭据覆盖；该措辞易误导 agent 省略 --on-behalf-of → 共享 HOME 串身份（T25 submit/4 项 enhancement 均 obo=nfsnyy 实证）。**同族追加发现**：agent skill §2-5（SKILL.md:68）「--on-behalf-of 填任务 owner」同为旧归因语义残留（现语义=填执行者标签），列入本案措辞面（裁决项-6 确认）。
- **#70（agent 动词表 log/status --repo 形态漂移）**：`aidev-agent.py log --repo <文件系统路径>` 被服务端 400 repo.invalid_identifier——repo 参数已逻辑 project_id 化（可省略），动词表（SKILL.md:34-35）未提示。
- **#71（/guide 缺 CLI zip 获取指引）**：指南三步流程全 skill 中心（pages.py:293-316），第二三步引用 CLI 动词（login/claim --handoff）却无任何 CLI 本体获取步骤；zip 下载面本身存在且机测健康（GET /api/client/download，匿名，authnz.py:9 PUBLIC_PATHS；T25 AC-01 每轮匿名下载断言绿）——缺的是指路。偿还方向：/guide 第一步前增「获取薄客户端」步骤（含解压 + SIGNET_BASE_URL 配置一句）。**属平台 pages 文案——归 T31 实现轮则平台仓出现改动，ship 形态见 §5-8。**
- **T30 追加面（owner 已确认路由）**：①command-templates.md:42 verify 模板加注 #72 修门退役说明（implementer=submit obo，nfsnyy-c 过渡纪律降级历史参照；T30 task-draft §7-① 挂账）；②派活卡模板统一 `$(cat …)` 命令替换形态（#75 模板侧——T30 两轮实证 `--handoff <文件路径>` 入场 sigt.invalid；**CLI 侧 @file 间接读取留平台小修批，不进本案**）。
- **#64（CLI 双角色共享动词解析器去重）**：平台代码面（signet_client/cli.py 双分支重复定义 login/sigt-reissue 同名 subparser，:39-41 vs :166-168、:156-158 vs :215-217）——归口裁决项-1，起草建议=**拆出**（§8-1 分析与附件 A 预起草 AC）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 7 条 AC（AC-01~AC-06 机测 + AC-07【人工】）；六件债务 + T30 追加面逐条入 AC 文本与锚 token。
- 机测 6 案（case_t31_common.py 公共夹具 + 6 个案文件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t31_common.py`：平台仓定位（SIGNET_PLATFORM_REPO，禁硬编码）、私有 HOME、绑定仓夹具、CLI 动词集提取、§2.4 stage 纪律。
- 6 个案文件：见 §4 表。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线红态（平台仓工作副本原样 HEAD b339721）：AC-01/02/03/04 锚案红（新锚 token 缺席=现行文本即债务本体）、AC-05/AC-06 守护案绿——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree 应用 §6 参考修订形态录得（平台仓工作副本全程零改动，git status 证据随附），六案全绿。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载：/guide 与 /api/client/download 为既有匿名端点（文案/步骤增改非接口声明变更，GET /guide 响应为 HTML 页面非 schema 面）；skill/模板为文档面。zip 端点行为形貌由 AC-04 探针 2 守护（匿名 200 + PK 魔数 + 版本化文件名）。

## 4. 机测规划（6 案 + task-draft.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（基线 run1） |
|---|---|---|---|---|
| case-op-templates-anchors | AC-01 | 目标红/修后绿 | command-templates.md 静态锚：在场=`{"on_behalf_of"`/首派/handoff_token/无尾换行/handoff-inspect/sigt-reissue/逻辑 project_id/#72/过渡纪律退役；缺席=`{"actor":"nfsnyy"}`、`ensure_repository('<状态仓>')` | run1 红（9 项在场锚全缺、2 项缺席锚仍在=现行文本即债务本体）；run2 绿 |
| case-dispatch-card-anchors | AC-02 | 目标红/修后绿 | dispatch-card.md+SKILL.md §6 静态锚：在场=人审账号面规划（双落点）/$(cat/submit 归因/verifier/confirmed_by；缺席=`claim --handoff <sigt>` 旧占位形态 | run1 红；run2 绿 |
| case-attribution-wording-anchors | AC-03 | 目标红/修后绿 | operator SKILL.md：需求动词/活动项目/project_id 提示在场；agent SKILL.md：缺省回落/登录缓存身份/显式传/执行者标签/逻辑 project_id/repo.invalid_identifier 在场，「覆盖请求体中的」「填任务 owner」缺席 | run1 红；run2 绿 |
| case-guide-client-step | AC-04 | 目标红/修后绿 | in-proc TestClient：GET /guide 匿名 200，含 获取薄客户端+/api/client/download+SIGNET_BASE_URL 且「获取薄客户端」位于「第一步」之前，OS 中性（无 C:\Users 形态）；GET /api/client/download 匿名 200+PK 魔数+signet-client- 文件名（探针 2 基线即绿，守护） | run1 红（步骤缺席）；run2 绿 |
| case-guard-counts-verbs | AC-05 | 现行即绿（must-not 守护） | 双 CLI --help 动词集钉值（operator 22/agent 12 逐名比对）；sigt-reissue 双 CLI 硬拒 --actor（argparse exit 2）；tests/test_skill.py=10、test_operator_skill.py=13 方法计数钉（新断言并入既有方法）；快速层 collect 计数=34 钉 | run1 绿；run2 绿 |
| case-quick-layer-green | AC-06 | 现行即绿（回归守护） | 子进程 `python -m tests.run quick`（cwd=平台仓）整层绿，末行 JSON ok:true；计数钉对账（34） | run1 绿；run2 绿（含新断言） |

时长口径（§2.2）：AC-01/02/03/05 纯静态读取 <10s；AC-04 in-proc TestClient（建 app+zip 构建）预估 <60s 缺省口径内；AC-06 整层执行类（T24/T26 先例，单探针不可按案拆）声明 `timeout_seconds=600`（T26 实测 96-98s、T30 起草轮后台实测 >280s 负载抖动，宽松声明）；最终声明值以 freeze 前复测为准（裁决项-8）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；本案六案全部 in-proc/子进程——TestClient 起应用实例或静态读取，不占用 8000、不需常驻活体服务，与 T27/T28/T30 in-proc 口径同）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；本案六案均不读状态仓内容——AC-04 夹具自建绑定仓 origin 挂 bare sink、编排真实写案级绑定仓）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（静态锚读取面 + 夹具 sys.path + 快速层子进程 cwd），禁硬编码绝对路径。
4. allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-01~AC-04 目标红=现行文本/页面即债务本体（红理由逐条=§4 表，stage=assert 真红非 fixture 假绿；起草轮 run1 逐案留证 evidence/case-smoke-run1-*.log）；AC-05/AC-06 现行即绿守护案。run2 绿态在临时 git worktree（应用 §6 参考修订）录得、平台仓工作副本零改动。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
7. 分层归类（T26 口径）：本案六案中 AC-01~AC-05 为静态/轻集成面、AC-06 为快速层整层执行；回归口径=快速层全绿（AC-06 承载）+ 集成层影响面关联子集——影响面=双 skill 文本/pages.py/tests 两文件，关联集成案=T29 v1 两案（/guide 面，冻结件复跑由实现轮按 §2.3 口径评估，本案不重复承载；T29 案钉 OS 中性形态，本案 AC-04 探针 3 同口径断言衔接）。禁无差别"全量回归"。
8. **ship 形态（#71 平台仓改动面）**：本案交付面=skills/ 三文件 + aidev/web/pages.py + tests/ 两文件，全部平台仓跟踪文件——verify 绑 workspace_fingerprint（git ls-files），close --ship 由服务端推送已验收 merge_commit 入库（via=server-push，builtin 范式）；实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）；若推送链路中断，按 T30 先例（b339721 本地在账+披露+延后补推）处置并报 owner 裁定。**平台仓代码变更后 8000 常驻实例须重启才生效**（pages.py 为服务端渲染面）。
9. 编排副作用声明：AC-04 夹具真实建绑定仓/账号（案级私有 HOME 服务端数据目录，随案即弃）、origin 挂 bare sink；AC-06 子进程跑快速层（tests 自含夹具）；无跨案残留、不碰开发主状态仓与真实 HOME。
10. code_class：本案含平台仓代码面改动（pages.py 文案 + tests/ 断言锚）——freeze 后由 operator 簿记按 T24 机制补 code_class 旗标；attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段，携则 verify.code_attestation_unexpected），裁决项-4。
11. 基线 HEAD=b339721（T30 已落地）；8000 常驻实例若运行须为 b339721 后启动（stale 探针：本案无服务端行为变更，stale 风险低，但 pages.py 改动后须重启方可在页面走查见到新文案——AC-07 人工走查前置）。
12. 过渡纪律（nfsnyy-c）定位：T30 修门后已退役（历史参照）；本案 AC-01 锚其注记入 command-templates.md:42 区域。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉锚 token 在场/缺席，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含全部 old→new 对且逐对断言唯一匹配，run2 绿态即由其应用于临时 worktree 录得。

### 参考修订形态（逐文件）

**① skills/aidev-operator/references/command-templates.md（#65 三节 + T30 追加①）**

- 「签发 sigt」节改写：节题→「签发 sigt（首派 = 权威 claim 即铸票）」；正文增——权威 claim 与铸票同一动作（REQ-10）：请求体身份键为 `on_behalf_of`（钉执行者标签），`actor` 由凭据身份决定、请求体不采纳；全新 Draft 任务零 claim 记录时 `sigt-reissue` 409——首派必须走本路径（T25 首派实测成案）；响应 `handoff_token` 即派活 sigt，第一时间**二进制落盘、无尾换行**存 `workspaces/<任务>/.sigt-<执行者>.txt`，以 `handoff-inspect "$(cat <文件>)"` 端到端实测后再发卡（卡面只写文件路径，禁止令牌本体）。curl body→`-d '{"on_behalf_of":"<执行者标签>"}'`。
- 「sigt 重铸」节改写：首选 CLI `sigt-reissue --task-id <id> [--repo <逻辑 project_id>]`（身份服务端派生自最近一次 claim 记录，无 --actor；更换执行者走 claim 委托转交）；mint_sigt 确定性重发保留，**第三参改逻辑 project_id**（状态仓路径形态退役），删 ensure_repository 形态。
- verify/close 节 :42 模板下加注：「注（#72 修门退役说明，2026-12-01 T30 起）：verify.self_review 的 implementer 判定=优先取最近一次 submit 归因 obo（执行者）——owner 以同身份点确认不再撞门，`--confirmed-by nfsnyy-c` 过渡纪律退役（历史参照）；confirmed_by 仍不得等于执行者（submit obo）与 verifier。」

**② skills/aidev-operator/references/dispatch-card.md（#73 + #75 模板侧）**

- 入场段：`claim --handoff <sigt>` 占位形态→`claim --handoff "$(cat workspaces/<任务>/.sigt-<执行者>.txt)"`，并注「--handoff 只收令牌本体，统一 $(cat …) 命令替换形态，禁止传文件路径或 `< 文件` 重定向」。
- 增条目：「人审账号面规划（#73，T30 修门后语义）：verify.self_review 的 implementer=最近一次 submit 归因 obo（即执行 agent）——组卡时按执行 agent 规划人审账号面：verifier ≠ confirmed_by ≠ 执行者（submit obo）；confirmed_by 可由 owner 本人担任（修门后同身份点确认不撞门，nfsnyy-c 过渡纪律退役）。卡面"范围+纪律"节写明本任务 verifier/confirmed_by 安排。」

**③ skills/aidev-operator/SKILL.md（#73 组卡节 + #68①）**

- §6 组卡节增：出卡必含**人审账号面规划**（#73）一句（语义同 ②条目，指针到模板）。
- §3 环境约定增 bullet：「**需求动词显式钉 repo=project_id**（#68①）：需求 create/update/submit/confirm 不带 repo 时落会话活动项目（缺省=内置绑定仓）——多项目/净室旅程静默写错项目、req 对账断链；一律显式钉 `repo=<逻辑 project_id>`。」

**④ skills/aidev-agent/SKILL.md（#68② + #70）**

- §1.1（:52）改写：「服务端归因口径（T28 起）：`actor` 由凭据身份决定（`--actor` 仅保留签名兼容，请求体不采纳）；`on_behalf_of` 采纳请求体声明——CLI 显式 `--on-behalf-of` 优先，缺省回落本机登录缓存身份，皆无则省略。**凭票零登录会话务必显式传 `--on-behalf-of <执行者标签>`**：省略即回落共享 HOME 登录缓存身份（串身份实害）。」
- §2-5（:68）同族措辞：`--on-behalf-of` 填任务 owner→填执行者标签（派活卡给定，如 `agent-t31`）。
- 动词表后增注（#70）：「`log`/`status` 的 `--repo` 口径：传逻辑 project_id 或省略（省略=服务端绑定存储）；文件系统路径形态服务端一律 400 `repo.invalid_identifier`。」log 行关键参数格同步标注（逻辑 project_id）。

**⑤ aidev/web/pages.py（#71）**

- render_guide：muted 行「三步拿到 skill 并开工」→「先取薄客户端，再三步拿到 skill 并开工」；「第一步」卡前插「第零步：获取薄客户端」卡——下载 signet-client zip（GET /api/client/download，匿名可达的版本化薄客户端包：双角色 CLI 入口+公共客户端模块+空 workspaces 骨架），解压到本机任意目录，设环境变量 `SIGNET_BASE_URL` 指向平台地址即可使用（OS 中性，无路径/localhost 字面量）；docstring 获取链补「获取薄客户端」。

**⑥ tests/test_operator_skill.py + tests/test_skill.py（drift 锚，T26 先例=断言并入既有方法、计数钉不变）**

- test_operator_skill.py::test_sigt_machinery_documented 增在场锚：`on_behalf_of`/首派/无尾换行/逻辑 project_id/过渡纪律退役；增缺席锚：`{"actor":"nfsnyy"}`。
- test_operator_skill.py::test_card_template_sections_documented 增在场锚：`人审账号面规划`/`$(cat`。
- test_operator_skill.py::test_ceremony_commands_documented 增在场锚：`需求动词`/`活动项目`。
- test_skill.py::test_handoff_flow_documented 增在场锚：`缺省回落`/`登录缓存身份`/`显式传`/`逻辑 project_id`；增缺席锚：`覆盖请求体中的`/`填任务 owner`。
- 两文件 test 方法计数不变（10/13，AC-05 钉）。

### 偏差节（旧断言/旧文本处置）

1. **tests/ 既有断言锚与旧文本的耦合**：test_sigt_machinery_documented 现锚 `mint_sigt`/`handoff_token`/`单行勿折行`/`/claims`——参考修订后全部仍在场（mint_sigt 保留于重铸节 CLI 首选注后），零断言失效；test_ceremony_commands_documented 现锚 `--on-behalf-of` 等不受 §1.1 改写影响。实现轮若实测红，按 #52 口径列偏差、禁 silent fix。
2. **历史派活卡/冻结件（T25~T30）卡面 `claim --handoff <sigt>` 形态**：Done 任务冻结件与已发卡片不回改（原则同 T30 §6-5）；新模板自本案 ship 后生效。
3. **hints.md :120/:173 漂移登记条目**：#65③/#70 落地后其「skill 模板漂移」语义被偿还——退役候选（§7-①），hints 本体不在机测面改动。
4. **agent skill §1.2 入场命令形态**（`claim --handoff <sigt>` 占位）：与 #75 模板侧同族但属 agent skill 正文——列裁决项-6（建议顺手统一为 $(cat) 形态；若裁不入，登记 enhancement 留平台小修批文档面）。
5. **guide 第二步「CLI 侧用 login 动词写入本机令牌」**：REQ-10 凭票零登录后 agent 面不 login——**新发现（本轮起草实证），已当场登记 enhancement**（范围闸 #47：不并入本案 AC，裁决项-7 确认）。

## 7. 失效面盘点（硬闸：语义变更类必附）

- **① hints.md 漂移登记族**（:120 sigt 重铸口径漂移注记、:173 文档漂移族登记、sigt 传输条目「待 dispatch-card 模板修复」）：本案 ship 后语义被偿还——退役候选，operator 于 close 摘要按 hints 退役仪式（理由=对应债务已偿还）报 owner 确认移除。
- **② 设计稿 §15 条目**：#65/#67/#68/#70/#71/#73/#75（模板侧）随 close 由 owner 确认退役注记；#64 若裁拆出则保留并加注归口（平台小修批）；#72 已于 T30 退役。
- **③ 双 skill references 面 grep**：collaboration.md/troubleshooting.md 无「覆盖请求体」/旧归因措辞（起草轮已 grep 核验，唯一命中=troubleshooting.md:17 client.json 覆盖条目——语义为登录缓存覆盖，仍真，不处置）；实现轮复核。
- **④ agent skill §2-5「填任务 owner」**：同族旧归因措辞，本案 AC-03 措辞面覆盖（裁决项-6 一并确认）。
- **⑤ 页面呈现规范/三件套编写规范**：grep 无对被改 skill 文本的引用钉（起草轮核验：规范文档不引用 command-templates/dispatch-card 具体措辞），零失效。
- **⑥ tests/ 两文件既有锚**：见 §6 偏差节-1（零失效论证 + 实现轮实测兜底）。
- **⑦ T29 v1 冻结案（/guide OS 中性面）**：本案 guide 改动须保持其断言绿（AC-04 探针 3 同口径衔接；实现轮按 §2.3 影响面复跑 T29 两案）。
- **⑧ guide 第二步 login 文案**：新发现漂移，已登记 enhancement（§6-5），不本案处置。

## 8. 裁决请求（必列，等 operator/owner 裁定）

1. **#64 归口（核心裁决）**：起草建议=**拆出**至 CLI 平台小修批（与 #74 sync 时序门、#75 CLI @file 侧同批）。理由：a) 验收形态异质——本案六件为文本锚断言（drift 护栏族），#64 为行为等价重构（锚=CLI 行为面：--help 动词集不变+冻结案 case-sigt-reissue-derived 探针 6 复跑+真 zip 构建解压 import 探针〔T24 返场根因族〕），合一卡会把两类锚混排；b) cli.py 在客户端 zip 内，改动触发 zip 重打包与 bootstrap 案复跑面，与文档批轻量 verify 不匹配；c) #74/#75-CLI 同属 CLI 族平台小修，同批共享一次快速层+影响面回归与一次 ship；d) 若并入，本案 code_class/attest/回归口径全部升级，六件文档改动被平台行为门拖累。**若 owner 裁并入**：按附件 A 预起草 AC-08 refreeze 增列，实现轮允许动 signet_client/cli.py（SHARED_VERBS 声明、两角色合并注册，行为等价）。
2. **AC 强度指派**：本案全部 must/must-not + 1 人工、无 safety-veto（文档批无"失败必须当场喊停"红线面）——确认。
3. **#71 ship 形态**：builtin 平台仓改动，verify 绑指纹、close --ship 服务端推送（via=server-push）；推送链路中断按 T30 先例本地在账+披露+延后补推——确认口径（§5-8）。
4. **code_class 旗标与 attest 口径**：freeze 后 operator 簿记补旗标；builtin 豁免 attest，verify results 不携 code 段（#55）——确认。
5. **#68① 落点**：建议落 operator SKILL.md §3（repo 逻辑 id 语义既有段落旁）；备选=/guide 页同步一句（若裁双落点，AC-03 锚同步加 guide 探针）。
6. **措辞面扩展确认**：a) agent skill §2-5「填任务 owner」同族改写并入 AC-03（建议并入）；b) agent skill §1.2 入场 `claim --handoff <sigt>` 占位是否顺手统一 $(cat) 形态（建议并入 AC-02 锚；若裁不入，登记 enhancement）。
7. **guide 第二步 login 文案漂移**（新发现，enhancement 已登记）：确认不并入本案范围（范围闸 #47）。
8. **timeout_seconds 声明值**：AC-06=600（freeze 前复测若余量过紧按实测上调）；AC-04 缺省 60s 口径内（复测确认）。
9. **计数钉口径**：tests 两文件方法计数 10/13、快速层 34 案（起草轮实测）；freeze 前复测钉入 AC-05，若漂移以实测为准并披露。
10. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。

## 附件 A：#64 若并入的预起草 AC（裁决项-1 裁「并入」时 refreeze 增列）

- **AC-08（must，reqs=REQ-10）**：CLI 双角色共享动词解析器去重——signet_client/cli.py 抽公共动词表（SHARED_VERBS 声明：login/sigt-reissue/health/log 及后续共享动词），operator/agent 两角色合并注册；行为等价锚：a) 双 CLI --help 动词集与钉值逐名一致（operator 22/agent 12，AC-05 同口径）；b) sigt-reissue 双 CLI 硬拒 --actor（argparse exit 2）且 --task-id 必填；c) 冻结案 case-sigt-reissue-derived（T28 v1，spec-6548ed80…/1/）探针 6 子进程原样复跑绿（agent CLI 识别 sigt-reissue 且 argparse 硬拒 --actor）；d) 真 zip 构建→解压→import→health 一探（T24 返场根因族，出包一致性）；e) 快速层全绿（AC-06 承载）。机测案=case-cli-shared-verbs（新增冻结案，行为锚 a/b/d）+ case-t28-sigt-reissue-rerun（c）；timeout 声明随实测。
