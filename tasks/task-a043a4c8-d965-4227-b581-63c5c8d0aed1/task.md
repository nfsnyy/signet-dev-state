---
{
  "code_class": true,
  "created_at": "2026-12-01T09:42:20.095Z",
  "lease": {
    "claimed_at": "2026-12-02T03:10:47.507Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-03T03:10:47.507Z",
    "proposal_id": "proposal-2b631331-7010-453d-99c1-5b025467b3d3"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-6004954a-c881-4523-8e2f-30f3343e9b86",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "62fc8d3e5636bfb72ea261f897d402a838ba9dd6f743422f020ca76a55d4d6cf",
      "version": "2"
    },
    "contract": {
      "sha256": "9fad84ed9e5d78bdfe493c84cc865ed7864d5ecd9b1f5c34675a311a9fefe0c4",
      "version": "2"
    },
    "mapping": {
      "sha256": "09df4e3ef79b501792705237d61eb3cb96fa1566094caf871d81bb723bf9a608",
      "version": "2"
    },
    "spec_id": "spec-6004954a-c881-4523-8e2f-30f3343e9b86"
  },
  "state": "In Progress",
  "task_id": "task-a043a4c8-d965-4227-b581-63c5c8d0aed1",
  "title": "T33 platform-tiny-batch：新用户零障碍启动——#80 注册表路由解耦 + #78 sync duplicate 守卫 + #79 .gitattributes（首轮体验修复）",
  "updated_at": "2026-12-02T03:10:47.507Z",
  "void_reason": null
}
---
# T33 架构批 v2（#80/#78/#79 + #81/#82/#83/#84 delta）任务草稿

> 本文档经 `contract.environment.dependency_files` 声明为 `task-draft.md` 资产，refreeze 时并入权威 task.md 正文。
> **v2 delta 说明**：v1（#80/#78/#79 三件套，spec-6004954a v1 冻结 704f8e49）实现轮已落地平台仓 feature/t33-platform-tiny-batch 工作副本（未提交）；本 v2 按 owner 裁定把 §15 #81/#82/#83/#84 四连条并入同批 refreeze（delta 由 tiny 批升级为架构批），refreeze=全量替换。v1 的 AC-01~07 文字原样保留，唯含内置语义的条款（AC-01 P7）按 operator-note-84 授权改写（§偏差节逐条注明旧→新）；AC-07 人工项增补 #81-#84 走查步（标〔v2 增补〕）；新增 AC-08/09/10。
> 本案为**平台行为变更类任务**（context.py 解析语义再改写 + 读路径零网络化 + 注册表旗标退役 + 页面文案/生命周期面 + 文档/skill 文本面）——每件均给行为锚（非纯文本锚），语义变更类硬闸失效面盘点见 §7（含 v2 delta）。

## 1. 背景与债务口径（逐条 §15 原文锚）

### v1 三件（已冻结已实施，run1 复跑绿=守护面；详见 v1 task-draft §1）

- **#80**（头号）：注册表路由与绑定解耦，--repo 降级为可选便利项（老部署兼容）——v1 已偿还，AC-01 守护。
- **#78**：sync duplicate 守卫收窄（拒绝事件不占 processed）——v1 已偿还，AC-02 守护。
- **#79**：平台仓补 .gitattributes 根治 EOL 漂移——v1 已偿还，AC-03 守护。

### v2 四件（#80 启用后 owner dogfooding 四连实证，逐条 §15 原文锚）

