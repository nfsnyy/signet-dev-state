# T28 基线冒烟（实现前，HEAD=5f6202a）

环境：SIGNET_PLATFORM_REPO=C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1，PYTHONUTF8=1，in-proc。

| case | 终态 | 关键红理由 |
|---|---|---|
| case-claim-human-only | ok:false stage=assert（目标红✓） | 编排账号 claim Ready/Draft 实际 200 受理且账本有副作用（events/state/HEAD 三变）；人本人 claim 撞 In Progress |
| case-sigt-no-lease | ok:false stage=assert（目标红✓） | 释放租约/过期租约出示 sigt 实际 200 落 task.claimed + 副作用 |
| case-sigt-reissue-derived | ok:false stage=assert（目标红✓） | 无 actor 重发 400（actor 必填）；伪造 actor 被采纳；无记录重发 400；CLI --actor rc=2 但非 unrecognized arguments |
| case-sigt-overreach | ok:true stage=assert（守护绿✓） | — |
| case-handoff-delegation-regression | ok:false stage=assert（混合✓） | 委托 claim 事件 obo=op-t28（未钉死执行者）；续期事件 obo=op-t28 |
| case-skill-anchor-sync | ok:false stage=assert（目标红✓） | 双 skill 旧锚 10 条全在场 |

与 task-draft §4/§5 声明的红态一致。逐案完整输出见下。

## case-claim-human-only
{"ok": false, "failures": ["agent-* 编排账号 claim Ready 应 403 authz.claim_human_only，实际 200 None", "agent-* 编排账号 claim Ready 拒绝后账本有副作用：events 2→3、state Ready→In Progress、HEAD 8aabf7b7→e9b1f956", "spec-* 编排账号 claim Draft 应 403 authz.claim_human_only，实际 200 None", "spec-* 编排账号 claim Draft 拒绝后账本有副作用：events 3→4、state Draft→In Progress、HEAD e9b1f956→751a9dd9", "人本人 claim Ready 应 200：400 claim.not_ready（state=In Progress，级联）", "人本人 claim Draft 应 200：400 claim.not_ready（级联）"], "stage": "assert", "case": "case-claim-human-only", "elapsed_seconds": 29.9}

## case-sigt-no-lease
{"ok": false, "failures": ["释放租约后出示 sigt 应 403 claim.not_claimed，实际 200 None", "拒收后账本有副作用（events 3→4、state Ready→In Progress、lease None→新租约）", "过期租约出示 sigt 应 403 claim.not_claimed，实际 200 None", "过期租约拒收后账本有副作用"], "stage": "assert", "case": "case-sigt-no-lease", "elapsed_seconds": 68.6}

## case-sigt-reissue-derived
{"ok": false, "failures": ["无 actor 重发应 200：400 request.invalid（body.actor Field required）", "伪造 actor 被采纳：mallory", "sigt 凭据重发应 403 authz.operator_only，实际 400 request.invalid", "无 claim 记录重发应 409 claim.not_claimed，实际 400 request.invalid", "CLI sigt-reissue --actor 应 argparse 拒绝（exit 2 + unrecognized arguments），实际 rc=2 但 stderr 无 unrecognized arguments"], "stage": "assert", "case": "case-sigt-reissue-derived", "elapsed_seconds": 25.6}

## case-sigt-overreach
{"ok": true, "failures": [], "stage": "assert", "case": "case-sigt-overreach", "elapsed_seconds": 18.3}

## case-handoff-delegation-regression
{"ok": false, "failures": ["委托 claim 事件 obo 应钉死=执行者 spec-t28exec，实际 op-t28", "续期事件 obo 应=执行者，实际 op-t28"], "stage": "assert", "case": "case-handoff-delegation-regression", "elapsed_seconds": 31.1}

## case-skill-anchor-sync
{"ok": false, "failures": ["operator §1 岗位边界仍含 agent-tN 账号建/停 职责", "operator §4 生命周期流程仍含建 agent-tN 账号步骤", "operator §7.9 返场四要素仍要求 login 谁（未改 sigt 单轨）", "operator §7.9 返场四要素缺 sigt 单轨 锚", "dispatch-card 入场段仍含 `login` 命令", "dispatch-card 身份要求仍含 login 谁", "dispatch-card 身份要求未落 sigt 表述", "agent SKILL 缺 凭票零登录 锚", "agent SKILL 仍含 client.json 身份依赖", "agent SKILL 仍含 aidev-operator.py login 旧入场"], "stage": "assert", "case": "case-skill-anchor-sync", "elapsed_seconds": 0.0}
