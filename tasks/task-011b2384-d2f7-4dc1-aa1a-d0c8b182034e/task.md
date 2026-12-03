---
{
  "created_at": "2026-12-03T01:13:28.447Z",
  "lease": {
    "claimed_at": "2026-12-03T03:17:16.032Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-12-04T03:21:16.985Z",
    "proposal_id": "proposal-6f48b055-83b3-46c9-9ffb-c4e216052911"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "iteration-3-platform",
  "spec_id": "spec-84e0ad77-b866-4a31-8c68-1a2997b7aa2a",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "9fbd16ca14fd3a2f515ab0294fc4c385def60958874be5656ae89aea3dd7cd34",
      "version": "2"
    },
    "contract": {
      "sha256": "32948a655dc0e2dbdf7c12177ad966cd24bb206ab3c1f52184921ba9f2fd7535",
      "version": "2"
    },
    "mapping": {
      "sha256": "544a63c7f6708cf5eefb4663635af2b958f6c2b8dd526c79268f630cb5c45d76",
      "version": "2"
    },
    "spec_id": "spec-84e0ad77-b866-4a31-8c68-1a2997b7aa2a"
  },
  "state": "In Progress",
  "task_id": "task-011b2384-d2f7-4dc1-aa1a-d0c8b182034e",
  "title": "远程纯令牌部署写路径端到端修复（REQ-11）【承接 Void 任务 task-8aeaa574 审计链：起草轮 v2 三件套与十项裁决修订已完成，因 operator 误用 reject--category input 致旧实体 Void，本实体直接复用其交付物】",
  "updated_at": "2026-12-03T03:21:17.011Z",
  "void_reason": null
}
---
# T36 远程纯令牌部署写路径端到端修复（REQ-11）任务草稿（起草轮 v2——裁决落地修订，owner 2026-12-03「按建议」全裁，rework-rulings.md）

> 承接注明：本任务 task-011b2384（spec-84e0ad77）承接 Void 实体 task-8aeaa574（spec-33988794）审计链——旧实体因 operator 误用 `reject --category input`（Void 终态，状态机无回路）作废，十项裁决修订已于旧实体完成，本实体全文沿用其 v2 交付物（仅替换任务标识）。旧实体保留作审计。

- task_id: task-011b2384-d2f7-4dc1-aa1a-d0c8b182034e / spec-84e0ad77（Draft）
- 需求锚：iteration-3-platform / REQ-11（confirmed，状态仓 f591593）
- 基线：平台仓 main `100b800`（工作树零改动，未跟踪件 `signet-client-v1.0.0.zip` 为本任务外既有物，不动）
- 派活卡：`workspaces/t36-init/dispatch-card.md`（六判据点 + 同族审计表 + 5 建议裁决项）

## 1. 背景与债务口径

REQ-11（P0）：api-remote-ready 声明落地后，写动词链路从未在纯令牌远程部署下端到端验证——读路径全正常，写路径 submit/status/enhancement/续租整体不可用，首个真实业务任务 task-fb97a80a 在 In Progress 死锁无合法出口。owner 2026-12-03 裁定「拒绝全部绕行方案，这是平台漏点应修平台」。F-01~F-05/E-01/E-03 同根因族：

- 写端点项目解析只回退「会话活动项目」单通道，不消费 sigt.repo / 显式 repo 参数（F-01/F-02/F-03）；
- claim --handoff 落地步与接管步解析口径不一致（F-04 假失败）；
- operator 面零租约管理动词（E-03）；
- docs 端点仅认会话活动项目（E-01）。

## 2. 交付（验收资产）

### 交付①：三件套（task-draft.md + acceptance-card.json + contract.json + mapping.json）
本目录四件即草案；十项裁决已全裁落地（§9，rework-rulings.md），冻结前实现轮补用例资产哈希与 interfaces 段。

### 交付②：净室冻结用例（实现轮 authoring 已完成，2026-12-03 authoring 轮）
case-write-endpoint-repo-resolution / case-no-client-fs-path / case-claim-handoff-semantics / case-operator-lease-verbs / case-docs-repo-param / case-remote-sigt-e2e-writepath / case-regression-guard / case-quick-layer-green + 公共夹具 case_t36_common.py——8 案 + 夹具已按 §4 表逐案 authoring 落地（本目录）。

**红态自验记录**（基线 100b800 工作树零改动，SIGNET_PLATFORM_REPO=平台仓，逐案实跑，证据=evidence/authoring-redstate.log）：

