---
requirement_id: page-task-claim
title: 页面领取任务并签发 SIGT
status: draft
priority: P1
owner: nfsnyy
created_at: 2026-11-17T04:53:48.000Z
updated_at: 2026-11-17T04:53:48.000Z
source: 走查反馈
---

# 页面领取任务并签发 SIGT

## 背景

设计预期人在任务详情页点击“领取”后取得 sigt，但当前实现只有 `POST /api/tasks/{task_id}/claims` API 与 Draft/Ready 派活卡文字说明，没有页面领取按钮、表单或对应 POST 处理路由。因此 operator 仍需通过 API/CLI 生成 sigt。

本需求仅登记 enhancement 候选，不修改 T16/T17 范围，不在未经 review 与排期前创建任务。

## 目标

人本人可以在页面完成领取和 sigt 获取，并将该 sigt 交给 agent 真实使用；页面与 API 共用同一应用层校验和事件账本。

## 判据条目（草案）

- REQ-1：Draft 起草任务与 Ready 实现任务提供明确的页面领取入口；其它状态不显示可用领取动作。
- REQ-2：页面领取仅接受人本人交互会话，调用既有 claims 应用层语义，成功后展示可复制的完整 sigt 和 agent 使用指引。
- REQ-3：领取后的任务状态、租约、actor/on_behalf_of 与事件记录和 API 通道一致；重复领取、活跃租约及非法状态有清楚的人话错误提示。
- REQ-4：页面取得的 sigt 可由 agent 经 `claim --handoff` 真实落地任务包并提交，不依赖 operator 另行调用 API 补发。
- REQ-5：页面与 API 授权矩阵、匿名拒绝、跨任务 sigt 隔离和既有任务链路不回归，并有端到端走查证据。

## 边界

- 不改变 T16/T17 已冻结或在起草的范围。
- 不扩展 sigt 权限，不引入新的凭据类型。
- 本需求仍为 draft；须经 submit、人逐条 review/confirm 和明确排期后方可立项。