- **#81（注册表克隆每请求 fetch 远端——读路径应为本地零网络，远端对齐降为必要时动作）**：`fetch_integrate` 在读/写两路径的**每个请求**前无条件 `git fetch origin`（aidev/web/context.py 注册表路由 + clones.py:94）——活动项目 state_repo 为 GitHub 远端时（owner novel-assistant 项目实证），每次页面点击 = 一次走企业代理的 HTTPS fetch（实测单次 45-52s/偶尔挂死）；本地路径项目（signet-dev-state）fetch 毫秒级故无感，缺陷被掩盖至今。**owner 裁定口径：拉本地 clone 干活，只有必要时才和远端对齐**。偿还方向（按 owner 口径）：①读路径零网络——直接服务本地克隆现状（容忍短暂滞后），fetch 失败容忍语义保留；②写路径保持写前 fetch+整合强一致（ff 或分叉拒写不回退）；③对齐通道=显式"同步项目"动作（页面/API）+可选周期后台刷新；④读滞后可见性=项目选择器/页面标注"上次同步时间"。
- **#82（活动项目生命周期缺口——内置项目切不回、无"清除活动项目"通道）**：owner 活动项目切到 novel-assistant 后**切不回 signet-dev-state**——①内置项目注册表记录 state_repo=GitHub 远端，未绑定宿主上选它=走 GitHub 克隆路由，被 #81 每请求 fetch 放大至几十秒/挂死（绑定宿主上同 pid 走绑定存储则毫秒级）；②平台无"清除活动项目"通道，切走即被远端项目"粘住"；③页面列表虽含内置项（"内置"徽标+切换按钮），但"切回去也打不开"的体感=不能切换。owner 原话锚：「它当初走的是特殊通道不是作为一个 project 加到 platform 里面的」。偿还方向：①"清除活动项目"动作（页面/API，清除后省略 repo 回退绑定/引导语义）；②未绑定宿主上内置项目解析语义重裁（随 #84 统一矩阵落地）；③读路径零网络落地后，远端项目切换可用性随 #81 一并恢复。**（2026-12-02 owner 裁：并入 T33 refreeze 同批偿还）**
- **#83（项目级页面文案未跟随活动项目——概况页标题写死"signet 平台概况"）**：`render_overview`（aidev/web/pages.py:374）数据面已跟随活动项目（snapshot.project/project_ctx.current 均为活动项目记录），唯 `<h1>` 标题残留单项目时代写死文案——owner 实证：切到 novel-assistant 后概况页标题仍显示"signet 平台概况"。同类风险=其它项目作用域页面的写死品牌文案（空态/副标题/导航）。偿还方向：①概况页标题/副文案模板化取活动项目名；②项目作用域页面文案全面审计（任务/需求/项目详情/空态）；③平台级页面（/guide、登录页）保留 signet 品牌不动。危害级：观感/混淆（数据正确，文案骗人）。（operator-note-83：标题形态授权起草方裁定。）
- **#84（退役"内置项目"概念——内置项就是普通项目，signet-dev-state 只是 nfsnyy 引入的一个 project）**：owner 裁定原文：「内置项目就应该是普通项目，就当我这个用户引入的 project 是 signet 才对。不应该有代码处理逻辑的差异」——`builtin` 类型分叉铺满平台仓（设计时口径 55 处非测试引用/13 源文件；**起草轮复测=57 处/12 文件**，v1 #80 改写新增变量名所致，披露）：codeflow.py 的 code_class 迁移默认与 ship 语义、context.py 的解析矩阵 builtin→绑定存储分支、bootstrap.py/registry.py 的注册表自举、pages/routes 的徽标与启停豁免、requirements 路由等。偿还方向（owner 口径）：①注册表 `builtin` 旗标退役——既有内置记录迁移为普通记录（nfsnyy 把 signet-dev-state 当自引入项目：**注册表单须放开本地路径形态**〔#84 前置〕）；②代码面 builtin 特判全清——resolve_repo 矩阵统一（显式 pid→克隆路由；省略 pid→会话活动项目→无则引导错误；**--repo/SIGNET_STATE_REPO 启动绑定降级为"默认项目指针"部署便利项，无类型语义**，去留裁项）；③codeflow 语义重裁（迁移期处置见裁决项-3）；④页面"内置"徽标/启停豁免清除，全项目同一套生命周期。（operator-note-84 补遗：迁移记录逐字段对账 state_repo=本地路径/code_repo=空/凭证面零需求——本地路径+空 code_repo 无需 state_credential/code_credential，将来换回 GitHub 远端托管同步才挂 PAT，本条作遗留说明；迁移步骤=注册表单放开本地路径→记录改写→builtin 旗标退役→自举改造，每步可回滚。）

## 2. 交付（验收资产）

### 交付①：三件套 v2（task-draft.md + acceptance-card.json + contract.json + mapping.json）

- 10 条 AC（AC-01~06 v1 原样 + AC-01 P7 按 note-84 改写 + AC-07【人工】增补〔v2 增补〕走查步 + AC-08/09/10 v2 新增）；#81/#82/#83/#84 逐条入 AC 文本与行为锚。
- 9 机测案（v1 六案保留 + v2 新增三案：case-no-fetch-on-read / case-active-project-lifecycle / case-builtin-retired），interfaces 显式 null（裁决项-1 推荐豁免，见 §3）、operation_set=null。

### 交付②：净室冻结用例

- `case_t33_common.py`：v1 全部夹具 + v2 增补（清除活动项目/页面会话读写/本地路径注册/GitFetchRecorder fetch 计数器/origin 断连恢复/远端推新提交/平台仓 builtin 字面扫描）。
- 9 个案文件：见 §4 表（v1 六案原样——case-registry-routing-decoupled 仅 P7 注释/docstring 按 note-84 改写、断言零变化，§偏差节注明）。

### 交付③：裁决项清单（§8，等 operator/owner）

### 配套：两态冒烟记录（evidence/）

- run1 基线态（平台仓工作副本=feature/t33-platform-tiny-batch，v1 #80 新码未提交）：v2 目标红案红（case-no-fetch-on-read：R1 读窗口 fetch×2/R2 断连读 fetch×1/R4 同步端点 404/R5 last_sync 缺席/R7 锚缺席；case-active-project-lifecycle：L2 切换读 fetch×1/L4 清除通道 405/L6 H1 写死/L8 锚缺席；case-builtin-retired：B0 builtin=True/B1 repo_path_forbidden/B2 落绑定存储/B4 409×3/B5 徽标在场/B7 57 处/12 文件/B8 锚缺席——逐案 stage=assert 真红），v1 六案绿（守护复跑）——逐案日志 evidence/case-smoke-run1-*.log。
- run2 修后绿态：临时 git worktree（HEAD e7d908d + v1 未提交改动复刻）应用 §6 v2 参考修订（apply_reference_edits.py，60 对 old→new 唯一匹配断言）录得，九案全绿，平台仓工作副本全程零改动（git status 仅既有未跟踪 zip，证据随附）。

