---
{
  "created_at": "2026-11-16T08:50:06.732Z",
  "interface_class": true,
  "lease": {
    "claimed_at": "2026-11-17T02:10:18.975Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-18T02:10:18.975Z",
    "proposal_id": "proposal-ed31387c-b8de-4e5c-a7ff-a3d671308466"
  },
  "owner": "nfsnyy",
  "req_items": [
    "REQ-1",
    "REQ-2",
    "REQ-3",
    "REQ-4",
    "REQ-5"
  ],
  "requirement": "api-remote-ready",
  "spec_id": "spec-0a2a49a9-b490-4171-8f78-30c5bf98e9da",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "880173d5938bb4bc5a6689109bc2a4e7545d90733077dea5e4d2c7a0047be10a",
      "version": "1"
    },
    "contract": {
      "sha256": "e40f9c9db7826ee36d62ad4a678c018238d3c03647184c538b98bad7fbf55c40",
      "version": "1"
    },
    "mapping": {
      "sha256": "01f9357a05755514d21067411a6bc089b3e87df6cdca72c84a458f9e7f3e7c7d",
      "version": "1"
    },
    "spec_id": "spec-0a2a49a9-b490-4171-8f78-30c5bf98e9da"
  },
  "state": "In Progress",
  "task_id": "task-34a4df69-7329-4e15-9e7c-9db27c8ecc5e",
  "title": "T16 api-remote-ready：repo 逻辑化、内容上传、投影拉取（CLI 与服务解耦）",
  "updated_at": "2026-11-17T02:10:18.975Z"
}
---
# T16 api-remote-ready 任务说明（起草草案，随 freeze 吞并进账本正文）

> 本文档经 contract.environment.dependency_files 声明为 task-draft.md 资产，freeze 时按 REQ-1 吞并机制
> 并入权威 task.md 正文（替换"待补充"占位）。变更面清单是本文档核心，实现会话以此 + 冻结三件套为准绳。

## 1. 需求与目标形态

需求 api-remote-ready（confirmed，REQ-1~5）：CLI  verb 早已全部走 HTTP，但 operator 侧动词的参数仍是
"路径透传"——`--repo` / `--workspace` / 三件套文件按服务端本地文件系统路径解析。单机成立、跨机全断。

目标形态（验收后）：

- 任何一台机器上的 CLI（operator/agent）对远端平台完成全部动词操作，不依赖共享文件系统；
- 服务端只接触自己的存储配置（SIGNET_STATE_REPO 绑定），不接触 client 的文件系统路径；
- agent 侧既有远程链路（任务包/submit 直回流/资产下载/sigt）零回退。

## 2. 变更面清单（端点 × 变更点）

图例：【ID】=repo 逻辑 id 化（REQ-1）；【UP】=内容上传/摘要校验（REQ-2）；【PR】=投影客户端拉取（REQ-3）。

