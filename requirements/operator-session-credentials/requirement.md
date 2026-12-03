---
requirement_id: operator-session-credentials
title: Operator session 凭证：PAT 权限矩阵与验收凭据衔接
status: submitted
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-17T01:06:36.000Z
updated_at: 2026-12-03T01:20:00.000Z
---

## 背景

T15 正式验收前，operator 服务重启导致旧登录令牌失效。改用 PAT 后发现：当时 PAT 只能调用需求 create/update/submit，其它端点一律 403，无法支撑 operator session 的日常操作。

2026-12-03 dogfood 实证（novel-assistant 项目远程部署）：PAT 可操作面过小，operator session 最终仍退回用户名密码登录——本需求从 draft 转 submitted 排期。矩阵起草时须把 REQ-11④ 新增的 operator 租约救济动词（释放/续期）一并纳入覆盖。

既有 requirement-management REQ-1 将 PAT 定义为需求起草令牌，该需求已经关闭，不重写历史验收范围。设计稿中的 VTKT 尚未实现。2026-11-17 owner 已选择为 PAT 增加显式逐任务验收 scope。

2026-11-24 owner 进一步明确：PAT 可以拥有 confirm、H1/H2 签署、verify、close 等操作权限；需要人确认的动作以 owner 本次明确指示为准，不增加验证码、二次令牌或另一套 auth 机制。PAT 的 scope、有效期、吊销与事件归因用于控制风险。

本需求仍保持独立；remote-platform-usage 使用这里的权限矩阵，不另做一套远程凭据模型。

## 目标

operator session 使用人签发、可审计、可吊销的限权 PAT 完成日常工作，不再依赖账号密码换取长期会话令牌。系统区分“凭据具备操作能力”和“owner 本次明确授权”，不得把一次确认扩张为后续自动操作授权。

## 授权原则

- 日常 PAT 按显式 scope 授予能力，不使用隐含的全能或全拒规则。
- confirm、H1/H2 签署与 close 等需要人确认的动作，即使 PAT 具备 scope，operator 也必须取得 owner 本次明确指示后执行。
- 不使用验证码或二次令牌证明本人实时操作；事件记录 actor、on_behalf_of 和凭据信息，保证可追溯。
- 在本需求实现前，现行平台门禁不因本草案而改变。

## 边界

- 不修改 T15 已冻结范围，不重写已关闭的 requirement-management 验收历史。
- 不允许跳过服务端授权、直写事件或修改本地凭据文件绕过门禁。
- PAT 不进入 agent 任务实现通道，不替代 SIGT 的任务隔离语义。

## 判据条目

- REQ-1：建立 operator session 权限矩阵，逐项覆盖需求、项目、建任务、sync、reject/adjudicate、freeze/refreeze、verify、close 等动词；明确 PAT、SIGT 与交互登录的可用范围，禁止以隐含规则替代公开矩阵。
- REQ-2：补齐 PAT 规划面能力，包括需求与项目规划、直接创建 Draft task；PAT 不获得 agent claim/submit 的实现权限，SIGT 任务执行隔离不回归。
- REQ-3：operator CLI 与页面说明支持 PAT 的显式配置、scope、使用、过期与吊销；事件准确记录 actor=签发人、on_behalf_of=执行标签及凭据归因，不要求用户交出登录密码。
- REQ-4：PAT 可获得 confirm、H1/H2 签署、逐任务 verify 与 close 等显式 scope；需要人确认的动作必须以 owner 本次明确指示为授权，不得自动复用旧确认，不增加验证码或另一套令牌，权限不足时指出所需 scope。
- REQ-5：权限矩阵、授权成功/拒绝、逐任务验收独立性、owner 确认留痕、归因、吊销与过期均进入机测和端到端走查；任何 scope 不得绕过服务端授权或直接写账本。