## 3. 接口

contract.interfaces 显式 null——v1 面零 schema 变更（沿 v1 §3）；v2 新增**写端点** `POST /api/projects/{pid}/sync`（显式同步动作）与页面路由 `POST /projects/clear`、`POST /projects/{pid}/sync`：按 §15 #38 既定口径「conformance 声明范围只覆盖读端点，写面符合性继续挂行为用例」，写端点不入 interfaces 声明——**裁决项-1 推荐豁免 interfaces/mock 门**；若 owner 裁定须声明，按 T12 范式（端点+方法+授权矩阵+响应 schema）refreeze 补声明。新错误码零新增（git.fetch_failed/repo.no_active_project 均既有码复用）；事件负载零变更（last_sync_at 为注册表记录字段，非事件面）。

## 4. 机测规划（9 案 + task-draft.md）

| case_id | AC | 性质 | 探针要点 | 起草轮实测（run1 基线 / run2 修后） |
|---|---|---|---|---|
| case-registry-routing-decoupled | AC-01 | v1 目标红已偿还/守护（含三守护） | P1 引导性错误 repo.no_active_project；P2 注册旅程步；P3 切换走注册表克隆；P4 省略 repo 建任务落克隆；P5 显式逻辑 id 路由（加强看板含任务）；P6 老部署直用守护；P7 绑定宿主零回退守护〔v2 改写=默认项目指针口径，断言不变〕 | 绿 21.6s / 绿 44.2s |
| case-sync-rejected-resync | AC-02 | v1 目标红已偿还/守护（含两守护） | D1 旧拒绝提案窗口恢复后补收；D2 已受理幂等守护；D3 仍无效重估仍拒守护 | 绿 121.3s / 绿 77.7s（声明 180 内） |
| case-gitattributes-eol | AC-03 | v1 目标红已偿还/守护 | E1 .gitattributes 在场+内容钉；E2 临时克隆 renormalize 干净断言 | 绿 26.8s / 绿 24.3s |
| case-startup-docs-anchors | AC-04 | v1 目标红已偿还/守护 | 失效面文本锚 15 枚（README 中英启动节/CLI 入口节 + 双 skill + /guide 首跑指引）——v2 文本改写保持 v1 锚 token 全在场（§6 各对核对） | 绿 1.3s / 绿 8.7s |
| case-guard-counts | AC-05 | 现行即绿（must-not 守护） | 双 CLI 动词集 23/12 + sigt-reissue 硬拒 --actor + tests 10/13 + 快速层 collect 34 | 绿 5.2s / 绿 4.3s |
| case-quick-layer-green | AC-06 | 现行即绿（回归守护） | 子进程 python -m tests.run quick 整层绿 count=34——v2 改动面（含 tests 三件措辞/签名随行面）零回退 | 绿 81.3s / 绿 77.2s，声明 timeout 600 |
| case-no-fetch-on-read | AC-08 | 目标红/修后绿（含三守护） | R1 三连读窗口零 fetch〔基线红=fetch×2〕；R2 origin 断连读 200 本地现状+零 fetch+单次 <10s〔零 fetch 基线红〕；R3 守护——断连写拒 git.fetch_failed 零半态；R4 显式同步 200+fetch≥1+HEAD 整合新提交〔基线红=404〕；R5 last_sync_at API+「上次同步」页面可见〔基线红=缺席〕；R6 守护——同步后写恢复；R7 同步说明面锚（README 中英+operator skill）〔基线红=缺席〕 | 红 47.2s（stage=assert）/ 绿 45.2s，声明 timeout 120 |
| case-active-project-lifecycle | AC-09 | 目标红/修后绿（含两守护） | L1 切 A 建任务落克隆；L2 断连下切 B+读 200 零 fetch〔基线红=fetch×1〕；L3 看板隔离+切回 A；L4 POST /projects/clear 302/303+清除后 400 repo.no_active_project〔基线红=405 通道缺席〕；L5 守护——清除后再切换可用；L6 概况页 H1 跟随活动项目名〔基线红=写死 "signet 平台概况"〕；L7 守护——/guide、/login 品牌保留；L8 清除说明面锚（/guide+README 中英+双 skill）〔基线红=缺席〕 | 红 27.3s / 绿 21.3s，声明 timeout 120 |
| case-builtin-retired | AC-10 | 目标红/修后绿（含三守护） | B0 自举普通记录无 builtin 键〔基线红=True〕+迁移字段对账（state_repo=本地路径/code_repo=空/凭证零需求，守护）；B1 本地路径注册 200〔基线红=400 repo_path_forbidden〕；B2 显式原内置 pid 走克隆路由〔基线红=落绑定存储〕；B3 守护——默认项目指针省略 repo 落绑定存储；B4 启停/改名豁免清除〔基线红=409×3〕；B5 页面徽标清除〔基线红=在场〕；B6 守护——code_repo 空记录 code_task_context→None；B7 builtin 字面扫描残留 ⊆ 白名单 ≤2〔基线红=57 处/12 文件〕；B8 失效面锚（注册 hint 本地路径/README 中英/operator skill 内置措辞）〔基线红=缺席/在场〕 | 红 11.9s / 绿 53.8s（套跑负载面，单跑 20.1s），声明 timeout 120 |

