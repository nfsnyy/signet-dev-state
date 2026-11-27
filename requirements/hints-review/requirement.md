---
requirement_id: hints-review
title: 经验教训人审流（提案进仓/页面接受拒绝/注入分离/退役）
status: draft
priority: P2
owner: nfsnyy
created_at: 2026-11-12T01:00:00Z
updated_at: 2026-11-27T06:40:00.000Z
---

# 目标

经验教训（hints）的合入从"operator 代审代决"升级为"人页面审决"：agent 提案进状态仓可审计，人在页面逐条接受/拒绝，只有被接受的进入注入后辈 session 的 hints.md。2026-11-27 owner 修正案：补出口侧——已入库条目支持**退役**（人确认后移除出注入面），防止无界增长致上下文膨胀、信噪比劣化；#13"只增不销"原则修订为"累积为主、定期退役、退役须人确认"（git 历史即审计，移除不丢账）。

## 背景

T0–T9 实践：提案写工作区 hints-proposal.md、operator 验收时代审合入（#13 双通道）。T9 批次暴露两缺口——合入靠 operator 自觉无机器提醒（本次差点漏）；人（owner）在问之前看不见提案。hints 是注入全部未来 session 的规范性知识，错误经验毒性大于 bug，决策权应归人且可见（用户 11-12 裁定）。2026-11-27 补充：hints.md 随任务包注入全部工作区，只增不销使每个 agent session 为其付 token 且噪声稀释信号；条目有自然生命周期（晋升 skill/规范、债务偿还过期、一次性事件蒸馏后），出口侧退役与入口侧人审同属"决策权归人"。

## 判据条目

- REQ-1：agent 会话可经动词/端点提交 hints 提案（落 hints/proposals/<task>-<n>.md + hint.proposed 事件，提案不再只存在于工作区文件）
- REQ-2：页面「经验」区：待审提案列表（正文+来源任务链接）+ hints.md 只读视图（带来源与合入时间）+ 每条接受/拒绝按钮（拒绝可附理由）
- REQ-3：接受=追加 hints.md + hint.accepted 事件（actor=审批人）；拒绝=hint.rejected 事件留痕不注入；operator CLI 同等动词（双入口）
- REQ-4：页面帮助文字带审批透镜（保留=项目级可泛化；拒绝=任务特定/错误/重复），与 skill 同款口径
- REQ-5：注入机制不变：后辈 agent 只读 hints.md 正文，提案区对人可见
- REQ-6（2026-11-27 修正案）：条目退役流——hints.md 已入库条目支持退役移除：operator 在 close 摘要提出退役候选并附理由分类（已晋升 skill/规范、对应债务已偿还、一次性事件已蒸馏他处、误判噪音），**人确认后**方移除；移除经 git 留痕可溯（退役≠丢账）；页面化后 REQ-2 同区提供退役按钮与退役记录视图；过渡期内（页面前）以 close 摘要+owner 对话确认执行，同等留痕。
