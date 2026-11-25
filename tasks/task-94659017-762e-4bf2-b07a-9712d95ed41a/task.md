---
{
  "created_at": "2026-11-25T06:54:51.723Z",
  "lease": {
    "claimed_at": "2026-11-25T07:23:39.028Z",
    "claimed_by": "nfsnyy",
    "expires_at": "2026-11-26T07:23:39.028Z",
    "proposal_id": "proposal-88a2f5e9-eabc-44e3-8f3b-e341e30ff8c9"
  },
  "owner": "nfsnyy",
  "req_items": [],
  "requirement": "remote-platform-usage",
  "spec_id": "spec-88245d3b-fe2f-45eb-85f8-1019586bfc9f",
  "spec_pin": {
    "acceptance_card": {
      "sha256": "94cb43b369bf23fd7177250b2f60b05e695b2b91591f6b9f8a14dc62dec2c615",
      "version": "1"
    },
    "contract": {
      "sha256": "1cc3c7b3ab04f2c84ac1528756c0dc2ef93f48a39404db35624186e47401ada5",
      "version": "1"
    },
    "mapping": {
      "sha256": "001bc9014783180ebce4742d2986663bbca9ac347af155d7674c7b9a32e027fe",
      "version": "1"
    },
    "spec_id": "spec-88245d3b-fe2f-45eb-85f8-1019586bfc9f"
  },
  "state": "In Progress",
  "task_id": "task-94659017-762e-4bf2-b07a-9712d95ed41a",
  "title": "remote-operator-lifecycle：CODE_REPO/STATE_REPO 统一抽象与远程 operator 日常生命周期（REQ-4/REQ-5）",
  "updated_at": "2026-11-25T07:23:39.028Z"
}
---
# T23 remote-operator-lifecycle：CODE_REPO/STATE_REPO 统一抽象与远程 operator 日常生命周期（任务草稿）

## 范围

remote-platform-usage 的 REQ-4/REQ-5，一个总需求、多实现任务中的第二个实现任务：
REQ-6~REQ-9（本地独立机器验收、服务端 close/ship、最小安全与可移植性、端到端净室）
不在本案；客户端自更新、远程 runner、信箱均为独立后续。服务端 close/ship 统一
（内置项目彻底无特殊流程）属 REQ-7，本案不动 T18 远程 ship 通道语义。首个 owner
初始化仍属带外运维——本案只钉「无远程 bootstrap」（匿名一律 401），不实现远程
初始化通道。

## 接口（contract.interfaces，interface_class=true）

- EP-01 `GET /api/users`：账号列表（result.users 字符串数组）；本人登录 200，
  匿名 401，sigt 403。
- EP-02 `POST /api/users`：建号（体 {user,password}，result {user,created_at}）；
  授权矩阵同 EP-01。
- EP-03 `POST /api/users/{user}/disable`：停用（result {user}）；矩阵同 EP-01。
- EP-04 `POST /api/users/{user}/password`：重置口令（体 {password}，result {user}）；
  矩阵同 EP-01。
- EP-05 `POST /api/tasks/{task_id}/sigt`：SIGT 重发（体 {actor}，result 恰四键
  task_id/actor/repo/sigt）；矩阵同 EP-01。
- EP-06 `GET /api/docs/{name}`：白名单文档读取（result 含 name/sha256/content，
  可附 commit）；矩阵同 EP-01。
- EP-07 `POST /api/docs/{name}`：白名单文档带版本更新（体 {base_sha256,content}，
  result {name,sha256,commit}）；矩阵同 EP-01。

## CODE_REPO/STATE_REPO 统一抽象（REQ-4）

- 客户端代码仓定位统一为 CODE_REPO 概念：signet_client 本机 ship 路径
  （local_git_ship）优先读 SIGNET_CODE_REPO；SIGNET_PLATFORM_REPO 降为迁移期
  旧名兼容（仅设旧名时同等生效；两者同设新名优先；皆缺报 ship.code_repo_required
  并点名新名）。新名对任意项目本地 clone 同语义，无内置项目专属分支；ship 结果
  既有键（committed/pushed/noop/commit_hash/platform_repo）保持，T18 冻结钉名不动。
- STATE_REPO 是服务端配置（权威状态仓绑定），远程客户端不需要它：客户端 zip 与
  平台源面全部 .py 不得出现 SIGNET_STATE_REPO 引用（must-not 护栏）。
- repo 参数语义统一为逻辑 project_id（T17 已落地，本案钉护栏）：路径形态 400
  repo.invalid_identifier、未知 id 404 repo.not_found；CLI --repo 原样透传、省略
  不捏造。代码对账只认 project_id、远程仓与精确 commit（T18 远程 ship 通道语义
  不动）。
- 服务端 SIGNET_PLATFORM_REPO（distribution/runner 定位被测代码）不在改名范围：
  全部既有冻结契约 allowed_env 依赖它，改名属 REQ-6/REQ-8 批次的可移植性议题。

## 账号日常生命周期远程通道（REQ-5）