时长口径（§2.2）：AC-01~AC-05 沿 v1 声明（AC-01=120/AC-02=180/AC-06=600，余缺省 60s 口径内）；v2 新增三案起草轮实测 47.2s/27.3s/11.9s（run1）与 43.9s/17.3s/20.1s（run2 单跑）——AC-08 超 45s 拆案线按 T24 先例声明 timeout_seconds=120，AC-09/AC-10 同档宽松化声明 120（注册/绑定宿主/断连恢复编排面）；最终声明值以 freeze 前复测为准（裁决项-11 沿 v1 口径）。

## 5. 验收字面环境与红态说明

1. SIGNET_BASE_URL=被测服务自引用（字面环境钉名；九案全部 in-proc/子进程，不占 8000、不需常驻活体服务）。
2. SIGNET_STATE_REPO=可弃置状态仓克隆（字面环境钉名；九案均不读状态仓内容——编排真实写案级绑定仓/注册表，origin 挂 bare sink）。
3. SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path + 快速层/CLI 子进程 cwd + 静态锚读取面 + E2 克隆源 + builtin 字面扫描面），禁硬编码绝对路径；run2 指向临时 git worktree（HEAD + v1 未提交改动复刻 + §6 v2 参考修订），平台仓工作副本全程零改动（git status 证据随附）。
4. allowed_env=标准九项 + SIGNET 三件套 + PYTHONUTF8；全部 Python 资产 py_compile。
5. 红态声明（§2.4 纪律）：AC-08/09/10 目标红=现行每请求 fetch/无清除通道/文案写死/builtin 特判即债务本体（stage=assert 真红非 fixture 假绿；run1 逐案留证 evidence/case-smoke-run1-*.log）；v1 六案 run1 复跑绿=守护面；run2 绿态同口径留证 evidence/case-smoke-run2-*.log。
6. 终态 verdict 纪律：ok:true 必带 stage=assert；fixture 前置失败 ok:false+stage=fixture；验收对账先剔除 stage=fixture 型。
7. 分层归类（T26 口径）：AC-01~AC-05、AC-08~AC-10 为静态/轻集成/in-proc 面、AC-06 为快速层整层执行；回归口径=快速层全绿（AC-06 承载）+ 集成层影响面关联子集——v2 影响面=aidev/web/{context,pages,routes_projects,routes_pages,routes_requirements,app}.py + aidev/projects/{clones,registry,bootstrap,__init__}.py + aidev/{codeflow,lifecycle}.py + README×2 + skills/ 两件 + tests/ 三件 + .gitattributes，关联集成案=T17 族（AC-01 P7 承载）/T32 族（AC-02 D2/D3 承载，实现轮按影响面复跑 T32 冻结案 case-enhancement-sync-window，本案不重复承载）；禁无差别"全量回归"。
8. **ship 形态（平台仓改动面 + git 流程裁定 b）**：v2 交付面=v1 十文件 + v2 增量（aidev/projects/{clones,registry,bootstrap,__init__}.py + aidev/web/{routes_projects,routes_pages,routes_requirements,app}.py + aidev/{codeflow,lifecycle}.py + tests/ 三件措辞/签名随行面）；2026-12-02 owner 改裁（裁定 b）：ruleset 保留 + nfsnyy bypass（为 close --ship 机器通道开，按身份放行）既成事实下 feature+PR 的保护已形同虚设，平台仓改动恢复 operator 带外直推 main（verify 后 commit+push 走 bypass 通路）；verify 指纹与 close --ship 衔接同 v1 裁决项-8 口径（bypass 已配并读回验证）；将来出现外部协作者时再设计人机分轨；实现轮期间平台仓工作副本须保持仅本任务改动（在飞互斥）；平台仓代码变更后 8000 常驻实例须重启方可在页面走查见到同步/清除/文案跟随（AC-07 人工走查前置）。
9. 编排副作用声明：AC-08 夹具真实注册项目+origin 断连/恢复+远端推新提交（bare sink 承接）；AC-09 夹具真实注册两项目+origin 断连/恢复；AC-10 夹具真实绑定宿主自举+本地路径注册+启停/改名+建任务（bare sink 承接推送）；案级私有 HOME 注册表+clones 随案即弃；无跨案残留、不碰开发主状态仓与真实 HOME。
10. code_class：本案含平台仓代码面改动——code_class=true，attest 口径=#55（builtin 无 code_repo 豁免 attest，verify results 不携 code 段，携则 verify.code_attestation_unexpected），freeze 后由 operator 簿记补旗标（v1 裁决项-9 沿行）。**#84 落地后该平台自身 attest 豁免语义改按 code_repo 留空判定（裁决项-3 推荐口径），本平台仓任务在迁移期前后均豁免——语义连续。**
11. 基线 HEAD=e7d908d（README PR 已合并）+ v1 #80 未提交改动（feature/t33-platform-tiny-batch 工作副本=v2 起草基线）；8000 常驻实例若运行须为本案 ship 后代码重启（AC-07 人工走查前置）。
12. **c6 追溯闸前置（freeze 硬阻塞，裁决项-7）**：本案任务挂 iteration-3-platform（status=confirmed、判据条目 REQ-1/2/3）——v2 新增 AC-08/09/10 预挂 REQ-4/5/6，c6 闸要求每条 AC 的 reqs 锚点命中判据条目；freeze 前须 owner 完成需求修正案（补三条判据条目并页面逐条确认），条目建议文本见 §8-7。
13. 计数钉（AC-05）：tests/test_skill.py=10、tests/test_operator_skill.py=13 方法计数、快速层 34 案、双 CLI 动词集 operator 23/agent 12——沿用 T32 钉值（本案零增删动词/测试方法；v2 tests 三件为夹具签名随行/措辞面改写，方法计数不破），起草轮实测，freeze 前复测钉入（裁决项-10 沿 v1 口径）。**builtin 字面计数（AC-10）**：基线=57 处/12 文件（派活卡 55/13 为设计时口径，复测披露），目标残留白名单={signet_client/legacy_ship.py:1（T18 冻结案名 docstring 引用）、aidev/projects/registry.py:1（ensure_bound_project 迁移代码引用退役键名本体，pop("builtin") 即退役动作本身）}，总计 ≤2。
14. 裁决项（等 operator/owner，§8）：同步动作形态；--repo 启动绑定去留；codeflow 迁移期口径；既有内置记录迁移形态与步骤；P7 类守护案 v2 新形态；上次同步时间标注位与 AC-07 增补走查步枚举；c6 需求修正案前置；船形/计数钉/timeout/人审账号面沿 v1 口径。

