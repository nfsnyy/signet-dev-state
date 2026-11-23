---
requirement_id: remote-platform-usage
title: 纯远程平台使用：双角色自举、自包含任务包与远程生命周期
status: draft
priority: P1
owner: nfsnyy
source: 走查反馈
created_at: 2026-11-23T07:01:20.948Z
updated_at: 2026-11-23T07:02:11.495Z
---

## 背景

2026-11-23 对 aidev-agent / aidev-operator 两份 skill 与薄客户端做纯远程场景审查，确认当前仍存在同机假设和实际阻断：全新 agent 因本地缺少 server-secret 无法 claim/status/submit；close --ship 在 operator 客户端执行本机 git；协作消息靠人跨 workspace 复制；账号维护、sigt 重铸和部分对账直接访问服务端文件；任务包未把需求、规范与协作材料全部自动落到 workspace；派活卡仍可能引用 operator 本机源码和规范路径。

owner 裁定：agent 不应通过阅读平台源码学习平台操作；创建 workspace 并下载任务包时，session 所需操作知识与材料应由平台经 API 完整提供。server-secret 是 HMAC 对称签名密钥，不是可公开公钥，绝不下发到 workspace 或客户端。

## 排期

本需求登记为统一的纯远程化 enhancement，排在 T18（task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4，项目代码闭环）完成之后进行。当前只登记，不创建实现任务；T18 Done 后仍须经需求 review/confirm 和 owner 明确排期方可立项。后续可拆子任务，但须以同一远程端到端目标验收，不得只修文档而遗留实现阻断。

关联已有候选/需求：cli-client-distribution、operator-session-credentials、skill-distribution、task-collab-mailbox。后续起草应做条目映射或归并，避免重复实现；本登记不改变它们当前状态。

## 目标

平台部署在一台远程服务器上；operator 与 agent 分别在不含平台仓、状态仓和服务端秘密的全新机器上，仅凭远程平台地址、各自 skill、薄客户端及合法凭据完成需求、起草、冻结、实现、验收、关闭入库和材料获取。平台源码只作为被开发对象，不是学习平台操作或获得输入材料的前置条件。

## 边界

- 服务器首次安装、升级、重启、证书、密钥托管和首个 owner/bootstrap 账号初始化可继续由服务器管理员经带外运维完成；日常 operator/agent 工作流不得依赖服务器 shell 或共享文件系统。
- 平台不向 agent 分发 Git 凭据；用户自行使 agent 执行环境具备项目代码仓 clone/push 能力。
- 不下发 server-secret，不用共享签名密钥换取所谓离线验签。
- 不把本 enhancement 加入 T18 冻结范围，不在本登记阶段直接修改平台代码或两份 skill。

## 判据条目

- REQ-1：双角色远程自举：平台提供 agent/operator 两份 skill 与对应薄客户端的可发现、可下载、可校验版本通道；全新机器只安装受支持运行时并配置 SIGNET_BASE_URL 即可使用，不依赖平台仓目录结构、相对 ../../ 路径或手工复制服务端模块。
- REQ-2：SIGT 纯服务端验签：agent 不持有 server-secret；claim --handoff、status、submit、block、enhancement 等 sigt 链路不得做依赖服务端秘密的本地验签。格式检查与真实性验证职责明确，坏令牌、跨项目、跨任务和伪造令牌由服务端拒绝且零副作用。
- REQ-3：workspace 自包含工作上下文：operator 只创建平台任务，agent 的 claim 在本机创建/更新 workspace，并依据版本化材料清单自动下载、校验并落盘任务说明、需求、三件套与资产、适用规范、报告模板、环境 hints、原型、协作材料及必要的现行行为基线；材料完整性与哈希可机检。派活卡只引用远程资源 ID/URL、项目仓和基线 commit，不以 operator 本机路径或阅读平台源码替代材料分发。
- REQ-4：远程协作：in-spec-request、definition-doubt、new-scope 及应答全部按 task/message ID 经 API 路由、查询和物化，不再由人跨机器复制 inbox/outbox 文件，不再把客户端 workspace 路径交给服务端解析；权限、轮次、审计和幂等语义不回归。
- REQ-5：远程 operator 日常生命周期：账号创建/停用/口令重置、sigt 重发、需求版本修订、事件与交付对账、指纹/资产核验、人审证据、经验合入和派活所需读面均有经授权的远程通道；不得要求 operator 直接 grep 状态仓、编辑服务端文件或 import aidev 内部模块。confirm 与人本人签署门不得被绕过。
- REQ-6：远程验收与入库：在 T18 精确 commit 验收和项目级服务端 ship 之上，verify/close 不再要求 operator 客户端设置 SIGNET_PLATFORM_REPO 或执行本机 git add/commit/push；项目代码由服务端按已验收 commit 合入并推送。平台自身仓在该模型中的归属与入库路径必须显式定义并通过机测，不能保留未说明的同机例外。
- REQ-7：远程测试职责分离：普通项目 agent 不为学习或操作平台而部署完整平台、克隆状态仓或管理 8000 服务；机器验收在平台提供的远程执行面完成。仅平台自身开发任务可使用隔离测试实例，且其源码、状态克隆与运维动作属于被测任务环境而非通用入场前提。
- REQ-8：远程安全与可移植性：远程访问使用 HTTPS 和明确凭据授权矩阵；重新裁定任务详情/状态匿名读等本机信任遗留，默认不公开任务数据；skill/CLI 示例不得写死 localhost、Windows C:/ 或 Git Bash 为唯一环境；客户端令牌、SIGT、PAT 和服务端秘密的存储边界清晰。
- REQ-9：端到端净室验收：一台服务器与两台无共享文件系统、无平台仓、无状态仓、无 server-secret 的全新 operator/agent 客户端，经下载 skill/CLI 开始，使用真实新项目完成注册、需求与修订、起草、协作、签署冻结、任务分支实现与推送、submit、独立精确 commit 验收、人审、close 入库和材料获取；同时覆盖账号维护、sigt 损坏重发、越权/匿名拒绝和断线续作。全程除服务器带外安装运维外无服务器 shell、无手工搬运文件、无本机路径补救。