四端点（EP-01~EP-04）仅本人登录（用户令牌/会话 cookie）可用，sigt/PAT 一律 403，
匿名 401（无远程 bootstrap）。语义镜像 aidev-admin：建号实时生效（服务每次登录
读 users.json）、停用即不可登录、重置口令解除停用；错误面沿用 authn 现行钉名码
admin.user_exists/admin.user_missing/admin.password_required（HTTP 400）。本地
aidev-admin 动词面保留不回归。首个 owner 初始化仍属带外运维。

## SIGT 重发远程通道（REQ-5）

EP-05 仅本人登录可用：对既有任务按 (task_id, actor, 项目 project_id) 确定性重铸
sigt（mint_sigt 与 claim 签发同源），同参数重发逐字一致；零账本副作用（不落事件、
不动 HEAD）；重发令牌直接经服务端验签可用。任务不存在 404 task.not_found；actor
别名非法 400 actor.invalid_alias。

## 白名单文档带版本更新（REQ-5）

EP-06/EP-07 仅本人登录可用。白名单恰为 hints.md 与 design/<单段名>.md——不开放
任意状态仓写：穿越/绝对路径/空名 400 doc.invalid_name，其余名字 404 doc.not_found。
更新走乐观并发：base_sha256 等于现行字节 sha256 才落盘（LF 写入 + 状态仓 commit
留痕），不匹配 409 doc.version_conflict 零副作用；base_sha256 缺省（null）仅当
文件不存在时创建。文档更新落 git commit 留痕但不新增账本事件类型。

## 审计（REQ-5）

远程管理动作落服务端 service-audit.jsonl：账号建/停/重置 action=create-user/
disable-user/reset-password，SIGT 重发 action=reissue-sigt，文档更新
action=update-doc（仅成功落盘才落，被拒零审计）；actor=操作 operator 本人，
source="api"。本地 aidev-admin 动作保持 actor=local-admin、source="aidev-admin"。

## CLI 动词面（REQ-5）

aidev-operator.py 新增七动词：user-create / user-disable / user-reset-password /
user-list / sigt-reissue / doc-get / doc-put，全部经上述授权远程通道；doc-put 的
base 冲突以退出码 3（409）呈现。动词面随客户端 zip 同步携带（EP-01 下载包解压
即可用）。

## 验收环境与红态说明

- SIGNET_BASE_URL=被测服务自引用：case-cli-remote-admin 自建 8124+ 随机端口真实
  实例；其余六案 in-proc（TestClient/create_app 或直调 signet_client/aidev 模块）。
  默认 8000 必须空闲。
- SIGNET_STATE_REPO=可弃置克隆（origin 挂 bare sink）：用例自建临时绑定仓 + 私有
  临时 HOME，编排真实建号/建任务/写事件/签 sigt/写 users.json 与 service-audit.jsonl，
  结束即清理。
- SIGNET_PLATFORM_REPO=平台仓工作副本（定位被测代码与客户端 zip 构建源）。
- 基线自验：现行即绿 2 案（case-client-no-state-repo、case-repo-param）；目标红
  5 案——失败理由即缺失能力（/api/users*、/api/tasks/{id}/sigt、/api/docs/{name}
  带凭据 404；SIGNET_CODE_REPO 未识别、错误码仍 ship.platform_repo_required；
  CLI 七动词 argparse invalid choice 退出 2）。
- interface_class=true，verify --execute conformance 对 EP-01~EP-07 逐项 diff；
  单案预算均低于 45s 拆案线；全量回归与人工端到端走查归 AC-08【人工】。

## 设计决定（起草方裁定，待 operator 确认）

1. 端点形状镜像 projects 族 REST 风格（/api/users、/api/users/{user}/disable、
   /api/users/{user}/password、/api/tasks/{task_id}/sigt、/api/docs/{name}）；
   CLI 动词命名 user-create/user-disable/user-reset-password/user-list/
   sigt-reissue/doc-get/doc-put。
2. ship 缺 env 错误码改名 ship.platform_repo_required → ship.code_repo_required
   （消息点名新名；T18 冻结案未钉该码，回归安全）。
3. 重置口令镜像 aidev-admin 语义：重置即解除停用。
4. SIGT 重发零账本副作用（确定性重铸不落事件）；文档更新落 git commit 但不新增
   账本事件类型；审计统一落 service-audit.jsonl，远程动作 source="api"。
5. 文档白名单 = hints.md + design/<单段名>.md；base_sha256 缺省 = 仅创建；
   拒绝码 doc.invalid_name(400)/doc.not_found(404)/doc.version_conflict(409)。
6. REQ-4 客户端侧落地范围限定 signet_client 本机 ship 路径 env 抽象 + repo 参数
   语义护栏；服务端 SIGNET_PLATFORM_REPO 不改名；内置项目特殊流程的彻底移除
   （服务端 close/ship 统一）属 REQ-7。
7. 账号未知用户错误沿用 authn 现行 admin.user_missing（HTTP 400），未新造 404 码。