## 6. 参考修订形态与偏差节

> 实现轮参照，非冻结钉名——AC 只钉行为锚，不钉实现措辞全文。apply_reference_edits.py（工作区工具，非冻结资产）含 60 对 old→new 唯一匹配断言（无新建文件），run2 绿态即由其应用于临时 git worktree（HEAD + v1 未提交改动复刻）录得（平台仓工作副本零改动）。

### 参考修订形态（逐文件，v2 delta）

**① aidev/web/context.py（#81 主修 + #84 统一矩阵）**：resolve_repo 读路径零网络化——命中注册表后仅写路径 fetch_integrate(for_write=True)，读请求直接服务本地克隆现状；task_repository 全局检索命中同口径；_project_recent_events 内置特判与读 fetch 一并清除；resolve_repo 的 builtin→绑定存储直返分支退役（显式 pid 一律注册表克隆路由，绑定仓仅作省略 repo 且无活动项目时的默认项目指针）；_pat_target_project/_page_project_context 变量名随行（语义不变）；_require_mutable_project 豁免清除（project.builtin_protected 退役）；_apply_git_credential_events 内置直落绑定仓通道退役（统一克隆通道）。docstring 同步 #81/#84 注记。

**② aidev/web/routes_projects.py（#81 同步端点 + #84 豁免清除）**：新增 `POST /api/projects/{pid}/sync`（本人会话 + ensure_clone + fetch_integrate(for_write=True) 强一致 + note_project_synced 落 last_sync_at）；configure 的内置改绑豁免分支退役（全项目 name 可改/state_repo/code_repo 改绑一律 repo_immutable）；注册端点变量名随行。

**③ aidev/web/routes_pages.py（#82 清除通道 + #81 页面同步）**：新增 `POST /projects/clear`（清会话 active_project，回退绑定/引导语义）与 `POST /projects/{pid}/sync` 页面按钮通道；注册页面变量名随行。

**④ aidev/web/routes_requirements.py（#84）**：PAT 吊销事件的内置分支清除（全项目统一克隆通道）。

**⑤ aidev/projects/registry.py（#84 主修）**：PROJECT_RECORD_KEYS 去 builtin 键；builtin_record/ensure_builtin → bound_project_record/ensure_bound_project（普通记录、启动即迁移既有 builtin 记录〔pop 退役键——白名单残留 1 处即此〕、全注册表无内置旗标）；新增 note_project_synced（last_sync_at 落注册表记录）；is_platform_derived/validate_repo_url 参数改名 bound_project_id；**注册表单放开本地路径**（is_path_form_repo 受理，project.repo_path_forbidden 退役）；search_task_repo 内置跳过清除。

**⑥ aidev/projects/bootstrap.py（#84 前置）**：register_project 签名参数改名随行；新记录不再携 builtin 键；_check_credential_supply 本地路径形态仓零凭据需求（本地既有仓引入免 state_credential/code_credential）。

**⑦ aidev/projects/__init__.py**：重导出面随行（bound_project_record/ensure_bound_project/note_project_synced）。

