---
{
  "code_class": true,
  "created_at": "2026-12-01T03:10:26.566Z",
  "lease": {
    "claimed_at": "2026-12-01T04:27:58.252Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-02T04:31:39.044Z",
    "proposal_id": "proposal-b4c8cb0b-20f8-4c12-9a60-dd36ae72dcd4"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-adf3c1b5-9a3a-4fde-bdbb-cba182003c39",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "8c8848c6d69193b22cabd93da1c55dcd8864f91b587e1eed196f51d13b50a060",
      "version": "1"
    },
    "contract": {
      "sha256": "acf4940e788e437c5d9dc4f6df512eb07f5ebbb4b41ed0b8cf00925a02fe05b3",
      "version": "1"
    },
    "mapping": {
      "sha256": "64de5bd86d2577a5fef48c0dc2a07700acb99dbe5bef4d0162320a1e35f104cc",
      "version": "1"
    },
    "spec_id": "spec-adf3c1b5-9a3a-4fde-bdbb-cba182003c39"
  },
  "state": "In Progress",
  "task_id": "task-d24d28d2-4190-45c9-8c6c-0cbee159d590",
  "title": "T32 cli-platform-batch：CLI SHARED_VERBS 去重 + enhancement sync 时序门 + handoff @file + 需求关账仪仗 + guide login 文案（#64/#74/#75-CLI/#76/#77）",
  "updated_at": "2026-12-01T04:31:39.076Z"
}
---
# T32 cli-platform-batch（#64 SHARED_VERBS 去重 + #74 enhancement sync 时序门 + #75-CLI handoff @file + #76 requirement-closeout + #77 guide login 文案）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，freeze 时并入权威 task.md 正文。
> 范围 = 设计稿 §15 #64/#74/#75-CLI/#76/#77 五件（CLI/平台小修批，T31 裁决项-1 裁拆出后的归口批；#64 附件 A AC-08 预起草正身化）。
> 本案为**平台行为变更类任务**（cli.py 重构 + domain.py 修门 + pages.py 文案 + skill/tests 护栏锚）——每件均给行为锚（非纯文本锚），#64 行为等价锚沿用 T31 附件 A 四钉。

## 1. 背景与债务口径（逐条 §15 原文锚）

