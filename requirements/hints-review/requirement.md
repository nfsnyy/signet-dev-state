---
requirement_id: hints-review
title: 经验教训人审流（提案进仓/页面接受拒绝/注入分离）
status: confirmed
priority: P2
owner: nfsnyy
created_at: 2026-11-12T01:00:00Z
updated_at: 2026-11-12T00:49:43.528Z
---

# 目标

经验教训（hints）的合入从"operator 代审代决"升级为"人页面审决"：agent 提案进状态仓可审计，人在页面逐条接受/拒绝，只有被接受的进入注入后辈 session 的 hints.md。

## 背景

T0–T9 实践：提案写工作区 hints-proposal.md、operator 验收时代审合入（#13 双通道）。T9 批次暴露两缺口——合入靠 operator 自觉无机器提醒（本次差点漏）；人（owner）在问之前看不见提案。hints 是注入全部未来 session 的规范性知识，错误经验毒性大于 bug，决策权应归人且可见（用户 11-12 裁定）。

## 判据条目

- REQ-1：agent 会话可经动词/端点提交 hints 提案（落 hints/proposals/<task>-<n>.md + hint.proposed 事件，提案不再只存在于工作区文件）
- REQ-2：页面「经验」区：待审提案列表（正文+来源任务链接）+ hints.md 只读视图（带来源与合入时间）+ 每条接受/拒绝按钮（拒绝可附理由）
- REQ-3：接受=追加 hints.md + hint.accepted 事件（actor=审批人）；拒绝=hint.rejected 事件留痕不注入；operator CLI 同等动词（双入口）
- REQ-4：页面帮助文字带审批透镜（保留=项目级可泛化；拒绝=任务特定/错误/重复），与 skill 同款口径
- REQ-5：注入机制不变：后辈 agent 只读 hints.md 正文，提案区对人可见