**⑧ aidev/web/app.py（#84 自举改造）**：启动自检 ensure_builtin → ensure_bound_project（绑定仓登记/核对为普通记录，既有内置记录启动即迁移）。

**⑨ aidev/codeflow.py（裁决项-3 推荐口径）**：task_code_class 旗标缺席迁移默认统一视同 true（原内置视同 false 退役）；code_task_context 闭环判定与内置解耦——code_repo 留空即无推送目标、不成闭环（ship/attest 维持现语义，真 code_repo 推送另立任务）；check_verify_attestation docstring 随行（原内置豁免改按 code_repo 留空判定，语义不变）。

**⑩ aidev/lifecycle.py**：attest 注释随行。

**⑪ aidev/web/pages.py（#82/#83/#84/#81 页面面）**：切换器徽标「（内置）」清除 + 清除活动项目按钮（当前项目在场时）；概况页 H1 与标题取活动项目名（"<name> 概况"，无活动项目且未绑定回退「平台概况」——operator-note-83 授权起草方裁定形态）；当前项目卡去「内置」行；项目详情去「内置」行 + 增「上次同步」行 + 增「同步项目」按钮卡 + 生命周期/配置卡豁免文案清除；项目表格操作位内置分支清除；注册表单 hint 增本地路径形态说明；/guide 首跑卡增本地路径/清除/同步说明（v1 锚 token「注册项目并切换活动项目」保持连续）。

**⑫ README.md / README.en.md（失效面）**：服务启动节增同步/清除/本地路径说明、「（内置项目）」/"(the builtin one)" 措辞清除（改「默认项目指针」无类型语义）；项目页 bullet 增同步项目/清除活动项目/本地路径形态。

**⑬ skills/aidev-operator/SKILL.md / skills/aidev-agent/SKILL.md（失效面）**：operator §3 需求动词钉 repo 条「内置绑定仓」改「默认项目指针（绑定仓）」+ 未绑定宿主条增补（本地路径注册/读零网络/同步项目/清除活动项目）；agent §1.1 --repo 口径条增补（清除活动项目回退/同步动作）。

**⑭ tests/ 三件（夹具随行面，零方法计数变化）**：test_clone_maintenance.py 与 test_git_credential_hygiene.py 的 register_project 调用为位置参数（第 8 参 "project-builtin-fixed"）——签名参数改名后位置语义不变、**零改动**（快速层 34 钉不破）；test_evidence_project_routing.py（集成层）内置措辞注释漂移——语义保持（默认项目指针下省略 repo 证据服务不变），措辞改写入实现轮顺手面（§7 delta-⑤）。

### 偏差节（旧断言/旧文本处置 + v1 改写处逐条注明）

1. **v1 含内置语义条款改写（note-84 授权，旧→新）**：AC-01 P7 守护——旧：「绑定宿主零回退：省略 repo 无活动项目落绑定存储 200、显式路径形态 400 repo.invalid_identifier（T17 语义不动）」→ 新：「绑定宿主零回退：省略 repo 无活动项目落默认项目指针（绑定存储；#84 后 --repo 为无类型语义部署便利项，裁决项-2/-5 推荐形态）200、显式路径形态 400 repo.invalid_identifier（T17 语义不动）」。**断言零变化**（case-registry-routing-decoupled P7 探针仅 docstring/注释改写），v1 其余 AC 文字原样未动。
2. **显式 repo=原内置 pid 的落点变化（#84 偿还语义本体）**：基线=builtin→绑定存储直返（任务落绑定存储 tasks/）；v2=注册表克隆路由（任务落 clones/<pid>/tasks/ 并推送该项目 state_repo）——绑定宿主上"省略 repo（落指针=绑定存储）"与"显式 pid（落克隆）"写向不同仓，属"默认项目指针"推荐口径下的已知张力，随裁决项-2/-4/-5 裁定收敛（若裁定启动绑定退役，省略 repo 亦走活动项目/引导错误，张力自消）。
3. **project.repo_path_forbidden / project.builtin_protected 错误码退役**：两码随 #84 前置与豁免清除失去触发面——grep 全仓零测试引用（起草轮实测），退役披露；repo.invalid_identifier/git.fetch_failed/repo.no_active_project 等既有码语义不动。
4. **T24/REQ-7（AC-08）内置凭据直落绑定仓通道退役**：git_credential.configured 事件全项目统一走克隆通道（原内置项目事件经克隆 push 至其 state_repo）——绑定宿主上原内置项目凭据事件落点由绑定仓直写变为克隆+推送，语义等价（state_repo 指向同一仓时），披露。
5. **codeflow 迁移默认变化（裁决项-3 推荐口径）**：旗标缺席任务 code_class 迁移默认由「内置 false/非内置 true」统一为 true——平台自身任务（code_repo 留空）经 code_task_context→None 守住不成闭环（ship/attest 现语义连续）；真 code_repo 推送另立任务。
6. **run1 AC-08 实测 47.2s 超 45s 拆案线**：读零网络/同步编排面（注册+断连恢复+远端推提交）不可按探针拆（共享夹具编排，拆案只分摊探针不裁全集）——按 T24 先例声明 timeout_seconds=120。
7. **错误消息措辞不钉**：沿 v1 §6-5——AC 只钉错误码与关键指引 token，不钉消息全文；裁决项改码名时锚随 refreeze 调整。
8. **baseline 计数口径披露**：builtin 字面计数派活卡 55 处/13 文件为设计时（v1 实施前）口径，起草轮复测=57 处/12 文件（v1 #80 改写引入 builtin_pid 变量名等净 +2/-1 文件）——AC-10 钉值以起草轮复测为准，freeze 前再复测（裁决项-10 沿行）。
9. **git 流程改裁（RETURN-INSTRUCTION-2，2026-12-02 owner 裁定 b）**：verify_notes 第 8 条、§5-8、§8-8 的「2026-12-01 main 禁直推（ruleset active）、feature 分支→push→PR→合并」旧句 →「恢复 operator 带外直推 main（verify 后 commit+push 走 bypass 通路）」——ruleset 保留 + nfsnyy bypass（为 close --ship 机器通道开，按身份放行）既成事实下 feature+PR 的保护已形同虚设；verify 指纹与 close --ship 衔接同 v1 裁决项-8 口径（bypass 已配并读回验证）；将来出现外部协作者时再设计人机分轨。

