# T16 v2 返场补充记录（agent-t16，2026-11-17）

operator refreeze v2（commit 7d75f85）后返场，平台代码零改动。

## 返场执行
1. 重 claim（sigt 幂等接管，租约续期 24h）；工作区三件套已核对全为 v2：
   contract pin sha256=10218017fd4dbfe1bdc38ad1f8555f744a694dbb9b5f5c01d407825730855c05
   （与 operator 通报一致；acceptance-card/mapping pin 不变），逐项字节复核 MATCH。
2. 按原 8124 可弃置环境（新克隆自 dev-state 含 v2 冻结件，origin 挂 bare 汇仓）
   复跑 case-frozen-integrity.py：**rc=0，{"ok": true} 全绿**
   （v2 修复 = sorted 键列表字面量顺序 + 资产摘要；见工作区 contract 副本第 46 行
   `["actual", "expected", "file", "spec_id", "version"]`）。
3. 平台代码零改动（git status 仍为上轮交付的同一 12 文件改动集）；其余用例与全量基线本轮未重跑。

## 证据
- evidence/case-frozen-integrity-v2.log（v2 复跑全绿日志）
- evidence/case-frozen-integrity.log（v1 复跑历史日志，仅含原形式不可满足断言的 2 条 FAIL，保留作审计）
- evidence/frozen-integrity-assertion-analysis.md / frozen-integrity-keys-proof.txt（原缺陷分析与数学证明，保留作审计）