| 端点 | 现行形态 | 变更后形态 |
|---|---|---|
| GET /api/tasks/{task_id}/events | 查询参数 repo=文件系统路径（resolve_repo 原样采用） | 【ID】repo 仅接受逻辑 id（绑定仓 project_id）或省略；路径形态 → 400 repo.invalid_identifier；未知逻辑 id → 404 repo.not_found |
| GET /api/inbox | 查询参数 repo=路径 | 【ID】同上 |
| POST /api/repositories | body.repo=路径（初始化该路径） | 【ID】目标=服务端绑定存储；repo 字段若携带仅接受逻辑 id（路径形态 400）；返回 project_id 即逻辑 id；重复初始化 → repository.already_initialized（现行语义保留） |
| POST /api/tasks（init-task） | body.repo=路径 + body.workspace=服务端创建工作区 | 【ID】repo 逻辑 id/省略；【PR】服务端不再创建/写工作区；workspace 参数移除；工作区由客户端经任务包拉取自行落地（复用 claim --handoff 落地模式） |
| POST /api/tasks/{task_id}/freeze | multipart 三件套上传（已有）+ form workspace/repo 服务端写回工作区 | 【ID】repo 逻辑 id/省略；【UP】新增 card_sha256/contract_sha256/mapping_sha256 随件摘要 + asset_manifest 演进为 [{"path","sha256"}]（旧字符串列表 → c3.invalid_fixture），摘要不符 → c3.content_hash_mismatch 整次拒绝零副作用；【PR】workspace 参数语义移除（携带亦不影响、不读不写不报错） |
| POST /api/tasks/{task_id}/refreeze | 同 freeze + reason | 同 freeze 全部 + reason 必填（现行） |
| POST /api/vetoes（propose） | multipart 三件套 + asset_manifest 字符串列表 | 【ID】【UP】同 freeze（摘要与清单形态一致） |
| POST /api/sync | body {repo, workspace[路径], actor, push}；服务端读各工作区 outbox 提案 + 写回投影 | 【ID】repo 逻辑 id/省略；【PR】改内容上传：body {repo?, actor, push, proposals[]}（proposals 必填，缺失 → 400 request.invalid）；submit 类提案的证据字节随 multipart 文件上传（按文件名匹配提案引用），服务端不按任何 client 路径读证据；workspace 参数移除；投影写回整体删除（客户端拉取） |
| POST /api/tasks/{task_id}/verify | form repo=路径 | 【ID】repo 逻辑 id/省略；其余现行（含 --execute 净室、conformance 阶段） |
| POST /api/tasks/{task_id}/reject | body repo=路径 + workspace 触发 refresh_workspace 写回 | 【ID】repo 逻辑 id/省略；【PR】workspace 参数语义移除、写回删除 |
| POST /api/tasks/{task_id}/adjudication | 同 reject | 【ID】【PR】同 reject |
| POST /api/tasks/{task_id}/close | body repo=路径 | 【ID】repo 逻辑 id/省略；ship 语义（--ship 本机副作用）现行保留 |
| POST /api/tasks/{task_id}/ship | body repo=路径 | 【ID】repo 逻辑 id/省略 |
| POST /api/tasks/{task_id}/void | body repo=路径 | 【ID】repo 逻辑 id/省略 |

服务端解析次序（新 resolve_repo）：① 请求未带 repo → 绑定存储（SIGNET_STATE_REPO，未绑定 → git.not_repository
现行错误）；② repo 呈路径形态（盘符/根/父引用/分隔符特征）→ 400 repo.invalid_identifier（零副作用）；
③ repo ≠ 绑定仓 project_id → 404 repo.not_found（零副作用）；④ 命中 → 绑定存储。

## 3. 投影客户端拉取（REQ-3）落地形态

- 服务端删除全部 client 工作区写面：specs.py freeze/refreeze 写回、service.py synchronize 的
  refresh_workspace、lifecycle.py reject/adjudicate 的 workspace 刷新（result 中的 workspace_refreshed 键一并消失）。
- CLI 侧（signet_client.py）：freeze/refreeze/sync/init-task 成功后自动经 GET /api/tasks/{task_id}/package
  拉取任务包并把 task.md/AGENTS.md/contract 资产自行落盘本地 --workspace 目录（该参数从此纯客户端本地使用，
  不出网；land_handoff_workspace 复用）。
