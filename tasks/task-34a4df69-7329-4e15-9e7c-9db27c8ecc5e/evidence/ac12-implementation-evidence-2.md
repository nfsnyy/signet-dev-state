# AC-12 实现证据（人工走查项的准备材料，agent-t16 不自宣通过）

AC-12 为人工条款（owner 走查签署 + 验证人全量回归），本文件只备实现证据。

## 双实例模拟走查（8124 被测服务 + 异目录客户端，2026-11-17 实测）

环境：SIGNET_BASE_URL=http://127.0.0.1:8124（绑定 SIGNET_STATE_REPO=可弃置克隆
t16-state，origin 挂 bare 汇仓）；SIGNET_PLATFORM_REPO=平台仓工作副本。
客户端目录 .tmp/client-ac12（服务端进程视角：不在其存储内、CWD 异构）。

链路（全部真实 CLI 子进程，见会话输出 evidence/ac12-init-task.json 及下述日志）：

1. `login`（t16-orch，私有 HOME）✓
2. `init-task --title ... --workspace <客户端本地目录>`（无 --repo、无服务端路径）→ task-fc9412f3-... ✓
3. `freeze --task-id ... --acceptance-card/--contract/--mapping <客户端本地三路径> --workspace <本地>`（无 --repo）→ Ready v1；本地 ws 收到 task.md + contract/ 三件套 ✓
4. 编排 `POST /api/tasks/{id}/claims`（Bearer t16-orch）→ 签发 sigt ✓
5. agent `claim --handoff <sigt> --workspace <另一异目录>`（t16-agent 私有 HOME）→ In Progress + 完整任务包落地 ✓
6. agent `submit --workspace ... --report --evidence`（sigt 直回流）→ Implemented ✓
7. `verify --task-id ... --execute --verifier t16-verifier --confirmed-by t16-confirmer`（净室执行冻结用例）→ Verified ✓

全程未向服务端传任何客户端文件系统路径；服务端工作区写面已删除（AC-07 机测覆盖）。

## 全量回归

由验证人在验收环境执行并落执行记录（`python -m unittest discover -s tests`）。
实现会话已本地跑通全量基线（见 evidence/unittest-baseline*.log）。