## 7. 失效面盘点（硬闸：语义变更类必附；v1 ①~⑨沿行，v2 delta ⑩~⑮新增）

- **①~⑨（v1 沿行）**：README 中英启动节/CLI 入口节（v1 已改写，v2 再增补）、operator skill §3 8000 启动命令（绑定启动命令保留守护）、hints.md「本机部署坐标」8000 启动行（状态仓文本，close 时 operator 按 hints 退役仪式报 owner 确认——v2 口径：该行语义在"默认项目指针"下仍成立，措辞是否补注由 owner 裁）、/guide 首跑指引（v1 已插卡，v2 增补同步/清除/本地路径）、agent skill §1.1（v1 已改写，v2 增补）、server.py --repo help（v1 已对齐）、§15 #78/#79/#80 退役注记（v1 沿行）、T32 冻结案影响面复跑口径（沿行）、tests/helpers.py start_service 依赖面（AC-06 承载）。
- **⑩ 双 skill/README//guide 的同步/清除/注册（本地路径）说明面（v2 新增）**：#81/#82/#84 落地后，README 中英启动节与项目页 bullet、operator skill §3、agent skill §1.1、/guide 首跑卡现状文本对同步动作/清除通道/本地路径注册只字未提（新用户照指南仍不知远端对齐走显式动作）——AC-08 R7/AC-09 L8/AC-10 B8 锚承载改写。
- **⑪ hints「本机部署坐标」节（v2 复核）**：8000 启动行在"默认项目指针"口径下语义仍成立（绑定=便利项）；节内无同步/清除/本地路径面——状态仓文本不入机测面，AC-07〔v2 增补〕⑬人工处置确认。
- **⑫ tests 的 builtin 相关夹具（v2 新增）**：test_clone_maintenance.py（快速层，register_project 第 8 位置参数 "project-builtin-fixed"——签名参数改名后零改动，钉值不破）；test_git_credential_hygiene.py（同形态）；test_evidence_project_routing.py（集成层，test_builtin_task_evidence_without_repo_still_serves 内置措辞注释漂移——语义在默认项目指针下保持，措辞改写顺手面）；tests/ 目录不入 AC-10 字面扫描面（卡面口径=aidev/+signet_client/）。
- **⑬ 页面徽标面（v2 新增）**：切换器「（内置）」徽标、项目表格操作位「内置」、详情页「内置：是」行/「内置项目（平台自身）」生命周期文案/「内置项目不可配置」、概况页当前项目卡「内置」行——AC-10 B5 锚承载清除；注册表单 hint「本地路径」说明——B8 锚承载。
- **⑭ 现网内置记录迁移面（v2 新增，operator-note-84 补遗）**：现网注册表 signet-dev-state 记录（builtin=true、state_repo=GitHub URL）——迁移序=注册表单放开本地路径（本案）→ 记录改写（启动自举迁移：builtin 键移除、state_repo=origin 或绑定仓解析路径；**现网改写为本地路径形态由 operator 按裁决项-4 执行**，每步可回滚：改写前记录快照留存）→ builtin 旗标退役（本案代码面）→ 自举改造（本案）；迁移后逐字段对账 state_repo=本地路径/code_repo=空/凭证面零需求（AC-10 B0 对账锚承载夹具面，现网面 AC-07〔v2 增补〕⑭人工确认）；将来换回 GitHub 远端托管同步才挂 PAT（遗留说明，非本案范围）。
- **⑮ §15 #81/#82/#83/#84 退役注记（v2 新增）**：随 close 由 owner 确认（偿还完成 + 锚形态）；#82 退役注记须含 owner「它当初走的是特殊通道不是作为一个 project 加到 platform 里面的」原话落点、#84 须含「内置项目就应该是普通项目」裁定落点。

## 8. 裁决请求（必列，等 operator/owner）