| 案 | 预判 | 实测 | 红面/绿面摘要 |
|---|---|---|---|
| case-write-endpoint-repo-resolution | 红 | **红**（stage=assert，80.7s；收紧 collab_answers 探针后复跑 219.3s 高负载） | submission/blocks/status=repo.no_active_project；enhancements/collaborations/collab_answers=workspace 必填校验拒；N1 显式 pid 404 task.not_found vs 省略 200 分裂实证 |
| case-no-client-fs-path | 红 | **红**（stage=assert，97.0s） | B1/B3/B4/B5 携不存在客户端路径 workspace 字段全部服务端 FileNotFoundError 族 500（internal.error） |
| case-claim-handoff-semantics | 部分红 | **红**（stage=assert，43.3s） | F-04：claim --handoff 接管步 repo.no_active_project 假失败、落地步未执行；F-05 续期被 F-04 阻断（服务端分支本身在，CLI 面不可达） |
| case-operator-lease-verbs | 红 | **红**（stage=assert，131.1s） | release-lease/renew-lease 动词缺席（exit 2）+ POST /api/tasks/{id}/lease 404 |
| case-docs-repo-param | 红 | **红**（stage=assert，46.3s） | doc-get/doc-put 显式 repo=repo.no_active_project（硬编码 None）；PAT=authz.pat_scope_denied 403 |
| case-remote-sigt-e2e-writepath | 红 | **红**（stage=assert，90.0s） | 编排前缀（注册/建任务/freeze/权威 claim 铸票）全绿=夹具健康；被验链 claim --handoff 起 repo.no_active_project 全链断（F-01） |
| case-regression-guard | 绿 | **绿**（stage=assert，80.0s） | 计数钉 10/13/34 + 动词两态钉（23 钉现行）+ 正面参照/拒绝面/门禁族/读矩阵/双轨静态锚全绿 |
| case-quick-layer-green | 绿 | **绿**（stage=assert，117.6s，并行负载下） | 快速层 34 案 exit 0 + ok:true + count=34 |

红绿与 §4 表逐案相符（6 红皆 stage=assert 真红、零 stage=fixture 假红；2 绿守护在位）。
**超时定稿**（#41：实测超 60s 缺省口径者声明 timeout_seconds）：AC-01=300（实测 80.7s/高负载复跑 219.3s）、AC-02=240（97.0s）、AC-03=120（43.3s）、AC-04=240（131.1s）、AC-05=180（46.3s）、AC-06=300（90.0s，起草轮已声明）、AC-07=240（80.0s）、AC-08=600（117.6s，起草轮已声明）——声明值按实测×负载余量取档（复跑实证同案负载波动可达 2.7×）。
**AC-07 动词钉两态说明**：裁定-8 钉值 25/12/34 中 operator 25 钉以「23 钉（AC-04 债务落地前）∪ 25 钉（落地后，恰多 release-lease/renew-lease）」两态实现——基线绿与落地后绿兼得，其余任何动词漂移即红；release-lease/renew-lease 的在场性由 AC-04 案强制。

### 交付③：同族审计核实表（§7，派活卡 A/B/C 逐条核实 + 新发现）

### 交付④：基线冒烟证据（evidence/）
baseline-count-pins.log（计数钉复核）+ baseline-quick.log（快速层整层）。

## 3. 接口

interface_class = **true**（裁定-6 确认；新增/变更端点与请求面：写端点 repo 参数面、docs 端点 repo 参数、operator 租约动词新端点）——freeze 时 contract 必须携带非空 interfaces 段（c2.interfaces_missing 门）。interfaces 段随实现轮端点定稿补齐，freeze 前对账。

受影响端点清单（解析面变更，形态以实现轮为准）：
- POST /api/tasks/{id}/submission（+repo Form 字段 / sigt.repo 消费）
- POST /api/tasks/{id}/blocks（multipart+json 双形态同上）
- POST /api/tasks/{id}/enhancements、/api/tasks/{id}/collaborations、/api/collaborations/{mid}/answers（+repo 权威通道）
- GET /api/tasks/{id}/status（+repo 查询参数，去 workspace 服务端读取）
- GET/PUT /api/docs/{name}（+repo 参数；凭据面=裁定-5：user 凭据族〔交互 Bearer + PAT〕，doc-put 不给 sigt）
- operator 租约救济动词（裁定-4 定稿）：CLI 双动词 release-lease / renew-lease + 服务端单端点动作体 POST /api/tasks/{id}/lease
- claims（既有 body.repo 通道不动，作正面参照）

## 4. 机测规划（8 案 + case_t36_common.py）

