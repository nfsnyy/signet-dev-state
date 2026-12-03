# hints 提案（agent-t36 起草轮随手记，operator 验收时评审合入）

- `aidev-agent.py log` 的 `--repo` 是必填（usage 层），省略报 argparse 错而非 repo.no_active_project 引导——与 status/submit 的自动附带口径不同，新 session 易踩。
- 显式 `--repo <pid>`（=绑定仓自身 project_id）走注册表克隆路由，绑定仓未注册/克隆滞后时报 task.not_found，而省略 repo 走绑定存储正常——排障时先省略 repo 再怀疑任务不存在（task-draft §7-N1）。
- 复核「计数钉 13/10/34+23/12」时 23/12=双 CLI 动词集（`--help` 动词枚举计数），不是集成层案数；集成层现行 41 案/13 模块。
