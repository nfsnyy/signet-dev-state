---
requirement_id: operator-session-credentials
title: Operator session 凭证：PAT 权限矩阵与验收凭据衔接
status: draft
priority: P1
owner: nfsnyy
created_at: 2026-11-17T01:06:36.000Z
updated_at: 2026-11-17T01:06:36.000Z
---

# Operator session 凭证：PAT 权限矩阵与验收凭据衔接

## 背景

T15 正式验收前，operator 服务重启导致旧登录令牌失效。改用 PAT 后发现：当前 PAT 只能调用需求 create/update/submit，其它端点一律 403，无法支撑 operator session 的日常操作。

需求与实现的现状并不完全一致：

- `requirement-management` REQ-1 将 PAT 定义为“需求起草令牌”，只覆盖需求 create/update/submit；该需求已经关闭，不重写历史验收范围。
- 设计稿 §17.1 已将 PAT 的预期用途扩展到需求/项目规划与直接创建 Draft task，但这部分尚未完整实现。
- 设计稿将单任务 verify 分给 VTKT（验收令牌），VTKT 仍是债务 #19，尚未实现。
- `confirm`、H1/H2 签署等人本人闸门不能被 PAT 或其它委托凭证越过。

因此需要重新明确 operator session 的凭证边界，而不是临时给某个 PAT 加权限绕过门禁。

## 目标

operator session 可以使用人签发的、可审计且可吊销的限权凭证完成日常工作，不再依赖账号密码换取长期会话令牌；任务执行、验收与人本人签署保持清晰的凭证边界。

## 判据条目（草案）

- REQ-1：建立 operator session 权限矩阵，逐项覆盖需求、项目、建任务、sync、reject/adjudicate、freeze/refreeze、验收与关闭相关动词；每项明确 PAT、SIGT、VTKT、交互登录中哪些凭据可用，禁止以“其它端点一律拒绝”的隐含规则替代公开矩阵。
- REQ-2：补齐设计稿已声明的 PAT 规划面能力，至少包括直接创建 Draft task；保持 PAT 不进入任务实现通道，不获得 claim/submit 实现权限。
- REQ-3：operator CLI 与页面说明支持 PAT 的显式配置、使用、过期与吊销；事件继续准确记录 actor=签发人、on_behalf_of=执行标签，不要求用户交出登录密码。
- REQ-4：人本人 confirm、H1/H2 签署及close 确认不被委托凭证代过；权限不足时错误信息明确指出所需凭据类型与缺少的 scope。
- REQ-5：权限矩阵、授权成功/拒绝、归因、吊销与过期均进入机测和端到端走查；既有 SIGT 任务执行隔离不回归。

## 已裁定的验收凭据方向（2026-11-17）

owner 选择方案 B：为 PAT 增加显式的验收 scope，使 operator session 可以使用限权 PAT 完成 verify。实现时必须保持逐任务授权、验收独立性与最小权限，不得把验收 scope 默认隐含授予所有 PAT。

本需求确认前仍需把该方向细化为具体 scope 名称、签发表单、授权矩阵与负例机测。

## 边界

- 不修改 T15 冻结范围；本次 PAT 不可用于 T15 verify 是现有权限语义，不是 T15 实现缺陷。
- 不重写已关闭的 `requirement-management` 验收历史；本需求作为后续增强。
- 不允许通过跳过服务端授权、直写事件或修改本地凭据文件来绕过门禁。