1. **同步动作形态**：推荐=页面按钮（项目详情页「同步项目」卡 + 切换器侧）+ `POST /api/projects/{pid}/sync` API 端点（本人会话，强一致同写前口径，成功落 last_sync_at）；interfaces/mock 门适用性——**推荐豁免**（§15 #38 既定口径：conformance 声明只覆盖读端点，写面符合性挂行为用例；本案 interfaces 维持显式 null）；若裁定须声明，按 T12 范式 refreeze 补（端点+方法+授权矩阵+响应 schema）。请示确认。
2. **--repo/SIGNET_STATE_REPO 启动绑定去留**：推荐=**保留为"默认项目指针"**（无类型语义部署便利项：省略 repo 且无活动项目时的落点；老部署兼容 #80 精神；P7a/B3 守护锚即此形态）；备选=全清退役（省略 repo 一律活动项目/引导错误——P7a/B3 锚须随 refreeze 改写）。请示确认。
3. **codeflow 迁移期口径**：推荐=signet-dev-state 记录 code_repo 留空，闭环判定与内置解耦（code_repo 留空即不成闭环），ship/attest 维持现语义（旗标缺席迁移默认统一视同 true + 留空守闭环，§6-⑨）；真 code_repo 推送另立任务。请示确认。
4. **既有内置记录迁移形态与步骤**：推荐=**本地路径注册形态**（注册表单放开裸文件系统路径，与 file:// 同等受理；现网记录 state_repo 改写为 signet-dev-state 本地路径——克隆路由毫秒级，#82 陷阱根除）；备选=file:// URL 形态（等价但多一层 URI 包装，不推荐）。迁移步骤（每步可回滚）：①注册表单放开本地路径（本案代码面）→ ②现网记录改写（operator 执行：builtin 键移除、state_repo=本地路径、code_repo 留空、凭证面零需求；改写前快照留存可回滚）→ ③builtin 旗标退役（本案代码面，启动自举幂等迁移兜底）→ ④自举改造（本案）。请示确认形态与现网改写执行人/时点。
5. **P7 类守护案 v2 新形态**：推荐=**默认项目指针口径下的等价守护**（P7a 省略 repo 无活动项目落绑定存储 200、P7b 显式路径形态 400 repo.invalid_identifier——断言与 v1 全同，仅措辞/注释改写，§偏差节-1 已注明）；显式原内置 pid 走克隆路由的新守护由 AC-10 B2 承载。请示确认。
6. **"上次同步时间"标注位**：推荐=**项目详情页「上次同步」行 + API last_sync_at 字段**（切换器面窄、时间戳拥挤，切换器标注留实现轮可选增强）；AC-07 增补走查步枚举=⑦同步动作实走查/⑧清除活动项目实走查/⑨文案跟随实走查/⑩本地路径注册实走查/⑪内置徽标启停豁免清除实走查/⑫标注位确认/⑬v2 失效面处置确认/⑭现网迁移演练确认（AC-07〔v2 增补〕全文）。请示确认。
7. **c6 追溯闸前置（freeze 硬阻塞，最优先）**：本案任务挂 iteration-3-platform（status=confirmed、判据条目 REQ-1/2/3）——v2 新增 AC-08/09/10 预挂 REQ-4/5/6，c6 闸要求锚点命中判据条目，现状 refreeze 必被拒。**推荐**：owner 做需求修正案——补三条判据条目并页面逐条确认（建议文本：REQ-4=#81 读路径零网络〔读端点零 git fetch、写前对齐强一致不回退、显式同步项目动作、上次同步时间可见〕；REQ-5=#82+#83 活动项目生命周期完备性〔清除活动项目通道、切换可用性全恢复、项目作用域页面文案跟随活动项目、平台级页面品牌保留〕；REQ-6=#84 内置概念退役〔既有内置记录迁移普通记录、注册表单放开本地路径、builtin 特判清零、--repo 降级为默认项目指针、codeflow 迁移期口径〕）；本案 AC 锚已按 REQ-4/5/6 预挂（AC-08→REQ-4、AC-09→REQ-5、AC-10→REQ-6）。**备选**：改挂其它 confirmed 需求（无现成承载者，不推荐）；或 owner 裁定 c6 闸对本案豁免（破闸例，不推荐）。
8. **沿 v1 裁决口径确认**：ship 形态（2026-12-02 owner 改裁=裁定 b：恢复 operator 带外直推 main、verify 后 commit+push 走 bypass 通路，verify 指纹与 close --ship 衔接同 v1 裁决项-8 口径——**已裁披露**，非待裁项）；code_class/attest（v1 裁决项-9 沿行 + §5-10 迁移期语义连续说明）；计数钉 13/10/34+23/12（v1 裁决项-10 沿行，v2 tests 三件零方法计数变化）；timeout 声明值（AC-08/09/10=120，§4 实测依据）；人审账号面（verifier≠confirmed_by≠agent-t33，confirmed_by=owner 本人，#73 沿行）。
9. 本案歧义一律 refreeze 通道，不口头裁定（#24 合规）。
