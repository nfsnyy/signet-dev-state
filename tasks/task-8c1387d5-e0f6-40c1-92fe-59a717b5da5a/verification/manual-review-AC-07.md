# manual-review-AC-07：hints 退役候选清单处置（T28 验收人工判据）

- 任务：task-8c1387d5-e0f6-40c1-92fe-59a717b5da5a（T28，spec-6548ed80 v1）
- 验收人：nfsnyy（operator 呈报处置建议，验收人 2026-11-30 裁"按建议"）
- 依据：task-draft §2 配套清单（7 条）；REQ-10 凭票零登录已落地（平台仓工作树）

## 逐条处置记录

| # | 条目 | 处置 | 落点 |
|---|---|---|---|
| 1 | 私有 HOME 防串身份 | 改写为 operator 单句 | hints.md（原三事故语境退役注记） |
| 2 | 共享 HOME client.json 串身份实害（T23） | 改写保留一行（operator 面注记） | hints.md |
| 3 | sigt 委托流 agent 腿必须先 login | 退役移除 | skill §1.2 为新口径载体 |
| 4 | 编排用例自建账号 | 退役移除 | §8-8 裁定已执行（T28 实现轮零登录） |
| 5 | 重 login 校正身份 | 退役移除 | 同上 |
| 6 | 返场卡身份行逐任务核对 | 退役移除 | skill §7.9 已改 sigt 单轨 |
| 7 | 派活 sigt actor=签发 operator（11-27 新登） | 改写为已固化注记 | hints.md（服务端派生固化） |

移除不丢账：git 历史即审计。改写条目均带"2026-11-30"注记说明语境变迁。

裁定：**通过**——7 条全部按 operator 建议执行，hints.md 已同步落账。
