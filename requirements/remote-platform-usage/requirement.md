---
requirement_id: remote-platform-usage
title: 纯远程平台使用：双角色自举、自包含任务包与远程生命周期
status: confirmed
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-23T07:01:20.948Z
updated_at: 2026-11-25T09:46:57.826Z
---

## 背景

2026-11-23 对 aidev-agent / aidev-operator 两份 skill 与薄客户端做纯远程场景审查，确认当前存在同机假设：agent 本地验签依赖 server-secret，close --ship 依赖 operator 本机平台仓，部分账号维护和 SIGT 重铸依赖服务端文件或内部模块，任务包已有远程分发能力但客户端自动落盘仍有缺口，派活卡仍可能引用本机教材或源码路径。

2026-11-24 owner 逐项讨论确定：远程化不等于把测试执行搬到服务端。普通项目与平台自身开发统一使用目标项目代码仓抽象；agent 和 operator 的本地 clone 与平台服务端 clone 是同一远程代码仓的不同 clone，代码交接只认远程仓中的精确 commit。

server-secret 是 HMAC 对称签名密钥，绝不下发到 workspace 或客户端。平台源码只在开发或验收平台自身时作为被测对象，不是学习平台操作或获得输入材料的前置条件。

2026-11-25 修正案：11-25 发生编排账号经共享 HOME 串身份完成权威 claim 的实害事件（task-1dd8437e 租约被 agent-t23 抢占后作废），暴露两点缺口：claim_authoritative 对claim 主体零鉴权（任何登录账号可 claim 任意 Draft/Ready 任务）；sigt 可无租约重 claim/Draft 抢占。owner 裁定安全模型：claim 是人的动作，只用人的授权（owner/operator 交互会话或其 PAT，编排账号一律 403）；sigt 是 claim 的产物，只做 claim 之后的操作（续租、submit/resubmit、sync、证据等），无租约任务出示 sigt 报错；签发 sigt 时回显 actor/task 供核对。据此追加 REQ-10，凭据语义遵循 operator-session-credentials 权限矩阵，不重复建设。

2026-11-25 修正案（二）：owner 走查 T23 验收派活链时裁定 sigt 身份派生原则——sigt 是 claim 的产物，其身份一律从任务 claim 记录派生，任何凭据不得携带调用方自由填写的身份字段：claim 响应必携带该任务 sigt（claim 与铸票同一动作）；sigt-reissue 收敛为仅按 task_id 由最近一次 claim 记录确定性重铸，取消自由 --actor（更换执行者走 claim 委托转交通道）；签发时钉死执行者身份，agent 会话凭票工作、零平台登录，编排账号退出 agent 任务面。REQ-10 文本同步修订。

## 排期与任务拆分

本需求排在核心模块化全部完成之后；当前只修订 draft，不创建实现任务。后续仍须经需求 review/confirm 和 owner 明确排期方可立项。

采用一个总需求、多个实现任务的方式分阶段交付，每个任务独立起草、冻结、验收和关闭，最后以 REQ-9 做统一端到端净室验收，防止只修局部而拼接后仍不可用。

## 需求归并与边界关系

- cli-client-distribution 并入本需求 REQ-1/REQ-9，原文档仅保留背景，不再独立 confirm 或立项。
- operator-session-credentials 保持独立，本需求遵循其 PAT/SIGT/交互登录权限矩阵，不重复实现。
- task-collab-mailbox 完全移出本需求，作为独立的低优先级需求后续重新思考事件模型、信箱生命周期和投递语义；本需求端到端验收不以信箱为前置。
- skill-distribution 已由 T15 完成，作为既有基线，不重开。
- client-self-update 已独立登记为 draft enhancement；首版只做不兼容提示，不做客户端自更新。

## 目标

平台部署在远程服务器上；operator 与 agent 从没有预置平台仓、状态仓和服务端秘密的客户端环境开始，仅凭平台地址、skill、薄客户端和合法凭据完成日常工作。平台经 API 提供操作知识与任务材料，派活卡不得用 operator 本机路径或阅读平台源码替代材料分发。

## 统一代码与状态仓模型

- CODE_REPO 表示当前任务所开发项目的本机源码工作树；平台自身开发时指向平台仓，普通项目开发时指向对应项目仓。原 SIGNET_PLATFORM_REPO 只作为迁移期旧名兼容，不再表达新架构概念。
- STATE_REPO 表示平台保存需求、任务、事件和验收记录的权威状态仓，属于服务端配置；远程 agent/operator 客户端不需要它。
- project_id 是代码仓在平台中的逻辑身份，项目记录的 repo URL 是远端地址，CODE_REPO 只是本机路径，不得传给服务端冒充项目身份。
- agent 的本地 clone、operator 的本地验收 clone 与平台服务端 clone 不共享文件系统。agent 推送后，operator 与平台分别从远程获取同一 commit；本地未提交或未推送改动不进入验收与入库链路。

## 边界