- **#64（CLI 双角色共享动词解析器去重）**：REQ-10 使 sigt-reissue 成为双 CLI 同构动词（冻结案 case-sigt-reissue-derived 探针 6 要求 agent CLI 亦识别且 argparse 硬拒 --actor）；现行 signet_client/cli.py 在 operator/agent 两分支各自重复定义同名 subparser（login :39-41 vs :166-168、sigt-reissue :156-158 vs :215-217），后续任何共享动词增改需双处同步易漂移。偿还=抽公共动词表（SHARED_VERBS 声明：login/sigt-reissue/health/log 及后续共享动词）双角色合并注册，行为等价。T31 已裁拆出归口本案（T31 close 归口注记 + 附件 A 预起草 AC-08 留档 t31-init/task-draft.md）。
- **#74（enhancement sync 时序门）**：agent 窗口内登记的提案（base.state=In Progress），因 operator sync 晚于 submit（权威态=Implemented）被 enhancement.invalid_state 拒收——连续五轮实证（T25×4、T30 起草×5、T30 实现×1，§15 记「连续三轮」为登记时点口径，hints :138/:164 已有全录），提案内容完好仅时序错配，全部靠人工转登 §15 兜底。机制实证（起草轮 in-proc 复现）：domain.py apply_enhancement 先校验权威现态（metadata.state != In Progress 即拒），提案 base 钉死在飞窗口但现态对账永不达。偿还方向（owner 候选）=sync 校验提案 base 态而非权威现态；草案须论证不破坏「提案对准在飞窗口」防滥用语义（见 §8 裁决项-1 修门语义边界矩阵）。
- **#75-CLI（claim --handoff / handoff-inspect @文件间接读取）**：§15 #75 派活卡写 `--handoff <sigt 文件路径>` 致入场 sigt.invalid（T30 两轮实证 f87d339d/ebc621a3）；agent 均以 $(cat ...) 绕过，模板侧已由 T31 统一 $(cat) 形态偿还，CLI @file 侧保留未修随本案。起草轮实证：`handoff-inspect @<真实 sigt 文件>` → sigt.invalid exit 2（CLI 把 @路径当令牌本体解析）。偿还=CLI 增 @文件间接读取（最小面）。
- **#76（operator 需求关账仪仗）**：closeout 动词仅在 API 面（POST /api/requirements/{id}/closeout，结算门=confirmed+条目覆盖率 100%，仅本人交互登录可过），operator CLI 动词表与 skill 组卡节均无收口仪仗——需求做完 confirmed 态滞留（2026-12-01 owner 走查实证：core-modularization 等四需求任务全 Done 仍挂 confirmed，owner 指认后手工补关 0e36566/034b63e/2ebc7b8/7417c6c）。偿还=①operator skill 组卡/收官节增「需求关账检查」条目；②CLI 增 requirement-closeout 动词（结算门同 API）。「撤回 confirm」通道不在本案（随 requirement-incremental-confirm，§15 原文口径）。
- **#77（/guide 第二步 login 文案与 REQ-10 零登录漂移）**：指南第二步仍为「登录并开启 session」+「CLI 侧用 login 动词写入本机令牌」——REQ-10 后 agent 面凭票零登录（login 仅 operator/人本人面），干净 agent 照指南字面会去找 login（2026-12-01 T31 实现轮新发现，enhancement proposal-f3e1cf1c 撞 #74 时序门被拒转登 §15）。偿还=第二步改写为双角色分述（operator：login 拿令牌；agent：凭票零登录直接 claim --handoff）。起草轮实证：guide 第二步旧文案在场、双角色分述锚缺席。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 8 条 AC（AC-01~AC-07 机测 + AC-08【人工】）；五件债务逐条入 AC 文本与行为锚。
- 8 机测案（case_t32_common.py 公共夹具 + 7 个案文件 + T28 冻结副本资产 assets/t28-frozen/ 两件），interfaces 显式 null、operation_set=null。

### 交付②：净室冻结用例

- `case_t32_common.py`：平台仓定位（SIGNET_PLATFORM_REPO，禁硬编码）、私有 HOME、绑定仓夹具、CLI 动词集提取、§2.4 stage 纪律、真服务端子进程辅助（@file 端到端案）。
- 7 个案文件 + assets/t28-frozen/（T28 v1 冻结副本，sha256 钉值锁死）：见 §4 表。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线态（平台仓工作副本原样 HEAD bb94e72）：目标红案红（SHARED_VERBS 锚缺席 / M2 时序门 invalid_state / @file sigt.invalid / closeout 动词缺席 / guide 旧文案在场 / operator 23 新钉不符）、守护案绿——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree 应用 §6 参考修订形态（apply_reference_edits.py，21 对 old→new 唯一匹配断言）录得，八案全绿，平台仓工作副本零改动（git status 证据随附）。

## 3. 接口

contract.interfaces 显式 null——本案无新增/变更端点、表单、事件负载：/api/requirements/{id}/closeout 为既有端点（CLI 动词仅新增客户端映射，非服务端变更）；enhancement.recorded 事件负载形貌不变（仅 before/after 状态随受理时权威态记账，字段集零变化）；/guide 响应为 HTML 页面非 schema 面。zip 出包面由 AC-01 探针 d 守护（真 zip 构建解压 import）。

