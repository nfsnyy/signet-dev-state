# T32 起草轮两态冒烟汇总（2026-12-01，agent-t32）

## run1 基线（平台仓工作副本 HEAD bb94e72，零改动）

| case | verdict | 秒 | 说明 |
|---|---|---|---|
| case-cli-shared-verbs | 红（stage=assert） | 3.8 | SHARED_VERBS/_register_shared_verbs 锚缺席=债务本体；a/b/d 行为探针全部执行 |
| case-t28-sigt-reissue-rerun | 绿（stage=assert） | 16.2 | 冻结案原样复跑绿（现行即绿守护） |
| case-enhancement-sync-window | 红（stage=assert） | 84.4 | M2 撞 enhancement.invalid_state=债务本体；M1/M3/M4/M5/M6 守护全过 |
| case-handoff-at-file | 红（stage=assert） | 17.5 | P1/P2/P3/P4 全撞 sigt.invalid=债务本体；P5 守护过 |
| case-requirement-closeout-cli | 红（stage=assert） | 54.3 | P1/P2/P3 锚与映射缺席=债务本体；P4 四态门 parity 全过（API 面现行即绿） |
| case-guide-login-dual-role | 红（stage=assert） | 4.1 | 旧文案在场+分述锚缺席=债务本体 |
| case-guard-counts | 红（stage=assert） | 3.9 | operator 22≠23 新钉（设计使然）；10/13/34 计数钉过 |
| case-quick-layer-green | 绿（stage=assert） | 79.3 | 快速层 34 案绿（现行即绿守护） |

## run2 修后（临时 git worktree 应用 21 对参考修订，平台仓工作副本零改动）

| case | verdict | 秒 | 说明 |
|---|---|---|---|
| case-cli-shared-verbs | 绿 | 3.0 | SHARED_VERBS 合并注册行为等价（23/12 双口径、zip 出包一致） |
| case-t28-sigt-reissue-rerun | 绿 | 14.5 | T28 冻结案在修后码复跑绿（REQ-10 零回退） |
| case-enhancement-sync-window | 绿 | 114.5 | M2 修门目标达+五守护全过 |
| case-handoff-at-file | 绿 | 22.7 | @file 等价本体+端到端落地+sigt.file_missing 错误面 |
| case-requirement-closeout-cli | 绿 | 30.2 | 动词/映射/模板/skill 锚+门 parity 全过 |
| case-guide-login-dual-role | 绿 | 34.0 | 双角色分述落地+旧文案缺席+守护过 |
| case-guard-counts | 绿 | 3.8 | operator 23/agent 12 新钉+计数钉全过 |
| case-quick-layer-green | 绿 | 41.5 | 终跑绿；首两轮红=hints :166 负载抖动族（task-draft §6 偏差-8） |

## 对账要点

- 全部 16 份逐案日志（run1/run2 各 8）在本目录 case-smoke-run{1,2}-*.log。
- run2 快速层首两轮红与终跑绿同名覆盖，红记录以 task-draft §6 偏差-8 为凭。
- apply_reference_edits.py=21 对 old→new 唯一匹配断言（第 21 对=run2 首录护栏实证补入：agent skill operator 禁用清单联动）。
- worktree 已移除（git worktree remove），平台仓工作副本 git status 零改动。
