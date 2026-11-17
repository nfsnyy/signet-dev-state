# T16 实现会话证据索引（agent-t16，2026-11-17）

环境：被测服务 http://127.0.0.1:8124（绑定 SIGNET_STATE_REPO=可弃置克隆 .tmp/t16-state，
origin 挂 bare 汇仓 .tmp/t16-sink.git）；SIGNET_PLATFORM_REPO=平台仓工作副本；
编排账号 t16-orch（t16-orch-pass-123）。

| 文件 | 内容 |
|---|---|
| case-*.log（13 个） | 13 个冻结用例逐一执行输出（12 绿；case-frozen-integrity 仅含形式不可满足断言的 2 条 FAIL，见专项分析） |
| case-frozen-integrity-v2.log | v2 复跑（refreeze v2 修复后）：{"ok": true} 全绿 |
| v2-rerun-note.md | v2 返场补充记录（三件套 v2 核对、复跑结论、零代码改动确认） |
| frozen-integrity-assertion-analysis.md | 冻结案 sorted 序断言形式不可满足的分析与处置建议 |
| frozen-integrity-keys-proof.txt | Python 数学证明（sorted 输出 ≠ 冻结字面量，set 相等） |
| ac12-implementation-evidence.md | AC-12 人工项的实现证据（双实例走查七步全通，不自宣通过） |
| ac12-init-task.json | 走查 init-task 响应（task-fc9412f3-...） |
| unittest-baseline.log | python -m unittest discover -s tests 全量输出（收尾核对后补记结果） |
| doc-anchor-check.txt | 四文档锚点核对（脚本输出，下方补记） |

## 文档锚点核对（等价于 case-doc-sync 的静态探针）

- skills/aidev-operator/SKILL.md：旧锚 4 条全部消失（单机假设声明（api-remote-ready 落地前）/
  仅当 CLI 与服务同机/freeze --repo <状态仓> --task-id/CWD 必须在 contract/ 上级）；
  新锚 2 条在文（repo 逻辑 id/card_sha256）。
- doc/operator手册.md：freeze --repo <状态仓> 消失；card_sha256 出现。
- doc/三件套编写规范.md：SIGNET_PLATFORM_REPO 与"禁止硬编码绝对路径"同现。
- python -m unittest tests.test_operator_skill：13 项全绿（含新增 test_remote_ready_revision_documented）。