## 4. 机测规划（8 案 + task-draft.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（run1 基线） |
|---|---|---|---|---|
| case-cli-shared-verbs | AC-01 | 目标红/修后绿（含 zip 守护） | a) 双 CLI --help 动词集钉值逐名一致（operator 22 或 23 双口径兼容——#76 同落时 23，agent 12 钉死）+ 四共享动词并集在场；b) sigt-reissue 双 CLI 硬拒 --actor（exit 2 + unrecognized）且 --task-id 必填；d) 真 zip 构建（build_client_package）→确定性字节→解压→import signet_client.cli→双角色 parser 动词集与平台仓直跑一致 + manifest/入口成员在场；静态锚：SHARED_VERBS 声明 + 合并注册 helper 在场 | 红（SHARED_VERBS/_register_shared_verbs 两锚缺席，stage=assert 真红） |
| case-t28-sigt-reissue-rerun | AC-01 | 现行即绿（行为等价守护） | T28 v1 冻结副本 sha256 钉值锁死（case_t28_common 780df6ec…/case-sigt-reissue-derived df3bf223…）→子进程原样复跑→末行 ok:true+stage=assert；含探针 6（agent CLI sigt-reissue 识别 + 硬拒 --actor） | 绿（13.0s） |
| case-enhancement-sync-window | AC-02 | 目标红/修后绿（含四守护） | M2 债务全链（目标红）：claim→登记 enhancement（base=In Progress）→sync#1 submit→Implemented→sync#2 补同步→必须 accepted〔基线 enhancement.invalid_state〕；M1 在飞窗口内 sync→accepted（守护）；M3 Ready 任务伪造 base=In Progress→拒收（防绕过守护）；M4 Blocked 任务窗口提案→拒收（防绕过守护）；M5 Implemented 任务再登记→invalid_state（登记端门守护）；M6 空 title→invalid_payload（载荷守护）；真 sync 通道 synchronize_uploaded + 案级绑定仓真实写 | 红（M2 撞门） |
| case-handoff-at-file | AC-03 | 目标红/修后绿 | P1 handoff-inspect @文件≡本体（rc 0 + ok:true + task/actor 一致 + 输出逐字一致）；P2 带尾换行文件剥尾等价；P3 claim --handoff @文件端到端（真服务端子进程，幂等接管 ok + .signet-token/task.md 落地）；P4 @缺失文件→rc 2 + sigt.file_missing（清晰客户端错误）；P5 本体直传守护 | 红（P1/P2/P3/P4 全撞 sigt.invalid，stage=assert 真红） |
| case-requirement-closeout-cli | AC-04 | 目标红/修后绿 | P1 静态锚：cli.py 动词注册（--requirement 必填）+ requests.py /closeout 映射 + operator SKILL.md 动词表/需求关账检查条目 + command-templates.md 关账模板节；P2 build_request 映射（带/不带 --repo 两形态 path 断言）；P3 死端口分发（exit 3 不可达=参数面成立）；P4 端点门 parity（in-proc）：draft→invalid_state、confirmed+偏覆盖→not_closable、confirmed+100%→closed+事件在场、sigt 凭据→403 authz.session_required | 红（P1/P2 锚与映射缺席） |
| case-guide-login-dual-role | AC-05 | 目标红/修后绿 | GET /guide 匿名 200：双角色分述锚在场（第二步：按角色取得凭据/凭票零登录/claim --handoff/无需 login）；旧文案缺席（CLI 侧用 login 动词写入本机令牌/登录并开启 session）；步骤序守护（第零步→第一步→第二步→第三步）；OS 中性守护（无 C:\Users/C:/Users/127.0.0.1/localhost，T29 同口径） | 红（旧文案在场、分述锚缺席） |
| case-guard-counts | AC-06 | 新钉目标红/守护绿 | ①双 CLI 动词集 operator 23（新钉=22+requirement-closeout）/agent 12；②sigt-reissue 双 CLI 硬拒 --actor；③tests/test_skill.py=10、test_operator_skill.py=13 方法计数钉；④快速层 collect=34 钉 | 红（①operator 22≠23 新钉，设计使然） |
| case-quick-layer-green | AC-07 | 现行即绿（回归守护） | 子进程 python -m tests.run quick（cwd=平台仓）整层绿，末行 JSON ok:true + count=34 钉 | 绿 |

