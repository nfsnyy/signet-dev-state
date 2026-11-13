---
requirement_id: verify-hygiene
title: 验收环境卫生：任务说明吞并回填 + verify 用例时长治理
status: confirmed
priority: P1
owner: nfsnyy
source: 讨论沉淀
created_at: 2026-11-13T06:46:22.491Z
updated_at: 2026-11-13T06:48:42.321Z
---

## 背景

两笔验收侧债务在 T12 收官日（11-13）复发/暴露：**#30 任务说明入库断链**——init-task 占位正文"待补充"贯穿 submit/freeze 至终态，起草产出的 contract/task-draft.md 从未自动写回账本 task.md 正文，靠 operator 手工回填兜底（T9/T10/T11/T12 已回填四轮）；**#41 verify 运行器每案 60s 硬顶**——T12 schema 案 23 探针实测 60.6s 贴线超时（本地绿、净室红），被迫一案拆四部绕过。两者都是每次验收反复面对的摩擦，合并为一个卫生件任务治理。

## 目标

冻结时任务说明自动写进账本正文（"待补充"断链机制性消失，回填兜底退役为一次性存量处置）；verify 运行器超时上限可调、且起草期能预知案时长避免贴线拆案的被动。

## 边界

不动 veto 门（#40 另案）；不改 runner 其余语义与 cases 判定口径；不做页面侧任务说明在线编辑；吞并落地后 annex 附页机制保留（历史回填的权威来源与审计通道）。

## 关联

债务 #30（含附记二）、#41；annex 簿记机制（6ab6934 实证）；T13 批次候选（operator 建议、用户 11-13 拍板）。

## 判据条目

- REQ-1：任务说明吞并：freeze/refreeze 把 contract/task-draft.md 内容写进权威 task.md 正文（覆盖占位"待补充"；吞并动作落事件留痕；任务包投影随之携带正文）。无 task-draft.md 资产的任务保留占位、页面渲染"无说明存档"提示（T0–T8 历史任务口径沿用 #30）。幂等：重复冻结同一版本内容不产生重复追加。
- REQ-2：verify 运行器超时可调：每案超时上限 env 化（SIGNET_CASE_TIMEOUT，缺省 60 保持既有回归），契约可声明单案覆盖（environment 或 case 级字段，缺省回落 env/60）。
- REQ-3：起草期时长 lint：三件套编写规范 + operator skill 增补半条——按探针数/子进程调用估算案时长，预估超 45s（env 缺省下）应主动拆案并写明拆分理由；附 T12 schema 案拆四部为示例。