- 服务器首次安装、升级、重启、证书、密钥托管和首个 owner/bootstrap 账号初始化可继续由带外运维完成。
- 平台不向 agent 分发 Git 凭据；用户自行使 agent 执行环境具备目标项目仓 clone/push 能力。
- 不下发 server-secret，不用共享签名密钥换取离线验签。
- 不建设服务端测试 runner；机器验收继续由 operator 在本地或自选测试环境执行。
- 首版不做任意语言构建环境、客户端自更新、事件驱动信箱、SSO、二次验证或复杂安全基础设施。
- workspace 跨 session 持久化，session 结束不销毁；不同任务使用不同任务工作目录，客户端与材料缓存可长期复用。

## 实施原则

沿用并补齐现有任务包，不另建按角色和阶段重新选择材料的体系。远程首版以最小必要改动解除同机依赖，安全收紧复用现有凭据和鉴权机制。

## 判据条目

- REQ-1：双角色远程自举：平台提供 agent/operator 两份 skill 与版本化 zip 薄客户端包；包内含双角色入口、公共标准库客户端模块和空 workspaces 骨架，解压后配置 SIGNET_BASE_URL 即可使用。包携带客户端版本、API 协议版本和 SHA-256；不兼容时明确提示更新，首版不做自动升级。
- REQ-2：SIGT 纯服务端验签：客户端只做格式检查或明确标注未验签的解析展示；claim/status/submit/block/enhancement 等链路的真实性、有效期、任务、项目和权限均由服务端判定，坏令牌与越权令牌零副作用，客户端不得持有 server-secret。
- REQ-3：workspace 自包含且跨 session 持久化：沿用现有任务包和材料清单，补齐需求正文、规范、任务包既有协作字段等客户端自动落盘与必要哈希校验；claim 在客户端 zip 的 workspaces 骨架下创建/更新任务目录，后续 session 增量复用，派活卡不再引用本机教材或源码路径。
- REQ-4：统一 CODE_REPO/STATE_REPO 抽象：agent 必须能访问目标项目的本地 clone，operator 本地验收使用同一远程项目 commit；普通项目不依赖平台源码，内置 signet 仅因被测对象是平台而下载平台源码。代码对账只认 project_id、远程仓和精确 commit，不对内置项目设置特殊流程。
- REQ-5：远程 operator 日常生命周期：账号创建/停用/口令重置、SIGT 重发、需求版本修订、事件与交付对账、指纹/资产核验、人审证据及派活读面均有授权远程通道；hints/设计稿仅支持白名单文档的带版本更新与审计，防止并发覆盖，不开放任意状态仓写文件。首个 owner 初始化仍属带外运维。
- REQ-6：本地独立机器验收：operator 从目标项目远程仓获取精确 commit，并从平台获取冻结用例，在本机 CODE_REPO 或临时验收目录执行测试，再通过 API 上传结果与证据；平台不提供远程 runner，普通项目验收不获取平台源码，verify 不依赖预置 SIGNET_PLATFORM_REPO。
- REQ-7：服务端 close/ship：agent 先推送实现 commit，verify 绑定该远程精确 commit；close 由服务端 clone fetch、合入目标分支并推送，合入或推送失败不得进入 Done。operator 客户端不执行本机 git ship，平台自身与普通项目走同一机制，服务重启仍属带外运维。
- REQ-8：最小安全与可移植性：生产部署由反向代理提供 HTTPS；skill/CLI/接入指南可匿名下载，需求、任务、事件、任务包和项目数据默认鉴权；PAT/SIGT/会话令牌不得进入日志或证据。示例不写死 localhost、Windows 路径或 Git Bash，不引入新的复杂安全体系。
- REQ-9：operator 组织的端到端净室验收：在本地或自选测试环境准备一个服务端和两个无共享文件系统、无预置仓库及 server-secret 的干净客户端，可使用容器或虚拟机而非物理机；从下载 skill/CLI 开始，用普通新项目完成注册、需求、起草、签署冻结、实现推送、本地独立验收、人审、服务端 close 入库及材料获取，并覆盖账号维护、SIGT 损坏重发、匿名/越权拒绝和断线续作；不以信箱或平台远程 runner 为前置。
- REQ-10：claim/sigt 安全模型修正：权威 claim 仅接受人本人授权主体（owner/operator 交互会话或其 PAT；agent-*/spec-* 等编排账号 403），且 claim 响应必须携带该任务的 sigt（claim 与铸票为同一动作）；sigt 只承载 claim 之后的操作权限（同执行者续租、submit/resubmit、sync、证据上传等），删除无租约重 claim 与 Draft 抢占路径，无租约任务出示 sigt 报 claim.not_claimed 类错误且零副作用；sigt 身份一律派生自 claim 记录——签发时钉死执行者，sigt-reissue 仅按 task_id 由最近一次 claim 记录确定性重铸（取消自由 --actor，更换执行者走 claim 委托转交通道）；agent 会话凭票工作、零平台登录，编排账号退出 agent 任务面；服务端铸 sigt 前回显 actor/task 供操作者核对。机测覆盖编排账号 claim 403、sigt 无租约拒收、重发身份派生正确、越权零副作用与既有 handoff 派活流不回归。
