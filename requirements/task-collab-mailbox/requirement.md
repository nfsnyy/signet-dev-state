---
requirement_id: task-collab-mailbox
title: 任务级协作信箱：session 间异步沟通与人在环决策
status: confirmed
priority: P1
owner: nfsnyy
created_at: 2026-11-10T00:00:00.000Z
updated_at: 2026-11-10T12:00:00.000Z
---

# 任务级协作信箱

## 背景

当前 operator 与执行 agent 之间的协作沟通依赖人肉在多 session 间搬运文本。T6 返场一轮中实际中继了四类内容：agent→operator 的状态/阻塞报告、agent→operator 的决策请求（方案 a/b）、operator→agent 的返场指令（新任务 id、claim 参数、交付物处置）、operator→agent 的解释性说明（reject 理由、归因经过）。这些内容是任务审计的一部分，目前散落在聊天记录里，平台只留有最终状态变更（提案/事件），沟通过程不可追溯。

## 目标

围绕同一任务的多个 session（执行/验收/operator）与人，通过平台异步沟通；人只在页面做决策，不再当传话筒。

## 判据条目

- REQ-1：agent 经 CLI 向 operator 或另一 actor 发送任务级消息（note / question / block 三类），复用提案+sync 写路径，全程落 events 审计。
- REQ-2：收件人 sync 后消息投影至工作区 inbox（带未读计数），agent 会话启动流程可读取。
- REQ-3：question 类消息在页面形成"待决策"队列；人在页面答复即生成 decision 记录与事件，agent 下次 sync 可见。
- REQ-4：页面任务详情可按时间线查看该任务全部协作消息与决策记录（人面审计视图）。
- REQ-5：T6 式返场流程的指令与说明经信箱流转后，除人在页面点决策外，全程无需人工搬运文本。

## 边界（本期不做）

- 不做实时推送 / IM 式在线聊天（信箱未读角标先行；主动推送属债务 #20）。
- 不做非任务作用域的私聊。
- 不替代既有概念：状态变更仍走提案；跨任务经验仍走 hints.md；结构化交接仍走 handoff.md。信箱承载的是任务内即时协作流，handoff 报告可引用线程作为依据。

## 关联

- 债务 #20（主动通知）是本需求的落地依赖之一。
- 工作区 outbox-collab 目录为设计预留通道，本需求将其语义坐实。
- 与"operator 动词页面化"共享人在环页面能力（决策答复、待办队列）。