时长口径（§2.2）：AC-01/03/05/06 为 in-proc/轻子进程面，缺省 60s 口径内（起草轮 run1 终版实测：AC-01 3.8s、AC-03 17.5s、AC-05 4.1s、AC-06 3.9s；T28 复跑子案 16.2s）；AC-02 声明 timeout_seconds=180（run1 实测 84.4s——多 sync 编排+绑定仓 git 操作）；AC-04 声明 timeout_seconds=120（run1 实测 54.3s——四态门矩阵+双需求生命周期编排）；AC-06 之 collect-only 探针 <30s；AC-07 整层执行类（T24/T26 先例，单探针不可按案拆）声明 timeout_seconds=600（run1 实测 79.3s）。最终声明值以 freeze 前复测为准（裁决项-7）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；本案八案全部 in-proc/子进程——TestClient 起应用实例或真服务端子进程绑随机空闲端口（随案即启即弃），不占用 8000、不需常驻活体服务，与 T27/T28/T30 in-proc 口径同）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；本案八案均不读状态仓内容——sync/closeout 案夹具自建绑定仓 origin 挂 bare sink、编排真实写案级绑定仓）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path + 快速层/CLI 子进程 cwd + 静态锚读取面），禁硬编码绝对路径；run2 指向临时 git worktree（应用 §6 参考修订），平台仓工作副本全程零改动。
4. allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-01/02/03/04/05 目标红=现行行为/文本即债务本体（红理由逐条=§4 表，stage=assert 真红非 fixture 假绿；起草轮 run1 逐案留证）；AC-06 红=新钉值设计使然（#76 落地即转绿）；AC-01（T28 复跑）/AC-07 现行即绿守护案。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
7. 分层归类（T26 口径）：AC-01~AC-06 为静态/轻集成/in-proc 面、AC-07 为快速层整层执行；回归口径=快速层全绿（AC-07 承载）+ 集成层影响面关联子集——影响面=signet_client/ 两件 + aidev/domain.py + aidev/web/pages.py + skills/ 两件 + tests/ 两件，关联集成案=T28 族（sigt/归因面，AC-01 T28 复跑承载探针 6 守护，本案不重复承载）、T24 族（zip 出包面，AC-01 探针 d 守护）；禁无差别"全量回归"。
8. **ship 形态（平台仓改动面）**：交付面=signet_client/cli.py + signet_client/requests.py + aidev/domain.py + aidev/web/pages.py + skills/aidev-operator/{SKILL.md,references/command-templates.md} + skills/aidev-agent/SKILL.md + tests/{test_skill.py,test_operator_skill.py}，全部平台仓跟踪文件——verify 绑 workspace_fingerprint（git ls-files），close --ship 由服务端推送已验收 merge_commit 入库（via=server-push，builtin 范式）；实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）；若推送链路中断，按 T30 先例（本地在账+披露+延后补推）处置并报 owner 裁定。**平台仓代码变更后 8000 常驻实例须重启才生效**（pages.py 为服务端渲染面；cli.py/domain.py 为客户端/服务逻辑面）。
9. 编排副作用声明：sync 案/closeout 案夹具真实建绑定仓/需求/任务/事件（案级私有 HOME 服务端数据目录随案即弃）、origin 挂 bare sink；@file 案起真服务端子进程（随机空闲端口，finally 终止）；AC-07 子进程跑快速层（tests 自含夹具）；无跨案残留、不碰开发主状态仓与真实 HOME。
10. code_class：本案含平台仓代码面改动（cli.py 重构 + domain.py 修门 + requests.py 映射 + pages.py 文案 + tests 断言锚）——code_class=true，attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段，携则 verify.code_attestation_unexpected），freeze 后由 operator 簿记补旗标（裁决项-4）。
11. 基线 HEAD=bb94e72（T31 已落地）；8000 常驻实例若运行须为 bb94e72 后启动（本案 pages.py 改动后须重启方可在页面走查见到新文案——AC-08 人工走查前置）。
12. zip 重打包归口（裁决项-2）：cli.py 变更触发客户端 zip 重打包，出包一致性由 AC-01 探针 d（真 zip 构建→解压→import→动词面一致）守护；实现轮 ship 后客户端 zip 字节随平台仓 commit 更新（版本号=客户端 API 协议面，不随内容变更重编）。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉行为锚，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含全部 21 对 old→new 且逐对断言唯一匹配，run2 绿态即由其应用于临时 git worktree 录得（平台仓工作副本零改动）。

### 参考修订形态（逐文件）

**① signet_client/cli.py（#64 + #75-CLI + #76 三件同文件）**