| 案 | AC | 内容 | 红绿预判 | 时长 |
|---|---|---|---|---|
| case-write-endpoint-repo-resolution | AC-01 | in-proc：无活动项目+无绑定会话，sigt 携 repo 声明打 submission/blocks/enhancements/collaborations/status 各写端点，断言按定稿优先级（显式 repo > sigt.repo > 活动项目 > 绑定默认，裁定-2）解析成功；N1 同根修探针（显式 repo=绑定仓 pid 与省略口径一致，裁定-7） | 基线红（repo.no_active_project / 仅 workspace 通道 / N1 分裂） | ≤45s |
| case-no-client-fs-path | AC-02 | 静态锚+行为探针：绑定/注册表部署下写端点服务端代码面不再以请求 workspace 字段读文件系统（裁定-1 双轨：未绑定老部署保留本地通道）；携不存在客户端路径的 workspace 字段请求不触发服务端 FileNotFoundError | 基线红 | ≤45s |
| case-claim-handoff-semantics | AC-03 | claim --handoff 全链：接管步与落地步（资产拉取）项目解析口径一致（F-04）；同 actor 持 sigt 重 claim 幂等续期落 lease.renewed、expires_at 顺延（F-05；基线服务端分支已在，CLI 落地步为红面） | 部分基线红 | ≤45s |
| case-operator-lease-verbs | AC-04 | operator 租约救济动词（裁定-4 定稿）：CLI release-lease/renew-lease + POST /api/tasks/{id}/lease 动作体——Bearer 会话对 In Progress 任务释放（lease.released）/续期（lease.renewed、顺延 24h），越权/无租约拒止 | 基线红（动词与端点不存在） | ≤45s |
| case-docs-repo-param | AC-05 | doc-get/doc-put/norms 显式 repo 参数：Bearer 令牌会话（非 cookie）携 repo 可用；省略回退现行语义 | 基线红（E-01） | ≤45s |
| case-remote-sigt-e2e-writepath | AC-06 | 远程纯令牌端到端：净室起被测服务（无绑定默认仓、无会话活动项目形态）+ 注册表项目 + 权威 claim 铸票 → sigt claim --handoff → status → enhancement → submit 全链绿；防回归主案 | 基线红（F-01 链） | 声明 timeout_seconds=300（编排类，实测后修正） |
| case-regression-guard | AC-07 | must-not 守护：计数钉（裁定-8）skill 10/13 + quick 34 + CLI 25/12（release-lease/renew-lease 入列后钉值）+ claims/requirements/lifecycle 正面参照面解析行为零回退 + `_verify_sigt_project` 拒绝面零回退 | 现行即绿守护 | ≤45s |
| case-quick-layer-green | AC-08 | python -m tests.run quick 整层退出 0 + ok:true + count=34 | 现行即绿守护 | 声明 600 |

时长纪律（§2.2）：除两整层/编排案外均按缺省 60s 口径设计；e2e 案若实测 >45s 拆案或声明 timeout（编排类整链先例=T24/T26）。冻结纪律（§2.4）：fixture 失败 ok:false+stage=fixture；ok:true 仅 stage=assert；#41/#53/#87/#93 全遵（argv[0]="python" 跨 OS 注记入 contract）。

## 5. 验收字面环境与红态说明

- SIGNET_PLATFORM_REPO=平台仓工作副本（夹具 sys.path/子进程 cwd/静态锚读取面），禁硬编码绝对路径。
- SIGNET_STATE_REPO=可弃置状态仓克隆（e2e 案编排真实建号/建任务/写账本）。
- SIGNET_BASE_URL=被测服务自引用（e2e 案净室自起实例，端口 8124+ 段，不占用 8000；收尾按端口杀净）。
- allowed_env：按执行宿主 OS 取标准集（#87/T34）——Windows 宿主=9 项+SIGNET 三件套+PYTHONUTF8；Linux 宿主重声明 6 项（refreeze 通道）。
- 红态声明：AC-01/02/03(落地步)/04/05/06 基线红=债务本体（stage=assert 真红）；AC-03(续期分支)/07/08 现行即绿守护面。
- 回归口径（§2.3）：快速层全绿 + 集成层影响面关联子集（影响面=aidev/web/{routes_tasks,routes_core,routes_lifecycle,context}.py + aidev/service/claims.py + signet_client/{projection,requests,cli}.py；关联集成面实现轮按 delta 点名）；禁无差别「全量回归」。备注（裁定-10）：集成层现行 41 案/13 模块仅参考记录。

## 6. 参考修订形态（实现轮方向，起草轮不改实现代码）