- sync CLI 侧：读本地各工作区 outbox/*.json 组装 proposals + 证据文件上传；响应后按受影响任务拉取投影落盘。

## 4. 冻结用例资产路径去耦合（REQ-2 自指闭环）

- 用例运行器 env 注入机制现行已备（runner.clean_environment 按 allowed_env 从服务端进程环境取值，
  SIGNET_PLATFORM_REPO 在标准清单内）——本任务验收其端到端生效。
- 本任务（T16）自身冻结用例资产一律按目标形态编写：sys.path 从 os.environ["SIGNET_PLATFORM_REPO"]
  取值定位被测平台仓，零硬编码绝对路径。**起草态这些用例为红（被测行为未实现），红即规格目标；
  实现完成后由本任务 verify --execute 跑绿。** 存量冻结件（T0–T14）逐文件路径改造不在本任务范围，
  另立小任务（本机 PLATFORM 路径与旧硬编码路径一致，存量件本机运行不受影响）。

## 5. 冻结件完整性运行期校验（债务 #34 并入，11-13 用户拍板随本任务验收）

- claim（编排 POST claims 与 sigt 接管两通道）与 verify --execute 在业务执行前重算
  specs/{spec_id}/{v}/ 全部钉扎文件字节 sha256 对 spec_pin；
- 任一不符 → 拒绝，错误码 c7.spec_tampered，并落 specification.tamper_detected 安全事件，
  payload 恰含五键：spec_id / version / file / expected / actual；
- 未篡改任务不受影响（无误报）；校验先于冻结用例执行（篡改件不进入净室）。

## 6. 机测用例规划（11 案，全部目标形态、起草红/实现绿；回归两案现行即绿）

| case_id | 覆盖 AC | 探针要点 | 预估 |
|---|---|---|---|
| case-repo-id-reject | AC-01 | 16 路路径形态 repo 打全部 operator 面端点 → 400 repo.invalid_identifier + 零副作用抽查 | <15s |
| case-repo-id-resolve | AC-02 | project_id 命中/省略/未知逻辑 id（404 repo.not_found 零副作用）+ freeze 双形态成功 | <15s |
| case-frozen-integrity | AC-03 | 篡改冻结字节 → claim/verify 双通道 c7.spec_tampered + 安全事件五键；恢复后无误报 | <20s |
| case-freeze-upload | AC-04 | freeze/refreeze/veto-propose 内容上传成功路径：specs/ 字节==上传字节、资产落盘 | <20s |
| case-freeze-digest | AC-05 | 摘要错/资产摘要错 → c3.content_hash_mismatch 零副作用；旧 asset_manifest → c3.invalid_fixture | <20s |
| case-self-target-form | AC-06 | 冻结 spec 目录内 .py 资产零硬编码路径结构探针 + 子进程经 env import aidev 注入证明 | <10s |
| case-no-server-workspace-write | AC-07 | freeze/refreeze/reject/adjudicate 携带服务端不存在 workspace → 200 且服务端零路径创建 | <25s |
| case-sync-proposals-upload | AC-08 | POST /api/sync proposals 上传应用 + proposal_id 幂等 + 证据随件上传落仓 + 缺证据拒 | <20s |
| case-client-pull-projection | AC-09 | package 读面内容完整（字节级）+ 真实 CLI 异目录 CWD 端到端 freeze→本地落盘 | <30s |
| case-agent-regression | AC-10 | sigt 任务包/直回流 submit/资产下载/本地验签/跨任务 sigt 403（现行即绿） | <25s |
| case-public-gates-regression | AC-10 | 公开面/守卫/门族抽查（health/tasks 读面/norms/门禁三探针）（现行即绿） | <15s |
| case-doc-sync | AC-11 | 四文档条款探针 + test_operator_skill.py unittest 子进程全绿 | <20s |

45s 纪律：全部单案预估 <30s（净室 SIGNET_CASE_TIMEOUT 缺省 60s 内），无拆案需求；探针全集如上表不裁剪。

## 7. 验收字面环境（verify_notes 摘要，以卡面为准）

- SIGNET_BASE_URL=8124 段被测服务自引用（机器用例由服务端执行，取服务端进程环境）；
- SIGNET_STATE_REPO=可弃置状态仓克隆（origin 挂 bare 汇仓；编排真实写入：建任务/冻结/事件/证据）；
- SIGNET_PLATFORM_REPO=平台仓工作副本根（C:/ 形态；冻结用例经 allowed_env 注入定位被测代码）；
- 8000 必须空闲；编排账号 t16-orch（t16* 前缀，验收人建/停）；用例全程经 API + 本机临时目录，不碰开发主状态仓。

## 8. 范围外与已知边界（本期不做）

- 不做多项目建仓/多租户（platform 侧 repo 管理能力另案）；repo 逻辑 id 现期=单绑定仓 project_id。
- 不改 agent 侧已远程就绪链路；enhancement/collab 的 workspace 入参（经典提案模式的服务端读）维持
  现行语义，其远程化随多机部署后续任务评估（登记为改进点候选）。
- 存量冻结件 T0–T14 的用例资产路径逐文件改造另立小任务（本任务只交付机制 + 自身冻结件目标形态）。
- ship 的 --ship 本机 git 副作用（SIGNET_PLATFORM_REPO 定位）按 §15 #368 维持本机执行，不在本期服务端化。
