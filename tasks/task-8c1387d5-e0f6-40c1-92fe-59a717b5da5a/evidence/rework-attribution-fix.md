# T28 返场归因补缺轮证据（2026-11-30）

## 修正面（operator 授权范围内）
1. `signet_client/requests.py` `sigt_attribution()`：显式 `--on-behalf-of` 优先 → 缺省回落 `resolve_cli_user()` → 两皆无省略字段（零登录不再回落共享 HOME 缓存身份 nfsnyy）。
2. `signet_client/projection.py` `handoff_claim()`（operator 第 3 项范围授权）：同一单行模式。

py_compile：两文件通过。按 operator 指示本轮未复跑 6 冻结案/quick 34（CLI 单行归因携带，冻结案全 API 面不经过；上半轮已复跑全绿：16.3/22.3/14.0/55.5/27.2/0.1s + Ran 34 OK）。

## 上半轮插曲（已处置）
- 旧 8000 实例（PID 32716，11-27 17:34 启动）曾以旧码吸收一次 claim，落污染事件 task.claimed obo=nfsnyy（02:01:53，4269efd）。operator 裁定保留审计；委托转交已吸收该事件（last delegate=nfsnyy ≠ agent-t28）。
- 8000 已重启加载新码（operator 处置回执第 1 项）。

## 本轮 claim 验证（新码 8000）
```
$ claim --handoff <sigt> --workspace .../t28-impl --on-behalf-of agent-t28
→ 200 authoritative commit 4db5543c，lease 续起（claimed_by=nfsnyy，02:13:31）
```
log 末三行：
```
2026-11-30T01:46:18 task.rejected  actor=nfsnyy obo=nfsnyy Implemented→Ready
2026-11-30T02:01:53 task.claimed   actor=nfsnyy obo=nfsnyy Ready→In Progress（旧码污染行，保留审计）
2026-11-30T02:13:31 task.claimed   actor=nfsnyy obo=agent-t28 In Progress→In Progress（委托转交，目标形态）
```
## resubmit 后核（见下方 submit 事件）