- **#64**：模块级 SHARED_VERBS 声明 = {login(--user/--password 必填), sigt-reissue(--task-id 必填/--repo), health(无参), log(--repo/--task-id 必填)} + _register_shared_verbs(subparsers) helper；parser_for 头部先合并注册共享动词，operator 分支删本地 login/sig­t-reissue 定义（保留 operator 独有 20 动词 + 新增 #76 动词），agent 分支删本地 login/sig­t-reissue 定义（保留 agent 独有 10 动词），尾部公共 health/log 注册吸收进 SHARED_VERBS（argparse 显示序变化、动词集与参数面不变——集钉值承载行为等价）。
- **#75-CLI**：_resolve_at_file(value) helper——@ 前缀读文件（read_text + strip，兼容无尾换行/带尾换行），缺失/不可读抛 ClientInputError("sigt.file_missing")；run() 在 handoff-inspect 与 claim --handoff 两处入口先经 helper（错误走 emit_error exit 2）。
- **#76**：operator 分支增 requirement-closeout subparser（--requirement 必填、--repo 可选）。

**② signet_client/requests.py（#76）**：requirement-closeout 映射——POST /api/requirements/{urllib.parse.quote(requirement)}/closeout[?repo=...]（query 由 present({"repo": ...}) urlencode，无 --repo 时不挂空 query）。

**③ aidev/domain.py（#74）**：apply_enhancement 门改为——`base_state = proposal.get("base", {}).get("state")`；受理条件 `base_state == "In Progress" and metadata.get("state") in ("In Progress", "Implemented")`，否则 rejection("enhancement.invalid_state", "proposal is not aligned to an in-flight window of this task")；删去本操作的 base_is_current 现态对账（spec_pin/updated_at 对 enhancement 退役——登记时已校验一次，提案内容不依赖规格版本）；enhancement.recorded 事件 before/after 由硬编码 "In Progress" 改为受理时权威态记账。

**④ aidev/web/pages.py（#77）**：render_guide 第二步卡改为「第二步：按角色取得凭据」——operator：经 /login 登录进工作面（或 CLI login 动词）拿到本机令牌；agent：凭票零登录——领到任务 sigt 后直接 claim --handoff，无需 login、无需账号（详见 SKILL.md 凭票零登录节）；docstring 「登录并开启 session」同步为「按角色取得凭据（operator 登录 / agent 凭票零登录）」。

**⑤ skills/aidev-operator/SKILL.md（#76）**：§2 动词清单增 requirement-closeout 行（结算门同 API 语义注记）；§4 仪式 close --ship 后增「需求关账检查（#76）」一步；§6 组卡节增「需求关账检查」条目（覆盖率 100% 提示 owner 收口 + CLI 形态）；§7 对账清单增第 11 条。

**⑥ skills/aidev-operator/references/command-templates.md（#76）**：增「requirement-closeout（需求关账）」节——CLI 首选形态 + 结算门三态（closed/not_closable/invalid_state）+ 授权面（sigt/PAT 403）。

**⑦ skills/aidev-agent/SKILL.md（#75-CLI 配套 + #76 漂移护栏联动，裁决项-5）**：§1.2 首 bullet 增一句——`--handoff` 与 `handoff-inspect` 令牌参数支持 `@<文件>` 间接读取（剥首尾空白等价本体；缺失报 sigt.file_missing exit 2），$(cat) 与 @文件两形态皆可；§1 动词表后「operator 面动词（**不是你用的**）」清单增 `requirement-closeout`（test_operator_verbs_flagged_as_not_agent_usable 双向护栏联动——run2 首录曾撞该护栏红，补此对后绿）。

**⑧ tests/test_skill.py + tests/test_operator_skill.py（drift 锚，T26 先例）**：test_handoff_flow_documented 增 @<文件>/sigt.file_missing 在场锚；test_ceremony_commands_documented 增 requirement-closeout/需求关账检查/条目覆盖率锚；test_sigt_machinery_documented 增 command-templates 关账节锚（requirement-closeout/requirement.not_closable）；两文件 test 方法计数不变（10/13，AC-06 钉）。

### 偏差节（旧断言/旧文本处置）