- 解析助手：task_repository 增 sigt.repo 消费（优先级=裁定-2 定稿），submission/blocks 直通点（routes_tasks.py:232/259/274）传入；enhancements/collaborations/collab_answers 增权威远程通道（与 claims 同构 body.repo + sigt.repo）。
- workspace 通道：按裁定-1 双轨（未绑定部署保留本地通道，绑定/注册表部署一律权威通道）；服务端读客户端路径点（§7 B 族）逐点收口；B7 sync workspace_paths 远程化另立（§15 #100）。
- claim 落地步：projection.py handoff_claim 资产拉取携 sigt.repo（或任务包响应内嵌资产字节），消除 F-04 两口径。
- operator 动词：按裁定-4 形态新增（release-lease/renew-lease + POST /api/tasks/{id}/lease）；服务端端点 + signet_client 注册 + operator skill 动词表同步。
- docs：resolve_repo 增显式 repo 形参（routes_core.py:172/191），凭据面按裁定-5（user 凭据族，doc-put 不给 sigt）。

## 7. 同族审计核实表（基线 100b800 逐条核实，起草轮实证）

### A 族·项目解析缺口
| 条目 | 卡面锚 | 核实结果 |
|---|---|---|
| A1 | routes_tasks.py:232 submission 直通 None | **属实**（:232 `task_repository(..., None, for_write=True)`；:233 `_verify_sigt_project` 仅事后校验不参解析，context.py:356 确认） |
| A2 | :259/:274 blocks 直通同形态 | **属实**（multipart :259、json :274 双通道均 None） |
| A3 | :278-280 enhancements 仅 workspace 通道 | **属实**（`require_workspace_lease(body.workspace,...)` 唯一通道，无 repo/sigt 权威通道） |
| A4 | :283-292 collaborations/collab_answers 同 A3 | **属实**（均 workspace-only） |
| A5 | routes_core.py:172/191 doc_get/doc_put 硬编码 None | **属实**（`resolve_repo(..., None, ...)`；且 `require_user_context` 门禁，sigt/PAT 不可用——E-01 同体） |
| A6 | requirements :160/:51/:111 None | **属实**（backlog_merge :160、project snapshot :51、pat revoke :111；低危同族） |
| A7 | :307 init_task 派生校验 None | **属实**（:307 `validate_requirement_derive(resolve_repo(app_ctx, None), ...)`，仅 cookie 会话路径触发，低危） |
| 正面参照 | claims :133/139/151、requirements create/update/submit、lifecycle init :52 接受 body.repo | **属实**（逐点核对无误） |

### B 族·服务端读客户端 workspace 路径
| 条目 | 卡面锚 | 核实结果 |
|---|---|---|
| B1 | :90-94 status?workspace | **属实**（`status(workspace)` 服务端直读） |
| B2 | :127-130 claims body.workspace | **属实**（`claim(workspace,...)` 本地通道） |
| B3 | :221-224 submission form workspace | **属实**（`require_workspace_lease`+`stage_workspace_evidence` 服务端读写客户端路径；本地同机主通道，去留=裁定-1：未绑定部署保留） |
| B4 | :255-257/:271-273 blocks workspace | **属实**（双形态同体） |
| B5 | enhancements/collaborations/collab_answers | **属实**（与 A3/A4 同体） |
| B6 | lifecycle freeze :58 / refreeze :94 Form workspace | **属实**（workspace 直传 freeze_task/refreeze_task） |
| B7 | :138-194 sync workspace_paths | **属实**（multipart/json 双形态收 workspace 路径清单传 synchronize_uploaded；注释自承「workspace 仅保留为 collab 经典通道」；远程化另立=§15 #100，不进本任务范围） |
| B8 | reject :272 / adjudicate :296 body.workspace | **属实** |

### C 族·租约语义
| 条目 | 卡面锚 | 核实结果 |
|---|---|---|
| C1 F-05 | claim_with_sigt 重 claim 不落 lease.renewed | **基线未复现**：服务端续期分支在场（claims.py:192-206），本任务入场重 claim 实测落 `lease.renewed`（events.jsonl：task.claimed 00:48:06 obo=agent-t36 → lease.renewed，expires_at 顺延 00:48→00:57+24h）。F-05 现场疑为旧码实例（hints「常驻实例代码漂移」同族）或经 F-04 假失败路径的观感；实现轮 e2e 案将钉死该语义防回归 |
| C2 E-03 | operator 零租约管理动词 | **属实**（signet_client 全仓 grep 无 lease 动词；operator CLI 23 动词无 release/renew；In Progress 任务除 sigt 持有者外无救济通道） |

