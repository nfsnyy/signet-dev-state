# T27 v2 复跑自验摘要（refreeze 后，2026-11-27）

## 冻结副本

工作区 contract/ 已刷新为 spec v2（AGENTS.md spec_pin version=2；contract.json
sha256=5d3e8b36…）。v2 相对 v1 的两处裁决落地均已核对：case-claims-package.py
`_without_lease` 同步剔除 metadata.lease / metadata.updated_at / 顶层
lease_expires_at；case_t27_common.py 单案超时
`int(os.environ.get("SIGNET_CASE_TIMEOUT", "180"))`。

## v2 复跑结果（全绿）

| 项 | 命令 | 结果 |
|---|---|---|
| case-claims-package | python case-claims-package.py | ok:true stage=assert 26.7s |
| case-attest-builtin-exemption | python case-attest-builtin-exemption.py | ok:true 18.1s |
| case-attest-reject-guards | python case-attest-reject-guards.py | ok:true 50.7s |
| case-fixture-verdict-norms | python case-fixture-verdict-norms.py | ok:true |
| case-claims-auth-unchanged | python case-claims-auth-unchanged.py | ok:true 34.1s |
| 复活 A 部 submit | python case-revival-submit.py | ok:true stage=assert 115.9s（3/3 assert_pass） |
| 复活 B 部 submit-remote | python case-revival-submit-remote.py | ok:true 109.2s（3/3） |
| 复活 C 部 verify | python case-revival-verify.py | ok:true 158.6s（3/3） |
| 复活 D 部 advanced | python case-revival-advanced.py | ok:true 213.2s（3/3） |
| 复活 E 部 close | python case-revival-close.py | ok:true 316.8s（4/4） |
| quick 快速层护栏 | python -m tests.run quick | Ran 34 tests OK（84.0s） |

- 复活五部 runner 批次模式 16/16 案全部 assert_pass，零 stage=fixture 型假绿，
  终态五部均 ok:true+stage=assert。
- 环境：被测服务 8124 绑定可弃置克隆（origin= bare sink）启动，t18-orch 预置于
  服务私有 HOME；T18 v2 冻结夹具自状态仓克隆原样读取（字节未改）；每案隔离
  USERPROFILE；五部共享 revival-shared-v2/_t18-shared 基线按契约序执行。
- A 部说明：首跑批次在 A 部完赛（115.9s 全绿）后被执行者误判吞吐异常手动停止
  （新树 AV 冷扫致初期爬升）；B→E 续跑前以直跑单案诊断确认无停滞（24.7s），
  A 部日志为完赛终态原样留证，B→E 同共享目录契约序续跑。

## 实现侧

v2 窗口零改动（v1 已落地的 4 文件改动原样保持：claims.py / codeflow.py /
lifecycle.py / 三件套编写规范.md §2.4）。