1. **argparse 显示序变化（#64 合并注册副作用）**：shared 动词由「分支内原位」变为「parser 头部统一注册」——operator --help 显示序 login,sigt-reissue,init-repository,…（现行 login 首位、sigt-reissue 第 19 位）；动词集、参数面、行为全部等价（AC-01 a/b + T28 复跑承载）。set 钉值不受影响；若实现轮欲保显示序原位，可在分支内分别调 _register_shared_verbs——形态自由，行为锚不破。
2. **enhancement.recorded 事件 before/after 状态**：由硬编码 In Progress 改为受理时权威态（M2 场景落 Implemented→Implemented）。冻结件无此事件断言（事件负载字段集不变，仅值随真实状态）；若有历史对账脚本硬锚 In Progress→In Progress 属实现轮发现项，按 #52 口径列偏差。
3. **base_is_current 对 enhancement 退役**：窗口内登记→refreeze→submit→sync 的 enhancement 提案（base.spec_pin 旧值）在新门下受理（现行门下亦撞 invalid_state 死拒）。属 #74 偿还的语义外延：提案内容不依赖规格版本，登记时校验已足。若 owner 认为 refreeze 后窗口提案应收窄，列裁决项-1 备选口径。
4. **operator --help 动词数 22→23**（#76）：AC-06 新钉 23；tests/test_operator_skill.py::test_operator_verbs_match_cli 为 CLI↔skill 表双向对账，两侧同步增改自动保绿。
5. **agent skill §1.2 注记（#75-CLI 配套）**：列裁决项-5（默认并入；裁不入则 apply_reference_edits.py 末对回退 + tests 锚同步移除，AC-03 不破——AC-03 只钉 CLI 行为）。
6. **历史派活卡 `claim --handoff <sigt>` 占位形态**：Done 任务冻结件与已发卡片不回改（原则同 T30 §6-5）；@file 落地后新卡面可二选一（$(cat) 与 @文件皆合法），模板侧不再追加修订（T31 已统一 $(cat)）。
7. **run2 首录护栏实证（本轮起草真鱼）**：run2 首轮 7/8 绿、快速层撞 test_operator_verbs_flagged_as_not_agent_usable 红——#76 新增 operator 动词须同步 agent skill「operator 面动词（**不是你用的**）」清单（双向漂移护栏联动）。已在参考修订增第 21 对（§6-⑦）并复跑绿；该护栏属 tests 快速层既有面，本案零测试方法新增（计数钉 10/13/34 不破）。
8. **AC-07 run2 负载抖动（hints :166 债务族，非本案 delta）**：run2 首两轮快速层案红（76-79s，失败签名未被捕获——当时案未含 FAIL 行捕获，已补捕获断言）；同环境直跑三连绿（34/34）+ run1 基线同案绿（79.3s）实证非本案改动引入——根因族=hints :166 已登记的单线程替身桩负载抖动（test_git_credential_hygiene git ls-remote 30s 超时，修桩随 #53 族排期）。终跑绿（41.5s）留证 evidence/case-smoke-run2-case-quick-layer-green.log——注意首两轮红与终跑绿同名覆盖，红记录以本偏差节为凭；实现轮验收若复现按 #52 口径列偏差、禁 silent fix。

## 7. 失效面盘点（硬闸：语义变更类必附）