### 新发现（本起草轮补录）
- N1：`aidev-agent.py log --repo project-e26e57cf-...（=绑定仓自身 project_id）` 报 `task.not_found`，而省略 repo 走绑定存储正常——显式 pid 一律走注册表克隆路由（#84），绑定仓未注册/克隆滞后时显式与省略两口径分裂。A 族同根（解析口径不统一）新实证——裁定-7：并入 AC-01 守护面同根修，不另立 enhancement。
- N2：F-04 机理定位——projection.py `handoff_claim` 落地步 `_land_package_files` 资产拉取（:146-147）repo=None（sigt 通道不带 repo 查询参数），纯令牌部署下资产端点落「会话活动项目」单通道即 repo.no_active_project——接管步（claims，服务端按注册表全局定位）成功而落地步假失败的口径分裂点，与卡面 F-04 描述互证。

## 8. 失效面盘点（语义变更类硬闸）

① aidev-agent SKILL.md：动词表/§1.1 凭票零登录段——写端点 repo 解析语义落地后，「省略 repo 落会话活动项目」表述须补 sigt.repo 优先口径；② aidev-operator SKILL.md：动词表增 release-lease/renew-lease（裁定-4 形态，动词集 23→25）；③ 三件套编写规范：无涉；④ hints.md 本机部署坐标节：8000 常驻口径不受扰；⑤ dispatch-card 模板：派活卡「续期分支应落 lease.renewed」表述与 C1 核实结果对齐（已属实现状）；⑥ README 双语的 API 面描述（如有写端点解析表述，实现轮 grep 复核）；⑦ tests 基线：workspace 通道按裁定-1 双轨保留（未绑定部署面），绑定部署下消费该通道的既有测试须适配权威通道——实现轮先 grep 冻结件钉名与 tests 消费面再定改法；⑧ 历史冻结案：T15/T22 系编排案走 workspace 通道者，双轨保留面下复跑面不受影响（裁定-1 口径），实现轮复核确认。

## 9. 裁定落地记录（原裁决请求十项，owner 2026-12-03「按建议」全裁，rework-rulings.md）

1. **workspace 通道去留 → 已裁**：未绑定部署保留双轨（老部署兼容），绑定/注册表部署一律权威通道；B7 sync workspace_paths 远程化**另立**（已登记 §15 #100，不进本任务范围）。AC-02 已按此收口。
2. **解析优先级 → 已定稿**：显式 repo 参数 > sigt.repo > 会话活动项目 > 绑定默认。AC-01 按此断言。
3. **页面 routes_pages.py 全族 None 硬编码 → 已裁豁免**（页面有活动项目切换器），卡面明确不入修复面（AC-01 豁免条款）。
4. **operator 租约动词形态 → 已定稿**：CLI 双动词 release-lease / renew-lease + 服务端单端点动作体 POST /api/tasks/{id}/lease；释放落 lease.released、续期落 lease.renewed。AC-04 按此断言。
5. **docs 端点凭据面 → 已定稿**：doc-get/doc-put 放开 user 凭据族（交互 Bearer + PAT），doc-put 不给 sigt；norms 端点同族核对入实现轮。AC-05 按此断言。
6. **interfaces 声明 → 已确认**：interface_class=true；interfaces 段实现轮端点定稿后补齐，freeze 前对账（c2 门）。§3 已按此定稿。
7. **N1 归属 → 已裁**：并入 AC-01 守护面同根修，不另立 enhancement。
8. **计数钉 → 已裁修订**：operator CLI 动词集 23→25（release-lease/renew-lease），AC-07 钉值=25/12/34（operator/agent/quick），其余不动。
9. **人审账号面 → 已定稿**：confirmed_by=owner 本人（nfsnyy），verifier=operator。AC-09 已按此写。
10. **基线口径 → 已裁**：集成层 41 案仅参考记录，已写入 §5 备注。

## 10. 偏差节（起草轮核实校正）

- 偏差-1（C1/F-05）：卡面「续期分支应落 lease.renewed——若发现未落如实记 deviations」——实测**已落**（§7 C1 证据），F-05 在基线 100b800 该路径不成立；实现轮以 e2e 案钉死防回归，不修无病灶代码。
- 偏差-2（计数钉）：卡面「集成 23 / 12」表述歧义——实核为双 CLI 动词集 23/12（T35 卡面同源口径），非集成层案数；集成层现行 41 案，如实记录。
- 偏差-3：claim 输出 task.md 投影 lease.claimed_by=nfsnyy（签发人）而非执行者标签——归因语义=actor 签发人/obo 执行者（REQ-10 裁定口径），非缺陷，记此防后续误读。
