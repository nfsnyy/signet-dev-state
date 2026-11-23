# T18 v2 handoff（spec-t18 返场交接）

## 进展
- v2 候选资产已就位于工作区根（contract/ 下 v1 冻结副本原样未动，哈希核对一致）。
- 平台实现代码零改动：平台仓变更面与实现提交时完全一致（domain/lifecycle/service/
  web/app/signet_client + 新增 codeflow）。
- 驳回两项均按 runner 真实语义闭合（详见 submit 报告 deviations）。
- 终验（evidence/verify-v2-final.log）：可弃置仓 refreeze 干跑 v1→v2（门链全过）
  → execute_contract_cases 同一共享临时资产目录按契约顺序 23/23 全过、零超时
  （单案 1.0~21.0s，TOTAL 261.3s，SIGNET_CASE_TIMEOUT 未设置）。
- conformance 零 findings；资产/pin SHA-256 双向对账通过；全部候选 py_compile 通过。

## 本轮修复的 v1 潜伏缺陷
- case-contract-interfaces 直跑可读三件套、runner 净室必读失败（contract.json
  自引用哈希不可入 assets）。v2 经 SIGNET_STATE_REPO 自定位冻结 spec 目录 +
  本目录实哈希判别版本，双形态通过。

## 待 operator
- 组织 v2 签署/refreeze（权威三件套即工作区根候选件；refreeze 干跑已在可弃置
  仓验证门链与 runner 全量）。
- AC-09 人工走查仍由 owner 执行。

## 环境残留
- 自验 8124 服务、临时 HOME、可弃置克隆/bare 汇仓、服务端克隆/代码镜像/验收
  worktree 将在收尾删除；8000 簿记服务未触碰。
