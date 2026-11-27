# T28 交接摘要（起草轮）

## 进展
- 已完成 T28 派活卡起草交付：`draft/` 目录下三件套（acceptance-card.json / contract.json / mapping.json）+ task-draft.md + 6 个机测案（case_t28_common.py 公共夹具 + 5 探针案/1 走查案），三件套互洽校验全过（card↔mapping↔contract 覆盖一致、资产 sha256 对账、allowed_env 标准九项齐）。
- 起草轮冒烟（字面环境，基线 HEAD=5f6202a）：六案实测 0.0–34.0s；目标红四案（case-claim-human-only / case-sigt-no-lease / case-sigt-reissue-derived / case-skill-anchor-sync）、守护绿一案（case-sigt-overreach）、混合一案（case-handoff-delegation-regression）。全部呈 ok:false/true + stage=assert/fixture 合规形态，日志在 evidence/smoke-*.log。
- 裁决项 11 条已列 task-draft §8（tester 权限语义、Draft 预冻结边界、safety-veto 强度提案、编排账号前缀清单、PAT scope、重发错误码、拒绝留痕、agent 账号退役、unittest 例外、提案式 claim 面、refreeze 纪律），等待 operator/owner 裁定。

## 下一步
- operator 对账三件套 → 逐项裁决 §8 → 出 H1/H2 签署摘要 → freeze → 实现轮按冻结 pin 执行。
- 实现轮主要改动面（task-draft §2）：claims.py 人本人门禁 + 无租约拒收 + obo 派生；routes_tasks.py reissue 派生 + claims_endpoint 传递 obo；signet_client/cli.py 移除 sigt-reissue --actor；双 skill + 两测试文件锚同步。

## 环境残留
- 无活体服务、无临时 HOME/工作区残留；起草轮可弃置状态仓克隆（verify-clones/t28-state）已删。
- 平台仓 git status 无改动（起草全部落在工作区 draft/ 与 evidence/）。