- **① 设计稿 §15 条目**：#64/#74/#75-CLI/#76/#77 随 close 由 owner 确认退役注记（偿还完成 + 锚形态）；#75 模板侧注记（T31 已标）与本案 CLI 侧合并退役。
- **② hints.md 时序门登记条目**：:164「enhancement 提案必须在任务 In Progress 窗口内 sync」——#74 修门后语义被偿还（过渡期纪律「operator submit 前当场 sync」退役候选），operator 于 close 摘要按 hints 退役仪式报 owner 确认移除；T30 转登的 f87d339d/ebc621a3/f3e1cf1c 三提案内容随本案落地核销。
- **③ 双 skill references 面 grep**：troubleshooting.md/collaboration.md 无「enhancement.invalid_state」「登录并开启 session」等被改面锚（起草轮已 grep 核验零命中）；实现轮复核。
- **④ tests/ 两文件既有锚**：test_handoff_flow_documented 现锚 --handoff/.signet-token/lease.renewed/凭票零登录——参考修订后全部仍在场（§1.2 仅追加句）；test_sigt_machinery_documented 现锚 mint_sigt/handoff_token/单行勿折行——command-templates 增节不影响；零断言失效（实现轮实测兜底）。
- **⑤ T28 v1 冻结案**：#64 合并注册后 agent CLI sigt-reissue 参数面不变（T28 复跑承载探针 6）；AC-01 T28 复跑案绿=REQ-10 语义零回退。
- **⑥ T29 v1 冻结案（/guide OS 中性面）**：本案 guide 改动保持其断言绿（AC-05 P4 同口径 OS 中性断言衔接；实现轮按 §2.3 影响面评估复跑，本案不重复承载）。
- **⑦ 页面呈现规范/三件套编写规范**：grep 无对被改面文本的引用钉（起草轮核验），零失效。
- **⑧ guide 第二步旧文案**：新码在场即证伪（AC-05 缺席锚承载）；8000 常驻实例须重启至 ship 后代码方可在页面走查见到（AC-08 前置）。

## 8. 裁决请求（必列，等 operator/owner）

1. **#74 修门语义边界（核心裁决）**：草案推荐形态 A'——受理条件 = `base.state=="In Progress"`（登记门已验：权威态+活跃租约+执行者匹配）**且**权威现态 ∈ {In Progress, Implemented}（未飞态 Ready/Draft 与旁路态 Blocked/Void/Done 一律拒收，提案对准在飞窗口语义不回退）；拒绝码保持 enhancement.invalid_state（语义注记更新，CLI/事件对账不断链）；spec_pin/updated_at 现态对账对 enhancement 退役。防绕过论证：M3/M4 守护探针（伪造 base 对未飞/旁路态任务）在修门前后均拒——伪造面不扩大；唯一放宽=Implemented 前窗提案补收，而该提案本已过登记门、内容完好（五轮实证全部人工转登兜底=内容无害性已实测）。**备选形态 B（登记即落账）**：服务端登记即落 enhancement.recorded 事件、sync 提案变 duplicate——时序窗口彻底消失但改动面更大（sync 批审面消失、远端通道语义变化）。**请示 owner 裁**：A'（推荐）/B/其他；若裁 A'，M3/M4 拒收码形态（统一 invalid_state 或细分 proposal.stale 族）一并确认。
2. **zip 重打包影响面归口**：cli.py 三件变更触发客户端 zip 重打包——归口确认=出包一致性由 AC-01 探针 d 守护 + ship 后 zip 字节随平台仓 commit 更新（客户端版本号=API 协议面不随内容重编，现行机制）；无独立 zip 版本提升动作（确认）。
3. **#77 guide 文案改动的平台仓 ship 形态**：builtin 平台仓改动，verify 绑指纹、close --ship 服务端推送（via=server-push）；推送链路中断按 T30 先例本地在账+披露+延后补推（确认口径，§5-8）。
4. **code_class 旗标与 attest 口径**：code_class=true；builtin 豁免 attest、verify results 不携 code 段（#55）——确认。
5. **#75-CLI agent skill §1.2 配套注记**：建议并入（一句注记，防派活卡两形态混淆）；若裁不入，apply_reference_edits.py 末对与 tests/test_skill.py 锚同步回退，AC-03 不破——确认。
6. **计数钉新值**：双 CLI 动词集 operator 23/agent 12、tests 10/13、快速层 34——起草轮实测口径（operator 23 为设计新钉，run1 红 run2 绿）；若实现轮新增快速层测试方法，freeze 前复测改钉并披露（确认口径）。
7. **timeout_seconds 声明值**：AC-07=600（整层执行类，起草轮 run1 实测值见 evidence）；其余案缺省 60s 口径内（复测确认）。
8. **operator 第二确认账号面**：本案 verify 四眼门口径——verifier/confirmed_by 按 #73 人审账号面规划（confirmed_by 可=owner 本人，T30 修门后同身份点确认不撞门）；owner 走查 guide 新文案以页面实走查为准（8000 重启前置）——确认。
9. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
