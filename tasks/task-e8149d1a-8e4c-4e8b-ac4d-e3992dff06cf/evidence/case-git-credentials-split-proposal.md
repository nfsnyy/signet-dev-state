# case-git-credentials 拆分修订建议（冻结用例，待 operator 签署 refreeze）

日期：2026-11-23。起草：agent-t17（返场协同轮）。**本文件仅为建议，冻结用例与
mapping.json 一律未动。**

## 背景与证据

- operator 独立验收（workspaces/operator-t17-verify/final-v3-independent/summary.json）：
  22 案 21 绿，唯一 `case-git-credentials` 120s 到点被杀（returncode 124，timeout）。
- 本机定位（同规格可弃置环境、累积 23 项目数据目录）：
  - 优化前单案 83~94s；服务端 spawn 账 194 次 ≈ 68.5s（git 单价实测：
    rev-parse 0.33s、fetch 1.2s、commit 0.62s、clone 0.4s——本机 EDR/AV 下
    进程派生极贵）。
  - 最小实现修剪（ensure_clone 凭据状态标记免 spawn 直返 / fetch_integrate 单次
    for-each-ref / 空模板克隆）后 79~85s，**仅 ~8%**：合同强制项
    （读前 fetch、写后 push、事件 commit、外写整合）构成硬地板，本机 ≈55~65s。
  - 验收环境整体 ≈2.1x（operator 各案时长对照suite 总量 1052s vs 本机 ≈500s），
    该案 ≈170s >> 正式 verify 默认 60s 单案门。
- 结论：**实现侧已无合规手段进 60s 门**（唯一大项是合同钉死的远端操作链），
  须按 AC-19 用例本身的结构拆分（同 case-gates-regression 拆 A/B 先例，
  "探针全集保持"）。

## 建议方案：拆三案（探针全集保持，各自独立夹具）

| 新案 | 探针（原案编号） | 主题 | 服务端 spawn 估算 | 本机估时 | 验收环境估时 |
|---|---|---|---|---|---|
| case-git-credentials-a | 1~4 | 嵌凭据 URL 拒绝×2、供给序 credential_required、注册 + configure state/code 无回显、EP-07 元数据 | ≈45 | ≈22s | ≈46s |
| case-git-credentials-b | 5~9、12 | 更新秘密、事件三键落仓、state 仓/数据目录字节扫、EP-13 删除、零事件副作用、ssh_agent 正向、私钥形态拒绝×2 | ≈50 | ≈22s | ≈46s |
| case-git-credentials-c | 10、11、13 | method=file 恢复、携凭据注册+骨架首克隆、任务创建+任务包字节、三日志文件零秘密 | ≈55 | ≈24s | ≈50s |

- 各案自建 BareRepos 与项目（独立 unique 前缀），互不依赖，可并行/乱序执行；
- 探针断言逐字保持原案（含 SECRET_V1/V2/V3 常量与 scan_dir_for/values_contain 语义）；
- 原案文件保留或删除由 operator 裁定（建议删除单案、mapping 替换为三案 id）。

## mapping.json 配套修订建议（冻结件，待 refreeze 一并签署）

AC-19 所在行的 case_ids 由 `["case-git-credentials"]` 改为
`["case-git-credentials-a", "case-git-credentials-b", "case-git-credentials-c"]`；
contract.json cases 段同步登记三案条目（command 同范式）。

## 备选（供 operator 裁定，非建议首选）

维持单案、verify 对本案单设 120s 门——不符合"默认 60 秒单案门"的统一口径，
且单案时长随行数增长继续劣化（数据目录扫描 O(累积克隆数)），不建议。

## 实现侧已落地的配套修剪（本次返场代码变更，详见报告）

1. ensure_clone 存量克隆凭 `.git/signet-credstate` 标记免 git 直返
   （凭据增删自动失效重维护；标记存 .git 内部，不进工作树/项目仓）；
2. fetch_integrate 单次 for-each-ref 取齐本地/远端 HEAD（省一次 spawn/读）；
3. 克隆使用空模板（无样板 hooks/description）——数据目录文件数 17→2/克隆，
   验收环境对数据目录的字节扫描相应提速；
4. 回归测试 tests/test_clone_maintenance.py 四案锁死以上行为。
