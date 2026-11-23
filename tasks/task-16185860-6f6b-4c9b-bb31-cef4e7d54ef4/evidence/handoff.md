# T18 handoff（交接摘要）

## 进展
- T18 v1 冻结契约（REQ-5~REQ-8）已实现并自验：23/23 冻结用例全绿（首轮 18 案
  evidence/frozen-cases/summary.txt；修复后重跑 5 案 rerun-summary.txt）。
- py_compile 全量通过；`python -m unittest discover -s tests` 70/70 OK（18.7 分钟）；
  interfaces conformance 对账零 findings（baseline-checks.log 尾部）。
- 平台仓变更面：aidev/codeflow.py（新增）+ domain.py/service.py/lifecycle.py/
  web/app.py/signet_client.py（修改），详见 evidence/implementation-summary.md 与
  change-summary.txt。冻结三件套与资产 SHA-256 核验不变。
- 实现侧修复三处后全绿：verify 源祖先检查方向（源须为分支祖先而非携带 tip）、
  codeflow docstring 禁词字面量（子串探针）、verify.invalid_state 升 409。

## 待 operator 关注
- 规格级夹具发现（已登记 enhancement proposal-8227b12c）：冻结用例共享
  `_t18-shared` 基线时，按契约顺序连跑会出现 close-retry/close-recovery
  内容碰撞（后者 fixture 侧 git commit nothing to commit，与实现无关）。
  自验采用逐案重置基线（各案自建临时远端，符合 verify_notes 字面）；验收编排
  若按契约顺序单服务器连跑需同样逐案重置 `_t18-shared`，或人裁定 refreeze。
- AC-09（REQ-8 人工全链路走查）未执行：需 owner 用真实新项目完成，agent 不得
  代做。走查条件已就绪（verify 源副本、异源评审与人工确认均读同一
  SIGNET_CODE_WORKTREE；close --ship 服务端推送已可机测复核）。

## 环境残留
- 已全部清理：8124 自验服务已停（端口空闲）、临时 HOME/状态仓克隆/bare 汇仓/
  服务端克隆/代码镜像/验收 worktree 已删、contract/_t18-shared 已删、
  编排账号 t18-orch 随临时 HOME 销毁。8000 簿记服务未触碰。
- 工作区留存：evidence/（全套日志）、hints-proposal.md、本文件。
